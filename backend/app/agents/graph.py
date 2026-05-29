"""LangGraph 状态图定义。"""

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from .state import AgentState
from .nodes.intent import run_intent_node
from .nodes.rag import run_rag_node
from .nodes.plan_workflow import run_plan_workflow
from .nodes.collect_rhino_inputs import run_collect_rhino_inputs
from .nodes.run_gh_stage_a1 import run_gh_stage_a1
from .nodes.run_gh_stage_a2 import run_gh_stage_a2
from .nodes.derive_geometry_vars import run_derive_geometry_vars
from .nodes.run_nn_geometry import run_nn_geometry
from .nodes.evaluate_objectives import run_evaluate_objectives
from .nodes.persist_context import run_persist_context
from .nodes.check_constraints import run_check_constraints
from .nodes.optimize_pareto import run_optimize_pareto
from .nodes.llm_answer import run_llm_answer
from .nodes.summary import run_summary


def build_graph(use_checkpointer: bool = True):
    """use_checkpointer=False 时编译为无 checkpointer，脚本/测试 invoke 无需 configurable.thread_id。"""
    graph = StateGraph(AgentState)
    graph.add_node("intent", run_intent_node)
    graph.add_node("rag", run_rag_node)
    graph.add_node("plan", run_plan_workflow)
    graph.add_node("collect_rhino", run_collect_rhino_inputs)
    graph.add_node("gh_a1", run_gh_stage_a1)
    graph.add_node("gh_a2", run_gh_stage_a2)
    graph.add_node("derive_vars", run_derive_geometry_vars)
    graph.add_node("nn_geometry", run_nn_geometry)
    graph.add_node("eval", run_evaluate_objectives)
    graph.add_node("persist", run_persist_context)
    graph.add_node("check", run_check_constraints)
    graph.add_node("optimize", run_optimize_pareto)
    graph.add_node("llm_answer", run_llm_answer)
    graph.add_node("summary", run_summary)

    graph.add_edge(START, "intent")

    def route_from_intent(state: AgentState) -> str:
        intent = state.get("intent_slots", {})
        if intent.get("need_tools"):
            return "rag"
        return "rag" if intent.get("need_rag_for_answer") else "llm_answer"

    def route_after_rag(state: AgentState) -> str:
        intent = state.get("intent_slots", {})
        return "plan" if intent.get("need_tools") else "llm_answer"

    def route_after_plan(state: AgentState) -> str:
        plan = state.get("execution_plan", {})
        if not plan.get("stages"):
            return "llm_answer"
        use_nn = state.get("retrieval", {}).get("use_nn_geometry") is True
        return "nn_geometry" if use_nn else "collect_rhino"

    def route_after_check(state: AgentState) -> str:
        status = state.get("status", {})
        intent = state.get("intent_slots", {})
        if not status.get("constraints_ok", True) or intent.get("need_pareto"):
            return "optimize"
        return "summary"

    def route_after_geometry(state: AgentState) -> str:
        """AB 只做到形体后结束，其余继续做 eval。"""
        intent_class = (state.get("intent_slots", {}).get("intent_class") or "").strip().upper()
        return "summary" if intent_class == "AB" else "eval"

    def route_after_eval(state: AgentState) -> str:
        """ABC 只做到评估后结束，ABCD 继续 persist → check → optimize。"""
        intent_class = (state.get("intent_slots", {}).get("intent_class") or "").strip().upper()
        return "summary" if intent_class == "ABC" else "persist"

    graph.add_conditional_edges(
        "intent",
        route_from_intent,
        {
            "rag": "rag",
            "llm_answer": "llm_answer",
        },
    )
    graph.add_conditional_edges(
        "rag",
        route_after_rag,
        {
            "plan": "plan",
            "llm_answer": "llm_answer",
        },
    )
    graph.add_conditional_edges(
        "plan",
        route_after_plan,
        {
            "collect_rhino": "collect_rhino",
            "nn_geometry": "nn_geometry",
            "llm_answer": "llm_answer",
        },
    )

    graph.add_conditional_edges(
        "nn_geometry",
        route_after_geometry,
        {"summary": "summary", "eval": "eval"},
    )
    graph.add_edge("collect_rhino", "gh_a1")
    graph.add_edge("gh_a1", "gh_a2")
    graph.add_edge("gh_a2", "derive_vars")
    graph.add_conditional_edges(
        "derive_vars",
        route_after_geometry,
        {"summary": "summary", "eval": "eval"},
    )
    graph.add_conditional_edges(
        "eval",
        route_after_eval,
        {"summary": "summary", "persist": "persist"},
    )
    graph.add_edge("persist", "check")
    graph.add_conditional_edges(
        "check",
        route_after_check,
        {
            "optimize": "optimize",
            "summary": "summary",
        },
    )

    graph.add_edge("optimize", "summary")
    graph.add_edge("llm_answer", "summary")
    graph.add_edge("summary", END)

    if use_checkpointer:
        checkpointer = MemorySaver()
        return graph.compile(checkpointer=checkpointer)
    return graph.compile()


def build_eval_retrieval_graph():
    """仅 intent + rag，用于 /eval/retrieval。"""
    graph = StateGraph(AgentState)
    graph.add_node("intent", run_intent_node)
    graph.add_node("rag", run_rag_node)
    graph.add_edge(START, "intent")
    graph.add_edge("intent", "rag")
    graph.add_edge("rag", END)
    return graph.compile()
