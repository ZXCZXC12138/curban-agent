from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from ...mcp.client import MCPClient
from .utils import push_event, merge_status


DEFAULT_GH_KEY_MAP: Dict[str, List[str]] = {
    "FAR": ["FAR", "far", "\u5bb9\u79ef\u7387"],
    "building_depth": ["building_depth", "depth"],
    "road_count": ["road_count", "road_count_est", "\u5185\u90e8\u9053\u8def\u5927\u81f4\u6570\u91cf"],
    "pattern_seed": ["pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "road_step_length": ["road_step_length", "\u6b65\u957f"],
    "road_simplify": ["road_simplify", "\u7ebf\u8def\u91cd\u5851"],
    "PV/T_coverage_ratio": ["pvt_coverage_ratio", "pvt_coverage", "pvt_ratio"],
    "PV/T_efficiency": ["pvt_efficiency", "pvt_eff"],
}

DEFAULT_INPUT_RANGES: Dict[str, List[float]] = {
    "pattern_seed": [0, 10],
    "FAR": [0.5, 1.5],
    "road_count": [1, 6],
    "road_step_length": [30, 100],
    "road_simplify": [10, 50],
}


def _load_key_map() -> Dict[str, List[str]]:
    raw = os.getenv("GH_INPUT_KEY_MAP", "").strip()
    if not raw:
        return DEFAULT_GH_KEY_MAP
    try:
        parsed = json.loads(raw)
    except Exception:
        return DEFAULT_GH_KEY_MAP
    key_map: Dict[str, List[str]] = {**DEFAULT_GH_KEY_MAP}
    for key, value in parsed.items():
        if isinstance(value, str):
            key_map[key] = [value]
        elif isinstance(value, list) and all(isinstance(item, str) for item in value):
            key_map[key] = value
    return key_map


def _pick_defaults(ranges: Dict[str, Any]) -> Dict[str, Any]:
    key_map = _load_key_map()
    defaults: Dict[str, Any] = {}
    for key, value in ranges.items():
        if isinstance(value, list) and len(value) == 2:
            mapped = key_map.get(key, [key])
            if isinstance(mapped, str):
                mapped = [mapped]
            for target in mapped:
                defaults[target] = (float(value[0]) + float(value[1])) / 2
    return defaults


def run_gh_stage_a1(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    retrieval = state.get("retrieval", {})
    form_policy = retrieval.get("form_policy", {})
    ranges = dict(form_policy.get("ranges", {}))
    ranges.update(form_policy.get("core_params", {}))
    for key, value in DEFAULT_INPUT_RANGES.items():
        ranges[key] = value
    artifacts = dict(state.get("artifacts", {}))
    rhino = dict(artifacts.get("rhino", {}))

    inputs = {
        "centerlines": rhino.get("selected_ids", []),
        **_pick_defaults(ranges),
    }

    result = client.call(
        "gh.run_definition",
        {"definition": "A1_RoadParcel.gh", "inputs": inputs},
    )

    geometry = dict(artifacts.get("geometry", {}))
    geometry["parcel_ids"] = result.get("geometry", {}).get("parcel_curve_ids", [])
    geometry["road_ids"] = result.get("geometry", {}).get("road_curve_ids", [])
    artifacts["geometry"] = geometry
    inputs_record = dict(artifacts.get("inputs", {}))
    inputs_record["gh_a1"] = inputs
    artifacts["inputs"] = inputs_record

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "gh_a1"}),
        "events": push_event(state, "geometry_a1_done", result),
    }
