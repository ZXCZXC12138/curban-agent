# -*- coding: utf-8 -*-
"""
NN 几何节点：用几何代理神经网络替代 Rhino → GH A1/A2 → derive_vars，
输出写入 artifacts.geometry.geometry_vars；输入与输出均写入 artifacts 供人机交互展示。
"""

from __future__ import annotations

from typing import Any, Dict

from .geometry_proxy_nn import NN_INPUT_RANGES, get_default_inputs, forward
from .utils import push_event, merge_status


def run_nn_geometry(state: Dict[str, Any]) -> Dict[str, Any]:
    retrieval = state.get("retrieval", {})
    form_policy = retrieval.get("form_policy", {})
    ranges = dict(form_policy.get("ranges", {}))
    ranges.update(form_policy.get("core_params", {}))
    for key, (lo, hi) in NN_INPUT_RANGES.items():
        if key not in ranges:
            ranges[key] = [lo, hi]

    nn_input = get_default_inputs(ranges)
    nn_output = forward(nn_input)

    artifacts = dict(state.get("artifacts", {}))
    geometry = dict(artifacts.get("geometry", {}))
    geometry["geometry_vars"] = nn_output
    geometry["nn_input"] = nn_input
    geometry["nn_output"] = nn_output
    artifacts["geometry"] = geometry

    inputs_record = dict(artifacts.get("inputs", {}))
    inputs_record["nn_geometry"] = nn_input
    artifacts["inputs"] = inputs_record

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "nn_geometry"}),
        "events": push_event(
            state,
            "nn_geometry_done",
            {"nn_input": nn_input, "nn_output": nn_output},
        ),
    }
