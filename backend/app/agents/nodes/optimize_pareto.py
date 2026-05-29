from __future__ import annotations

import os
from typing import Any, Dict, List

from ...mcp.client import MCPClient
from .utils import push_event, merge_status
from .pareto_nn import run_pareto_nn
from .geometry_proxy_nn import NN_INPUT_KEYS, NN_INPUT_RANGES


def _pick_defaults(ranges: Dict[str, Any]) -> Dict[str, Any]:
    defaults: Dict[str, Any] = {}
    for key, value in ranges.items():
        if isinstance(value, list) and len(value) == 2:
            defaults[key] = (float(value[0]) + float(value[1])) / 2
    return defaults


def _fallback_pareto_from_state(state: Dict[str, Any], bounds: Dict[str, Any]) -> Dict[str, Any]:
    """当主优化路径失败或超时时，用当前 state 的几何与指标拼一条 pareto 解，保证输出非空。"""
    artifacts = state.get("artifacts") or {}
    geometry = artifacts.get("geometry") or {}
    metrics = artifacts.get("metrics") or {}
    nn_input = geometry.get("nn_input")
    if not nn_input or not isinstance(nn_input, dict):
        nn_input = _pick_defaults(bounds)
    vars_ = {k: float(v) for k, v in nn_input.items() if isinstance(v, (int, float))}
    solution = {
        "vars": vars_,
        "metrics": {
            "deltaC": float(metrics.get("deltaC", 0)),
            "NPV": float(metrics.get("NPV", 0)),
            "land_eff": float(metrics.get("land_eff", 0)),
        },
    }
    return {
        "pareto_solutions": [solution],
        "objectives": ["min_deltaC", "max_NPV", "max_land_eff"],
        "population": 1,
        "generations": 0,
        "fallback": True,
    }


def run_optimize_pareto(state: Dict[str, Any]) -> Dict[str, Any]:
    client = MCPClient()
    retrieval = state.get("retrieval", {})
    form_policy = retrieval.get("form_policy", {})
    thermal_policy = retrieval.get("thermal_policy", {})
    scenario = retrieval.get("scenario", {})

    bounds = {}
    bounds.update(form_policy.get("ranges", {}))
    bounds.update(thermal_policy.get("core_params", {}))
    for key in NN_INPUT_KEYS:
        if key not in bounds and key in NN_INPUT_RANGES:
            lo, hi = NN_INPUT_RANGES[key]
            bounds[key] = [lo, hi]

    use_nn = retrieval.get("use_nn_geometry") is True
    quick = os.getenv("PARETO_QUICK", "").strip() == "1"
    population = 10 if quick else 60
    generations = 5 if quick else 200

    # 碳约束可选（与 3.7 一致）：仅当 execution_plan 中配置了 deltaC/C_oper 约束时才传给 MCP
    execution_plan = state.get("execution_plan", {}) or {}
    constraint_info = execution_plan.get("constraints", {}) if isinstance(execution_plan.get("constraints"), dict) else {}
    plan_constraints = constraint_info.get("constraints", []) or []
    constraint_strs: List[str] = []
    for c in plan_constraints:
        key = c.get("parameter_key") or c.get("parameterKey")
        if key not in ("deltaC", "C_oper"):
            continue
        op = (c.get("comparison_op") or c.get("comparisonOp") or "").strip()
        limit = c.get("limit_value") or c.get("limitValue")
        if op == "<=" and limit is not None:
            try:
                constraint_strs.append("deltaC<=%s" % float(limit))
            except (TypeError, ValueError):
                pass

    result: Dict[str, Any]
    try:
        if use_nn:
            thermal_params = _pick_defaults(thermal_policy.get("core_params", {}))
            result = run_pareto_nn(
                bounds=bounds,
                thermal_params=thermal_params,
                scenario=scenario,
                carbon_econ_fn=lambda args: client.call("eval.carbon_econ", args),
                population=population,
                generations=generations,
            )
        else:
            result = client.call(
                "optimize.nsga3",
                {
                    "decision_vars": {"bounds": bounds},
                    "objectives": ["min_deltaC", "max_NPV", "max_land_eff"],
                    "constraints": constraint_strs,
                    "generations": generations,
                    "population": population,
                },
            )
    except Exception:
        result = _fallback_pareto_from_state(state, bounds)

    # 保证至少有一条解，便于 E2E/报告展示
    solutions: List[Dict[str, Any]] = result.get("pareto_solutions") if isinstance(result.get("pareto_solutions"), list) else []
    if not solutions:
        result = _fallback_pareto_from_state(state, bounds)

    # 决策辅助：payload 包含 bounds 与 objectives，供前端展示决策参数（WS 与 HTTP 共用）
    payload = dict(result)
    payload["bounds"] = {k: list(v) if isinstance(v, (list, tuple)) else v for k, v in bounds.items()}
    if "objectives" not in payload:
        payload["objectives"] = ["min_deltaC", "max_NPV", "max_land_eff"]

    artifacts = dict(state.get("artifacts", {}))
    artifacts["pareto"] = payload

    return {
        "artifacts": artifacts,
        "status": merge_status(state, {"stage": "optimize"}),
        "events": push_event(state, "pareto_ready", payload),
    }
