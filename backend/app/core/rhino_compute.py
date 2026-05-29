from typing import Dict, Any

import httpx


class RhinoComputeClient:
    def __init__(self, endpoint: str):
        self.endpoint = endpoint.rstrip("/")

    def run_definition(self, definition_path: str, params: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"definition": definition_path, "inputs": params}
        try:
            with httpx.Client(timeout=60) as client:
                resp = client.post(f"{self.endpoint}/grasshopper", json=payload)
                resp.raise_for_status()
                return {
                    "definition": definition_path,
                    "params": params,
                    "endpoint": self.endpoint,
                    "status": "ok",
                    "result": resp.json(),
                }
        except Exception as exc:
            return {
                "definition": definition_path,
                "params": params,
                "endpoint": self.endpoint,
                "status": "error",
                "error": str(exc),
            }
