from __future__ import annotations

from typing import Any, Dict

from ...mcp.client import MCPClient
from .utils import push_event, merge_status


def run_derive_geometry_vars(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    artifacts = dict(state.get("artifacts", {}))
    geometry = dict(artifacts.get("geometry", {}))

    result = client.call(
        "geometry.derive_vars",
        {"brep_ids": geometry.get("brep_ids", []), "need": ["A_roof", "A_facade_south", "A_envelope", "V_building", "GFA"]},
    )

    geometry["geometry_vars"] = result
    artifacts["geometry"] = geometry

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "derive_vars"}),
        "events": push_event(state, "geometry_vars_ready", result),
    }
