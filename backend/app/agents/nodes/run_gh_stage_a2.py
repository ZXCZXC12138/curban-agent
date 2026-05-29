from __future__ import annotations

import json
import os
import random
from typing import Any, Dict, List

from ...mcp.client import MCPClient
from .utils import push_event, merge_status


DEFAULT_GH_A2_KEY_MAP: Dict[str, List[str]] = {
    "pattern_seed": ["pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "sequence_seed": ["sequence_seed", "\u987a\u5e8f\u968f\u673a\u79cd\u5b50"],
    "angle_seed": ["angle_seed", "\u89d2\u5ea6\u968f\u673a\u79cd\u5b50"],
    "concave_subdiv_seed": ["concave_subdiv_seed", "\u51f9\u8fb9\u5f62\u7ec6\u5206\u968f\u673a\u79cd\u5b50"],
    "support_building_seed": [
        "support_building_seed",
        "\u5185\u90e8\u529e\u516c\u5bbf\u820d\u7b49\u914d\u5957\u5efa\u7b51\u968f\u673a\u79cd\u5b50",
    ],
    "residential_far": ["residential_far", "\u5bb9\u79ef\u7387"],
    "residential_ground_commercial": [
        "residential_ground_commercial",
        "\u662f\u5426\u751f\u6210\u5e95\u5c42\u5546\u4e1a\uff08\u5e03\u5c14\u503c\uff0c0\u4e3a\u5426\uff0c1\u4e3a\u662f\uff09",
    ],
    "villa_pattern_seed": ["villa_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "villa_far": ["villa_far", "\u5bb9\u79ef\u7387"],
    "villa_position_seed": ["villa_position_seed", "\u4f4d\u7f6e\u968f\u673a\u79cd\u5b50"],
    "villa_angle_seed": ["villa_angle_seed", "\u89d2\u5ea6\u968f\u673a\u79cd\u5b50"],
    "office_courtyard_pattern_seed": ["office_courtyard_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "office_courtyard_far": ["office_courtyard_far", "\u5730\u5757\u5bb9\u79ef\u7387"],
    "office_plot_split_seed": ["office_plot_split_seed", "\u7edf\u4e00\u5730\u5757\u5207\u5206\u968f\u673a\u79cd\u5b50"],
    "office_building_split_seed": ["office_building_split_seed", "\u5efa\u7b51\u5207\u5206\u968f\u673a\u79cd\u5b50"],
    "office_floor_seed": ["office_floor_seed", "\u5c42\u6570\u968f\u673a\u79cd\u5b50"],
    "park_pattern_seed": ["park_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "park_boardwalk_curve": ["park_boardwalk_curve", "\u6808\u9053\u66f2\u7ebf"],
    "park_lake_curve": ["park_lake_curve", "\u6e56\u9762\u66f2\u7ebf"],
    "park_main_entry_point": ["park_main_entry_point", "\u4e3b\u5165\u53e3\u70b9"],
    "park_plaza_point": ["park_plaza_point", "\u5e7f\u573a\u70b9"],
    "parking_green_width": ["parking_green_width", "\u5730\u5757\u7eff\u5316\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "parking_ring_road_width": ["parking_ring_road_width", "\u73af\u5f62\u9053\u8def\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "parking_spacing_road_width": ["parking_spacing_road_width", "\u95f4\u8ddd\u9053\u8def\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "parking_space_width": ["parking_space_width", "\u505c\u8f66\u4f4d\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "parking_space_length": ["parking_space_length", "\u505c\u8f66\u4f4d\u957f\u5ea6\uff08\u7c73\uff09"],
    "parking_greenbelt_width": ["parking_greenbelt_width", "\u7eff\u5316\u5e26\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "parking_turn_radius": ["parking_turn_radius", "\u8f6c\u5f2f\u534a\u5f84\uff08\u7c73\uff09"],
    "parking_entry_count": ["parking_entry_count", "\u51fa\u5165\u53e3\u6570\u91cf\uff08\u4e2a\uff09"],
    "commercial_pattern_seed": ["commercial_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "commercial_street_width": ["commercial_street_width", "\u8857\u9053\u5bbd\u5ea6\uff08\u7c73\uff09"],
    "commercial_frontage_width": ["commercial_frontage_width", "\u5927\u81f4\u5efa\u7b51\u9762\u5bbd\uff08\u7c73\uff09"],
    "commercial_depth_min": ["commercial_depth_min", "\u8fdb\u6df1\u4e0b\u9650\uff08\u7c73\uff09"],
    "commercial_depth_max": ["commercial_depth_max", "\u8fdb\u6df1\u4e0a\u9650\uff08\u7c73\uff09"],
    "commercial_floor_min": ["commercial_floor_min", "\u5c42\u6570\u4e0b\u9650(\u542b)\uff08\u7c73\uff09"],
    "commercial_floor_max": ["commercial_floor_max", "\u5c42\u6570\u4e0a\u9650(\u542b)\uff08\u7c73\uff09"],
    "office_park_pattern_seed": ["office_park_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "office_park_road_width": ["office_park_road_width", "\u8f66\u9053\u5bbd\u5ea6"],
    "office_park_coverage_min": ["office_park_coverage_min", "\u4e3b\u4f53\u5efa\u7b51\u533a\u57df\u8986\u76d6\u7387\u4e0b\u9650"],
    "office_park_coverage_max": ["office_park_coverage_max", "\u4e3b\u4f53\u5efa\u7b51\u533a\u57df\u8986\u76d6\u7387\u4e0a\u9650"],
    "office_park_scale_seed": ["office_park_scale_seed", "\u4e3b\u4f53\u5efa\u7b51\u533a\u57df\u7f29\u653e\u968f\u673a\u79cd\u5b50"],
    "office_park_concave_split_seed": ["office_park_concave_split_seed", "\u51f9\u8fb9\u578b\u5206\u5272\u968f\u673a\u79cd\u5b50"],
    "office_park_depth": ["office_park_depth", "\u5efa\u7b51\u8fdb\u6df1"],
    "office_park_spacing_factor": ["office_park_spacing_factor", "\u95f4\u8ddd\u6269\u5927\u7cfb\u6570"],
    "industry_pattern_seed": ["industry_pattern_seed", "\u8bbe\u8ba1\u6a21\u5f0f\u968f\u673a\u79cd\u5b50"],
    "industry_far": ["industry_far", "\u5bb9\u79ef\u7387"],
    "industry_road_count": ["industry_road_count", "\u5185\u90e8\u9053\u8def\u5927\u81f4\u6570\u91cf"],
    "industry_sequence_seed": ["industry_sequence_seed", "\u987a\u5e8f\u968f\u673a\u79cd\u5b50"],
    "industry_angle_seed": ["industry_angle_seed", "\u89d2\u5ea6\u968f\u673a\u79cd\u5b50"],
    "industry_concave_subdiv_seed": ["industry_concave_subdiv_seed", "\u51f9\u8fb9\u5f62\u7ec6\u5206\u968f\u673a\u79cd\u5b50"],
    "industry_support_seed": ["industry_support_seed", "\u5185\u90e8\u529e\u516c\u5bbf\u820d\u7b49\u914d\u5957\u5efa\u7b51\u968f\u673a\u79cd\u5b50"],
}

DEFAULT_SEED_RANGES: Dict[str, List[int]] = {
    "pattern_seed": [0, 10],
    "sequence_seed": [0, 100],
    "angle_seed": [0, 100],
    "concave_subdiv_seed": [0, 100],
    "support_building_seed": [0, 20],
    "villa_pattern_seed": [0, 10],
    "villa_position_seed": [0, 100],
    "villa_angle_seed": [0, 100],
    "office_courtyard_pattern_seed": [0, 10],
    "office_plot_split_seed": [0, 100],
    "office_building_split_seed": [0, 100],
    "office_floor_seed": [0, 100],
    "park_pattern_seed": [0, 10],
    "commercial_pattern_seed": [0, 10],
    "office_park_pattern_seed": [0, 10],
    "office_park_scale_seed": [0, 100],
    "office_park_concave_split_seed": [0, 100],
    "industry_pattern_seed": [0, 10],
    "industry_sequence_seed": [0, 100],
    "industry_angle_seed": [0, 100],
    "industry_concave_subdiv_seed": [0, 100],
    "industry_support_seed": [0, 20],
}

DEFAULT_PARAM_RANGES: Dict[str, List[float]] = {
    "residential_far": [0.8, 2.0],
    "residential_ground_commercial": [0, 1],
    "villa_far": [0.1, 0.15],
    "office_courtyard_far": [0, 3.0],
    "parking_green_width": [0, 10],
    "parking_ring_road_width": [0, 10],
    "parking_spacing_road_width": [0, 10],
    "parking_space_width": [0, 10],
    "parking_space_length": [0, 10],
    "parking_greenbelt_width": [0, 10],
    "parking_turn_radius": [5, 10],
    "parking_entry_count": [0, 5],
    "commercial_street_width": [0, 10],
    "commercial_frontage_width": [10, 30],
    "commercial_depth_min": [10, 20],
    "commercial_depth_max": [10, 50],
    "commercial_floor_min": [1, 5],
    "commercial_floor_max": [1, 10],
    "office_park_road_width": [6, 10],
    "office_park_coverage_min": [0.1, 0.3],
    "office_park_coverage_max": [0.1, 0.6],
    "office_park_depth": [10, 100],
    "office_park_spacing_factor": [1, 5],
    "industry_far": [0.5, 1.5],
    "industry_road_count": [1, 6],
}

BOOLEAN_KEYS = {"residential_ground_commercial"}


def _load_key_map() -> Dict[str, List[str]]:
    raw = os.getenv("GH_INPUT_KEY_MAP_A2", "").strip()
    if not raw:
        return DEFAULT_GH_A2_KEY_MAP
    try:
        parsed = json.loads(raw)
    except Exception:
        return DEFAULT_GH_A2_KEY_MAP
    key_map: Dict[str, List[str]] = {**DEFAULT_GH_A2_KEY_MAP}
    for key, value in parsed.items():
        if isinstance(value, str):
            key_map[key] = [value]
        elif isinstance(value, list) and all(isinstance(item, str) for item in value):
            key_map[key] = value
    return key_map


def _pick_seed(state: Dict[str, Any], seed_range: list[int]) -> int:
    seed_base = abs(hash(state.get("user_query", ""))) % 10000
    rng = random.Random(seed_base)
    return rng.randint(seed_range[0], seed_range[1])


def run_gh_stage_a2(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    retrieval = state.get("retrieval", {})
    form_policy = retrieval.get("form_policy", {})
    seed_params = form_policy.get("seed_params", {})
    artifacts = dict(state.get("artifacts", {}))
    geometry = dict(artifacts.get("geometry", {}))

    seed_ranges = {**DEFAULT_SEED_RANGES, **seed_params}
    pattern_seed = _pick_seed(state, seed_ranges.get("pattern_seed", [0, 10]))
    sequence_seed = _pick_seed(state, seed_ranges.get("sequence_seed", [0, 100]))
    angle_seed = _pick_seed(state, seed_ranges.get("angle_seed", [0, 100]))
    concave_subdiv_seed = _pick_seed(state, seed_ranges.get("concave_subdiv_seed", [0, 100]))
    support_building_seed = _pick_seed(state, seed_ranges.get("support_building_seed", [0, 20]))

    key_map = _load_key_map()
    inputs = {"parcel_ids": geometry.get("parcel_ids", [])}
    seed_inputs = {
        "pattern_seed": pattern_seed,
        "sequence_seed": sequence_seed,
        "angle_seed": angle_seed,
        "concave_subdiv_seed": concave_subdiv_seed,
        "support_building_seed": support_building_seed,
    }
    for key, value in seed_inputs.items():
        targets = key_map.get(key, [key])
        if isinstance(targets, str):
            targets = [targets]
        for target in targets:
            inputs[target] = value

    for key, value in DEFAULT_PARAM_RANGES.items():
        targets = key_map.get(key, [key])
        if isinstance(targets, str):
            targets = [targets]
        if key in BOOLEAN_KEYS:
            default_value = int(value[0])
        else:
            default_value = (value[0] + value[1]) / 2
        for target in targets:
            inputs[target] = default_value

    result = client.call(
        "gh.run_definition",
        {"definition": "A2_Massing.gh", "inputs": inputs},
    )

    geometry["brep_ids"] = result.get("geometry", {}).get("brep_ids", [])
    geometry["seed"] = {
        "pattern_seed": pattern_seed,
        "sequence_seed": sequence_seed,
        "angle_seed": angle_seed,
        "concave_subdiv_seed": concave_subdiv_seed,
        "support_building_seed": support_building_seed,
    }
    artifacts["geometry"] = geometry
    inputs_record = dict(artifacts.get("inputs", {}))
    inputs_record["gh_a2"] = inputs
    artifacts["inputs"] = inputs_record

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "gh_a2"}),
        "events": push_event(state, "geometry_a2_done", result),
    }
