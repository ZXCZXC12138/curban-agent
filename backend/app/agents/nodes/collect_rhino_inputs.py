from __future__ import annotations

from typing import Any, Dict

from ...mcp.client import MCPClient
from .utils import push_event, merge_status


def run_collect_rhino_inputs(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    result = client.call(
        "rhino.select_curves",
        {"prompt": "Select road centerlines", "min": 2, "type": "Curve"},
    )

    artifacts = dict(state.get("artifacts", {}))
    rhino = dict(artifacts.get("rhino", {}))
    rhino["selected_ids"] = result.get("curve_ids", [])
    rhino["status"] = result.get("status", "unknown")
    artifacts["rhino"] = rhino

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "collect_rhino"}),
        "events": push_event(state, "rhino_inputs_ready", result),
    }
