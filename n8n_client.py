"""
n8n REST API Client.

Handles all HTTP communication with the n8n instance,
including authentication and error handling.
"""

import requests


class N8nClient:
    """Client for interacting with the n8n REST API."""

    def __init__(self, base_url: str, api_key: str):
        """
        Initialize the n8n API client.

        Args:
            base_url: Base URL of the n8n instance (e.g. http://localhost:5678).
            api_key: API key for authentication.
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "X-N8N-API-KEY": self.api_key,
        })

    def get_executions(self, status: str = None, limit: int = 100) -> dict:
        """
        Fetch workflow executions from n8n.

        Args:
            status: Optional filter by execution status (e.g. "failed", "success").
            limit:  Maximum number of executions to return.

        Returns:
            Parsed JSON response from the n8n executions endpoint.

        Raises:
            ConnectionError: If the n8n instance is unreachable.
            requests.HTTPError: If the API returns a non-2xx status code.
        """
        url = f"{self.base_url}/api/v1/executions"
        params = {"limit": limit}
        if status:
            params["status"] = status

        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.ConnectionError as exc:
            raise ConnectionError(
                f"Could not connect to n8n at {self.base_url}. "
                "Make sure the instance is running and the URL is correct."
            ) from exc
        except requests.HTTPError as exc:
            if response.status_code == 401:
                raise PermissionError(
                    "Authentication failed. Check your N8N_API_KEY."
                ) from exc
            raise

    def get_execution(self, exec_id: str) -> dict:
        """
        Fetch full details of a single execution.
        
        Fetches the execution by ID with includeData=true to get the full Data payload.
        """
        url = f"{self.base_url}/api/v1/executions/{exec_id}"
        params = {"includeData": "true"}
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as exc:
            if response.status_code == 401:
                raise PermissionError(
                    "Authentication failed. Check your N8N_API_KEY."
                ) from exc
            raise

    def retry_execution(self, exec_id: str) -> bool:
        """
        Attempt to retry a failed execution.
        
        Args:
            exec_id: The ID of the execution to retry.
            
        Returns:
            bool: True if the retry was successfully initiated, False otherwise.
        """
        url = f"{self.base_url}/api/v1/executions/{exec_id}/retry"
        try:
            # We don't check for raise_for_status here so we can gracefully
            # handle failures to retry (e.g. if the workflow isn't retryable)
            response = self.session.post(url, timeout=30)
            return response.status_code in (200, 201, 202, 204)
        except Exception as exc:
            print(f"❌  Error initiating retry for {exec_id}: {exc}")
            return False
