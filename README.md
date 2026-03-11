# AI-Ops Agent

This project is an AI-Ops monitoring and diagnostic agent that integrates with your n8n workflows and provides automated AI analysis via Groq when issues occur. The agent delivers timely and contextual alerts straight to your Telegram channel.

## Features
- **n8n Workflow Execution Monitoring**: Continously polls your n8n instance for recent failed executions.
- **AI-Powered Diagnostics**: Integrates with Groq API to analyze the failed tasks and provide actionable insights.
- **Telegram Alerting**: Sends detailed workflow failure and AI diagnosis alerts via a Telegram bot.

## Prerequisites
- Python 3.10+
- An n8n instance running
- A [Groq API Key](https://console.groq.com)
- A Telegram Bot Token & Chat ID

## Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd AI-ops agent
   ```

2. **Set up virtual environment (Optional but Recommended):**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables Configuration:**
   Copy the `example.env` variables and update it with your real credentials inside `.env`:
   ```bash
   cp .env.example .env
   ```
   Provide your N8N, Groq, and Telegram keys in `.env`.

## Usage

Start the main monitoring script:
```bash
python monitor.py
```

## License

This project is open-source and available under the MIT License. See the [LICENSE](LICENSE) file for more information.
