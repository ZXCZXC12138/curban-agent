from typing import Dict, Any

from .utils import push_event, merge_status
from .text_format import format_plain_reply


def run_summary(state: Dict[str, Any]) -> Dict[str, Any]:
    if state.get("answer"):
        summary = {"message": format_plain_reply(state.get("answer", ""))}
        return {
            "summary": summary,
            "status": merge_status(state, {"stage": "summary"}),
            "events": push_event(state, "summary", summary),
        }

    artifacts = state.get("artifacts", {})
    metrics = artifacts.get("metrics", {})
    pareto = artifacts.get("pareto", {})
    message = "任务完成。"
    if pareto:
        message = "任务完成。已为您生成帕累托最优解集。"
    elif metrics:
        message = "任务完成。已完成性能核算与约束检查。"
    else:
        message = "任务完成。已输出形体映射结果。"

    summary = {
        "message": message,
        "metrics": metrics,
        "pareto": pareto.get("pareto_solutions", []) if isinstance(pareto, dict) else [],
    }

    return {
        "summary": summary,
        "status": merge_status(state, {"stage": "summary"}),
        "events": push_event(state, "summary", summary),
    }
