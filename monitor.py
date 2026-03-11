"""
n8n Workflow Execution Monitor.

Continuously polls the n8n REST API for failed workflow executions
and prints structured error reports to the console.

Usage:
    python monitor.py
"""

import sys
import time
import os
import json
from datetime import datetime, timezone

from config import N8N_BASE_URL, N8N_API_KEY, POLL_INTERVAL
from n8n_client import N8nClient
from agents.diagnosis_agent import run_diagnosis
from alerts.telegram_notifier import send_telegram_alert


# ── Formatting helpers ──────────────────────────────────────────────

SEPARATOR = "─" * 50

def print_banner():
    """Print a startup banner with current configuration."""
    print(SEPARATOR)
    print("  🔍  n8n Workflow Execution Monitor + AI Diagnosis")
    print(SEPARATOR)
    print(f"  Instance : {N8N_BASE_URL}")
    print(f"  Interval : every {POLL_INTERVAL}s")
    print(SEPARATOR)
    print()


def is_retryable(error_message: str) -> bool:
    """Check if the error message indicates a transient issue that can be retried."""
    msg = error_message.lower()
    keywords = ["rate limit", "network", "timeout", "unavailable", "too many requests", "connection", "rate-limit"]
    return any(keyword in msg for keyword in keywords)


def print_failure(
    workflow_name: str, 
    node_name: str, 
    error_message: str, 
    timestamp: str,
    exec_id: str,
    client: N8nClient,
    retried_ids: set,
    log_callback=None
):
    """Print a single failure report, run AI diagnosis, attempt auto-retry, and send a Telegram alert."""
    print("⚠  Workflow Failure Detected")
    if log_callback:
        log_callback(f"Workflow failure detected: '{workflow_name}' at node '{node_name}'")
    print()
    print(f"Workflow: {workflow_name}")
    print(f"Node: {node_name}")
    print(f"Error: {error_message}")
    print()
    
    # Run the AI Diagnosis
    print("🤖 AI Diagnosis running...")
    diagnosis = run_diagnosis(workflow_name, node_name, error_message)
    cause = diagnosis.get('cause', 'Unknown')
    fix = diagnosis.get('fix', 'Unknown')
    prevention = diagnosis.get('prevention', 'Unknown')
    
    if log_callback:
        log_callback("AI diagnosis completed")
    
    print("\nAI Diagnosis")
    print(f"Cause: {cause}")
    print(f"Fix: {fix}")
    print(f"Prevention: {prevention}")
    print("-" * 40)
    
    # Auto-Retry Logic
    agent_action_text = "No retry attempted (error not transient)."
    if is_retryable(error_message) and exec_id not in retried_ids:
        print("🔧 Agent Decision: Attempting retry...")
        success = client.retry_execution(exec_id)
        if success:
            print("✅ Retry request sent successfully")
            agent_action_text = "Retry attempted automatically. Request sent successfully."
            if log_callback:
                log_callback("Retry executed successfully")
        else:
            print("❌ Retry failed")
            agent_action_text = "Retry attempted automatically but the request failed."
            if log_callback:
                log_callback("Retry execution failed")
        retried_ids.add(exec_id)
    print()

    # Send Telegram Alert
    telegram_message = (
        f"⚠ Workflow Failure Detected\n\n"
        f"Workflow: {workflow_name}\n"
        f"Node: {node_name}\n"
        f"Error: {error_message}\n\n"
        f"AI Diagnosis:\n"
        f"Cause: {cause}\n"
        f"Fix: {fix}\n\n"
        f"Agent Action:\n"
        f"{agent_action_text}"
    )
    if send_telegram_alert(telegram_message):
        if log_callback:
            log_callback("Telegram alert sent")



# ── Core monitoring logic ───────────────────────────────────────────

def extract_failure_details(execution: dict) -> dict | None:
    """
    Extract failure details from a single execution record.

    Returns a dict with workflow_name, node_name, error_message, and timestamp,
    or None if the execution did not fail.
    """
    status = execution.get("status") or (execution.get("finished") and "success")
    if status not in ("error", "failed", "crashed"):
        return None

    workflow_name = execution.get("workflowData", {}).get("name", "Unknown Workflow")

    # Walk through nodes to find the one that errored
    node_name = "Unknown Node"
    error_message = "No error message available"

    # n8n stores per-node results in data.resultData.runData
    result_data = (
        execution
        .get("data", {})
        .get("resultData", {})
    )

    # Check the top-level error first
    if result_data.get("error"):
        err = result_data["error"]
        error_message = err.get("message", error_message)
        node_name = err.get("node", {}).get("name", node_name) if isinstance(err.get("node"), dict) else err.get("node", node_name)

    # Also scan runData for individual node errors
    run_data = result_data.get("runData", {})
    for nname, task_runs in run_data.items():
        for task_run in task_runs:
            if task_run.get("error"):
                node_name = nname
                error_message = task_run["error"].get("message", error_message)
                break

    # Timestamp
    timestamp = execution.get("stoppedAt") or execution.get("startedAt") or "Unknown"

    return {
        "workflow_name": workflow_name,
        "node_name": node_name,
        "error_message": error_message,
        "timestamp": timestamp,
    }


def poll_once(client: N8nClient, seen_ids: set, retried_ids: set, log_callback=None) -> set:
    """
    Perform a single poll cycle.

    Fetches recent executions, filters for new failures, prints reports,
    and returns an updated set of seen execution IDs.
    """
    try:
        # Fetch latest executions (no status filter to catch 'crashed' and 'error' consistently)
        data = client.get_executions(limit=20)
    except (ConnectionError, PermissionError) as exc:
        print(f"❌  {exc}")
        return seen_ids
    except Exception as exc:
        print(f"❌  Unexpected error while fetching executions: {exc}")
        return seen_ids

    executions = data.get("data", [])

    new_failures = 0
    for execution in executions:
        exec_id = execution.get("id")
        if exec_id in seen_ids:
            continue

        status = execution.get("status")
        
        # Don't permanently ignore executions that haven't finished yet
        if status not in ("running", "waiting", "new"):
            seen_ids.add(exec_id)

        # Check for matching failure statuses
        if status not in ("error", "crashed", "failed"):
            continue

        try:
            # Fetch the full execution data to get the node errors
            full_execution = client.get_execution(exec_id)
            details = extract_failure_details(full_execution)
            if details:
                print_failure(
                    **details, 
                    exec_id=exec_id, 
                    client=client, 
                    retried_ids=retried_ids,
                    log_callback=log_callback
                )
                new_failures += 1
        except Exception as exc:
            print(f"❌  Failed to extract details for execution {exec_id}: {exc}")

    if new_failures == 0:
        now = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
        print(f"✅  [{now}] No new failures detected.")

    return seen_ids


# ── Entry point ─────────────────────────────────────────────────────

SEEN_CACHE_FILE = "seen_ids.json"
RETRIED_CACHE_FILE = "retried_ids.json"

def load_set_from_disk(filepath: str) -> set:
    if os.path.exists(filepath):
        try:
            with open(filepath, "r") as f:
                return set(json.load(f))
        except Exception:
            pass
    return set()

def save_set_to_disk(filepath: str, data: set):
    try:
        with open(filepath, "w") as f:
            json.dump(list(data), f)
    except Exception:
        pass


def start_monitoring_loop(base_url: str, api_key: str, stop_event=None, log_callback=None):
    """
    Main monitoring loop. Can be instantiated dynamically via `api.py` or `main()`.
    
    Args:
        base_url: The n8n instance base URL.
        api_key: The n8n API Key.
        stop_event: Optional threading.Event. The loop will exit if this is set.
        log_callback: Optional function to call with notable event strings.
    """
    print_banner()
    
    if not api_key:
        print("❌  N8N_API_KEY is missing. Monitor aborting.")
        return

    client = N8nClient(base_url=base_url, api_key=api_key)
    seen_ids: set = load_set_from_disk(SEEN_CACHE_FILE)
    retried_ids: set = load_set_from_disk(RETRIED_CACHE_FILE)

    # Prevent spamming historical errors on first install or new cache
    if not os.path.exists(SEEN_CACHE_FILE):
        try:
            initial_data = client.get_executions(limit=20)
            for ex in initial_data.get("data", []):
                seen_ids.add(ex.get("id"))
            save_set_to_disk(SEEN_CACHE_FILE, seen_ids)
            print("✅  Initialized snapshot. Historical executions will not be alerted.")
            if log_callback: log_callback("Historical snapshot created.")
        except Exception as e:
            print(f"❌  Error initializing snapshot: {e}")

    try:
        while True:
            # Check if the external controller wants us to stop
            if stop_event and stop_event.is_set():
                print("\n🛑  Stop event received. Halting monitor loop.")
                if log_callback: log_callback("System: Monitor loop halted")
                break
                
            seen_ids = poll_once(client, seen_ids, retried_ids, log_callback)
            
            # Save caches
            save_set_to_disk(SEEN_CACHE_FILE, seen_ids)
            save_set_to_disk(RETRIED_CACHE_FILE, retried_ids)
            
            # Use `stop_event.wait` rather than `time.sleep` if provided,  
            # so we can interrupt the long polling delay instantly if needed.
            if stop_event:
                if stop_event.wait(POLL_INTERVAL):
                    print("\n🛑  Stop event received during sleep. Halting monitor.")
                    break
            else:
                import time
                time.sleep(POLL_INTERVAL)
                
    except KeyboardInterrupt:
        print("\n👋  Monitor stopped via Keyboard Interrupt. Goodbye!")


def main():
    """CLI Entry point."""
    if not N8N_API_KEY:
        print("❌  N8N_API_KEY is not set. Export it as an environment variable:")
        print('   export N8N_API_KEY="your-api-key-here"')
        sys.exit(1)
        
    start_monitoring_loop(N8N_BASE_URL, N8N_API_KEY)


if __name__ == "__main__":
    main()
