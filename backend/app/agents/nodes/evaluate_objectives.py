from __future__ import annotations

from typing import Any, Dict

from ...mcp.client import MCPClient
from .utils import push_event, merge_status


def _pick_defaults(ranges: Dict[str, Any]) -> Dict[str, Any]:
    defaults: Dict[str, Any] = {}
    for key, value in ranges.items():
        if isinstance(value, list) and len(value) == 2:
            defaults[key] = (float(value[0]) + float(value[1])) / 2
    return defaults


def run_evaluate_objectives(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    artifacts = dict(state.get("artifacts", {}))
    geometry = dict(artifacts.get("geometry", {}))
    retrieval = state.get("retrieval", {})
    thermal_policy = retrieval.get("thermal_policy", {})
    thermal_params = _pick_defaults(thermal_policy.get("core_params", {}))
    scenario = retrieval.get("scenario", {})

    result = client.call(
        "eval.carbon_econ",
        {
            "geometry_vars": geometry.get("geometry_vars", {}),
            "thermal_params": thermal_params,
            "scenario": scenario,
        },
    )

    artifacts["metrics"] = result
    params_record = dict(artifacts.get("params", {}))
    params_record["thermal_params"] = thermal_params
    params_record["scenario"] = scenario
    artifacts["params"] = params_record

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "eval"}),
        "events": push_event(state, "metrics_computed", result),
    }
