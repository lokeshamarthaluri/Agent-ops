# Agent-Ops — AI-Ops Workflow Monitor

An AI-assisted monitoring project for n8n workflows. It checks workflow executions, sends failed-run context to a LangGraph diagnosis agent backed by Groq, and can notify a Telegram chat with the failure details and diagnosis. A small FastAPI dashboard exposes connection, monitoring status, and recent logs.

## What it includes

- **n8n execution monitoring:** Polls an n8n instance and identifies failed executions.
- **AI-assisted diagnosis:** Uses a LangGraph workflow and Groq chat model to analyze failure context.
- **Telegram alerts:** Sends workflow failure and diagnosis notifications through a Telegram bot.
- **FastAPI dashboard:** Provides endpoints and a lightweight UI for connecting, starting, stopping, and viewing monitoring status.
- **Local state files:** Tracks previously seen or retried executions to reduce repeated processing.

## Architecture

```text
n8n instance
    |
    v
monitor.py -----> LangGraph diagnosis agent (Groq)
    |                         |
    +-------------------------+
                |
                v
         Telegram notifier

FastAPI dashboard (api.py) ----> monitor/config state
```

## Technology

Python · FastAPI · Uvicorn · LangGraph · LangChain-Groq · Requests · Pydantic · n8n API · Telegram Bot API

## Requirements

- Python 3.10 or newer
- Access to an n8n instance and an API key
- A Groq API key
- A Telegram bot token and chat ID (for Telegram alerts)

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/lokeshamarthaluri/Agent-ops.git
cd Agent-ops
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and replace the example values:

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Required settings:

| Variable | Purpose |
|---|---|
| `N8N_BASE_URL` | Base URL of the n8n instance |
| `N8N_API_KEY` | API key for n8n |
| `GROQ_API_KEY` | API key used by the diagnosis agent |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |
| `TELEGRAM_CHAT_ID` | Destination chat for alerts |
| `POLL_INTERVAL` | Poll interval in seconds |

Keep `.env` private. Do not commit API keys or bot tokens.

## Run the project

### Option A — CLI monitoring loop

```bash
python monitor.py
```

### Option B — FastAPI dashboard

```bash
uvicorn api:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

The dashboard exposes status and log endpoints at `/status` and `/logs`. Use the UI's connection flow to provide the n8n instance details.

## Project structure

- `monitor.py` — polling and monitoring loop
- `n8n_client.py` — n8n API client
- `agents/diagnosis_agent.py` — LangGraph-based failure diagnosis
- `alerts/telegram_notifier.py` — Telegram notifications
- `api.py` — FastAPI dashboard and control endpoints
- `config.py` — environment-based configuration
- `static/index.html` — dashboard UI

## Current scope

This is a learning and engineering project intended to demonstrate workflow monitoring, LLM-assisted diagnostics, and notification integration. It is not a hardened production observability platform. Before production use, add authentication and authorization to the dashboard, secure credential handling, persistent state, structured logging, and automated tests.

## License

See [LICENSE](LICENSE).
