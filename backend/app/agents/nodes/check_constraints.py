from __future__ import annotations

from typing import Any, Dict

from .utils import push_event, merge_status


def run_check_constraints(state: Dict[str, Any]) -> Dict[str, Any]:
    artifacts = state.get("artifacts", {})
    metrics = artifacts.get("metrics", {})
    execution_plan = state.get("execution_plan", {})
    constraint_info = execution_plan.get("constraints", {}) if isinstance(execution_plan, dict) else {}
    constraints = constraint_info.get("constraints", []) if isinstance(constraint_info, dict) else []
    clauses = constraint_info.get("clauses", []) if isinstance(constraint_info, dict) else []

    combined = list(constraints) + list(clauses)

    violations = []
    ok = True

    for constraint in combined:
        key = constraint.get("parameter_key") or constraint.get("parameterKey")
        if not key or key not in metrics:
            continue
        value = metrics.get(key)
        try:
            value_num = float(value)
        except (TypeError, ValueError):
            continue
        op = (constraint.get("comparison_op") or constraint.get("comparisonOp") or "").strip()
        limit = constraint.get("limit_value") or constraint.get("limitValue")
        limit2 = constraint.get("limit_value2") or constraint.get("limitValue2")
        try:
            limit_num = float(limit) if limit not in (None, "") else None
            limit2_num = float(limit2) if limit2 not in (None, "") else None
        except (TypeError, ValueError):
            continue

        violated = False
        if op == "<=" and limit_num is not None:
            violated = value_num > limit_num
        elif op == ">=" and limit_num is not None:
            violated = value_num < limit_num
        elif op == "<" and limit_num is not None:
            violated = value_num >= limit_num
        elif op == ">" and limit_num is not None:
            violated = value_num <= limit_num
        elif op == "between" and limit_num is not None and limit2_num is not None:
            violated = not (limit_num <= value_num <= limit2_num)

        if violated:
            ok = False
            violations.append(
                {
                    "parameter": key,
                    "value": value_num,
                    "op": op,
                    "limit": limit_num,
                    "limit2": limit2_num,
                }
            )

    delta_c = metrics.get("deltaC")
    # 碳约束可选：仅当 execution_plan.constraints 中存在 deltaC（或 C_oper）约束时才据此判定 ok；
    # 未配置碳约束时不因 deltaC>0 将 ok 置为 False，与 3.7 节一致。

    status = merge_status(state, {"stage": "check", "constraints_ok": ok})
    result = {"deltaC": delta_c, "constraints_ok": ok, "violations": violations}
    return {
        "status": status,
        "events": push_event(state, "constraints_checked", result),
    }
