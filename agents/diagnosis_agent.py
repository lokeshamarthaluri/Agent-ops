"""
AI Diagnosis Agent for n8n workflow failures.

Uses LangGraph and ChatGroq to analyze error messages
and return structured explanations and fixes.
"""

from typing import TypedDict
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END

from config import GROQ_API_KEY


# ── Structured Output Schema ───────────────────────────────────────

class DiagnosisOutput(BaseModel):
    """Structured output expected from the LLM."""
    cause: str = Field(description="Explanation of why this error happened.")
    fix: str = Field(description="Actionable steps on how to fix the error.")
    prevention: str = Field(description="How to prevent this error in the future.")


# ── Graph State ────────────────────────────────────────────────────

class AgentState(TypedDict):
    """State maintained during the diagnosis graph execution."""
    workflow_name: str
    node_name: str
    error_message: str
    diagnosis: dict | None


# ── Node Functions ─────────────────────────────────────────────────

def analyze_error(state: AgentState) -> AgentState:
    """Analyze the error using ChatGroq and return structured diagnosis."""
    if not GROQ_API_KEY:
        # Fallback if no API key is set
        return {
            "diagnosis": {
                "cause": "GROQ_API_KEY not set or invalid.",
                "fix": "Export GROQ_API_KEY environment variable.",
                "prevention": "Ensure environment variables are loaded before running the monitor."
            }
        }

    llm = ChatGroq(
        model="llama-3.1-8b-instant", 
        api_key=GROQ_API_KEY,
        temperature=0.2
    ).with_structured_output(DiagnosisOutput)

    prompt = ChatPromptTemplate.from_template(
        "You are an automation reliability engineer.\n\n"
        "A workflow automation failed.\n\n"
        "Workflow: {workflow_name}\n"
        "Node: {node_name}\n"
        "Error: {error_message}\n\n"
        "Explain:\n"
        "1. Why this error happened\n"
        "2. How to fix it\n"
        "3. How to prevent it in future.\n\n"
        "Respond clearly."
    )

    chain = prompt | llm
    
    # Run the chain
    result = chain.invoke({
        "workflow_name": state["workflow_name"],
        "node_name": state["node_name"],
        "error_message": state["error_message"]
    })

    # The result is already parsed into a BaseModel object because of with_structured_output
    return {"diagnosis": result.model_dump()}


# ── Graph Compilation ──────────────────────────────────────────────

_builder = StateGraph(AgentState)
_builder.add_node("analyze", analyze_error)
_builder.add_edge(START, "analyze")
_builder.add_edge("analyze", END)
_diagnosis_graph = _builder.compile()


# ── Public API ─────────────────────────────────────────────────────

def run_diagnosis(workflow_name: str, node_name: str, error_message: str) -> dict:
    """
    Run the AI diagnosis graph for a specific failure.

    Args:
        workflow_name: The name of the failed n8n workflow.
        node_name: The specific node that threw the error.
        error_message: The raw error message from n8n.

    Returns:
        dict: Containing 'cause', 'fix', and 'prevention' keys.
    """
    initial_state = {
        "workflow_name": workflow_name,
        "node_name": node_name,
        "error_message": error_message,
        "diagnosis": None
    }
    
    result = _diagnosis_graph.invoke(initial_state)
    return result.get("diagnosis", {
        "cause": "Failed to generate diagnosis.",
        "fix": "Check AI agent logs.",
        "prevention": "Ensure LLM availability."
    })
