"""
Configuration for the n8n Workflow Execution Monitor.

Settings are loaded from environment variables and an optional local .env file.
Never commit the .env file or real credentials.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Base URL of the n8n instance (no trailing slash)
N8N_BASE_URL = os.getenv("N8N_BASE_URL", "http://localhost:5678")

# API key for authenticating with n8n
N8N_API_KEY = os.getenv("N8N_API_KEY", "")

# Groq API key for the AI Diagnosis Agent
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Telegram Alert Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Polling interval in seconds
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))
