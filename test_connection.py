"""Quick test to check n8n API connectivity."""
import os
import requests

BASE_URL = "https://automation-services.onrender.com"
API_KEY = os.getenv("N8N_API_KEY", "")

print(f"Testing connection to {BASE_URL} ...")
print(f"API Key set: {'Yes' if API_KEY else 'No'}")

try:
    r = requests.get(
        f"{BASE_URL}/api/v1/executions",
        headers={"X-N8N-API-KEY": API_KEY},
        params={"limit": 5},
        timeout=60,  # Render free tier can be slow
    )
    print(f"Status Code: {r.status_code}")
    print(f"Response: {r.text[:1000]}")
except requests.ConnectionError as e:
    print(f"Connection Error: {e}")
except requests.Timeout:
    print("Request timed out after 60s")
except Exception as e:
    print(f"Error: {e}")
