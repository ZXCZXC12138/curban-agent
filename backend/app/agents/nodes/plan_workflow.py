from __future__ import annotations

from typing import Any, Dict, List

from .utils import push_event, merge_status


def run_plan_workflow(state: Dict[str, Any]) -> Dict[str, Any]:
    intent = state.get("intent_slots", {})
    retrieval = state.get("retrieval", {})
    deliverable = intent.get("deliverable", []) or []
    intent_class = (intent.get("intent_class") or "ABCD").strip().upper()

    stage_defaults = {
        "GEOMETRY_A1": ["rhino.select_curves", "gh.run_definition"],
        "GEOMETRY_A2": ["gh.run_definition"],
        "DERIVE_VARS": ["geometry.derive_vars"],
        "EVAL": ["eval.carbon_econ"],
        "PARETO": ["optimize.nsga3"],
    }

    # 按意图只执行 ABCD 中的前几段：AB=到形体，ABC=到评估，ABCD=到帕累托
    if intent_class == "AB":
        stages = ["GEOMETRY_A1", "GEOMETRY_A2", "DERIVE_VARS"]
    elif intent_class == "ABC":
        stages = ["GEOMETRY_A1", "GEOMETRY_A2", "DERIVE_VARS", "EVAL"]
    else:
        stages = ["GEOMETRY_A1", "GEOMETRY_A2", "DERIVE_VARS", "EVAL"]
        need_pareto = intent.get("need_pareto") or ("pareto" in deliverable)
        if need_pareto:
            stages.append("PARETO")

    tool_calls: List[str] = []
    tools_from_graph = retrieval.get("tools", []) if isinstance(retrieval.get("tools"), list) else []
    stage_tool_map: Dict[str, List[str]] = {}
    for item in tools_from_graph:
        stage = item.get("stage")
        tool_id = item.get("tool_id")
        if stage and tool_id:
            stage_tool_map.setdefault(stage, []).append(tool_id)

    for stage in stages:
        if stage in stage_tool_map:
            tool_calls.extend(stage_tool_map[stage])
        else:
            tool_calls.extend(stage_defaults.get(stage, []))

    execution_plan = {
        "stages": stages,
        "tool_calls": tool_calls,
        "mode": retrieval.get("mode"),
        "tags": retrieval.get("tags", []),
        "constraints": {
            "clauses": retrieval.get("clauses", []),
            "constraints": retrieval.get("constraints", []),
        },
    }

    return {
        "execution_plan": execution_plan,
        "status": merge_status(state, {"stage": "plan"}),
        "events": push_event(state, "plan_ready", execution_plan),
    }
