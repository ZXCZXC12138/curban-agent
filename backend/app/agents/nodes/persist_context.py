from __future__ import annotations

import os
from typing import Any, Dict

from ...core.kg_writer import KGWriter
from .utils import push_event, merge_status


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _flatten_values(*sources: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = {}
    for source in sources:
        for key, value in source.items():
            if _is_number(value):
                merged[key] = value
    return merged


def run_persist_context(state: Dict[str, Any]) -> Dict[str, Any]:
    plan_option_id = os.getenv("PLAN_OPTION_ID", "PO_Naiman_RealSite_A")
    artifacts = state.get("artifacts", {})
    inputs = artifacts.get("inputs", {})
    params = artifacts.get("params", {})

    values = _flatten_values(
        params.get("scenario", {}),
        params.get("thermal_params", {}),
        inputs.get("gh_a1", {}),
        inputs.get("gh_a2", {}),
    )

    writer = KGWriter()
    param_result = writer.upsert_parameter_values(plan_option_id, values, role="Input", source="runtime")
    metrics = artifacts.get("metrics", {})
    metric_result = writer.upsert_metrics(plan_option_id, metrics)

    payload = {
        "plan_option_id": plan_option_id,
        "parameters": param_result,
        "metrics": metric_result,
    }

    return {
        "status": merge_status(state, {"stage": "persist"}),
        "events": push_event(state, "kg_persisted", payload),
    }
