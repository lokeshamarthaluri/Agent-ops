import os
import threading
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Import the monitor loop and config
import monitor
import config

app = FastAPI(title="n8n AI-Ops Monitor Web API")

# Global variables to track state
STATE = {
    "connected": False,
    "monitoring": False,
    "monitoring_thread": None,
    "stop_event": threading.Event(),
    "logs": []
}

# Ensure static directory exists
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


class ConnectionRequest(BaseModel):
    n8n_url: str
    api_key: str


def add_log(message: str):
    """Helper to append a timestamped log to the state (keeps last 20)."""
    import datetime
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    STATE["logs"].append(formatted)
    
    # Keep only the last 20
    if len(STATE["logs"]) > 20:
        STATE["logs"].pop(0)


@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    """Serve the simple frontend dashboard."""
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.get("/status")
async def get_status():
    """Return the current connection and monitoring state."""
    return {
        "connected": STATE["connected"],
        "monitoring": STATE["monitoring"]
    }


@app.get("/logs")
async def get_logs():
    """Return the last 20 monitoring event logs."""
    return {"logs": STATE["logs"]}


@app.post("/connect")
async def connect_instance(req: ConnectionRequest, background_tasks: BackgroundTasks):
    """
    Save credentials, verify, and start the monitoring loop in the background.
    """
    # Override global configs from the UI inputs
    config.N8N_BASE_URL = req.n8n_url.rstrip("/")
    config.N8N_API_KEY = req.api_key
    
    # Check if a monitor is already running and stop it
    if STATE["monitoring_thread"] and STATE["monitoring_thread"].is_alive():
        print("Stopping existing monitor thread...")
        STATE["stop_event"].set()
        STATE["monitoring_thread"].join(timeout=5)
        
    STATE["stop_event"].clear()
    
    # We test the connection immediately (optional but good for UX)
    import n8n_client
    try:
        client = n8n_client.N8nClient(config.N8N_BASE_URL, config.N8N_API_KEY)
        # Attempt a quick fetch to validate
        client.get_executions(limit=1)
        STATE["connected"] = True
    except Exception as e:
        STATE["connected"] = False
        return {"error": f"Failed to connect: {e}", "connected": False}

    # Start the monitoring loop in a background thread
    print("Starting background monitoring thread...")
    add_log("System: Starting background monitoring loop...")
    thread = threading.Thread(
        target=monitor.start_monitoring_loop, 
        args=(config.N8N_BASE_URL, config.N8N_API_KEY, STATE["stop_event"], add_log),
        daemon=True
    )
    thread.start()
    
    STATE["monitoring_thread"] = thread
    STATE["monitoring"] = True
    
    return {"connected": True, "monitoring": True, "message": "Monitoring started in background."}


@app.post("/disconnect")
async def disconnect_instance():
    """Stop the monitoring loop and disconnect."""
    if STATE["monitoring_thread"] and STATE["monitoring_thread"].is_alive():
        print("Stopping monitor thread via disconnect...")
        STATE["stop_event"].set()
        STATE["monitoring_thread"].join(timeout=5)
        
    STATE["connected"] = False
    STATE["monitoring"] = False
    STATE["monitoring_thread"] = None
    add_log("System: Monitoring disconnected by user.")
    
    return {"message": "Disconnected successfully."}
