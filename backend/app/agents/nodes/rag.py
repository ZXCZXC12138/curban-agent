from typing import Dict, Any

from ...core.graphrag_adapter.client import GraphRAGAdapter
from ...core.graphrag_adapter.enhanced_client import GraphRAGAdapterEnhanced
from ...core.neo4j_policy import get_policy_by_pattern, _empty_retrieval
from .utils import push_event, merge_status


def run_rag_node(state: Dict[str, Any]) -> Dict[str, Any]:
    ablation = state.get("ablation") or {}
    intent_slots = state.get("intent_slots") or {}

    # 消融：无 KG — 使用默认/静态参数，不查 Neo4j
    if ablation.get("NO_KG") == "1":
        design_pattern = intent_slots.get("design_pattern") or intent_slots.get("design_pattern_id") or "DEFAULT"
        retrieval = _empty_retrieval(design_pattern)
        if ablation.get("USE_NN_GEOMETRY") == "1":
            retrieval["use_nn_geometry"] = True
        return {
            "retrieval": retrieval,
            "status": merge_status(state, {"stage": "retrieval"}),
            "events": push_event(state, "policy_selected", retrieval),
        }

    if ablation.get("NO_GRAPHRAG") == "1":
        retrieval = {
            "message": "GraphRAG 已禁用（消融 A1）",
            "mode": "BALANCED_DEFAULT",
            "tags": ["balanced"],
            "form_policy": {},
            "thermal_policy": {},
            "scenario": {},
            "tools": [],
            "clauses": [],
            "constraints": [],
            "evidence": {},
            "confidence": 50,
        }
        return {
            "retrieval": retrieval,
            "status": merge_status(state, {"stage": "retrieval"}),
            "events": push_event(state, "policy_selected", retrieval),
        }

    # 完全用 Neo4j：若已做意图/模式判断且启用 USE_NEO4J_POLICY，则按 design_pattern 查参数包
    use_neo4j_policy = ablation.get("USE_NEO4J_POLICY") == "1"
    design_pattern = intent_slots.get("design_pattern") or intent_slots.get("design_pattern_id")
    if use_neo4j_policy and design_pattern:
        skip_scenario = ablation.get("SKIP_SCENARIO_HOP") == "1"
        retrieval = get_policy_by_pattern(design_pattern, skip_scenario=skip_scenario)
    else:
        query = state.get("user_query", "")
        variant = state.get("rag_variant", "")
        force_csv = ablation.get("NO_KG") == "1"
        base_adapter = GraphRAGAdapter(force_csv=force_csv)
        adapter = GraphRAGAdapterEnhanced(force_csv=force_csv) if variant == "enhanced" else base_adapter
        retrieval = adapter.query(query)

    if ablation.get("USE_NN_GEOMETRY") == "1":
        retrieval["use_nn_geometry"] = True
    return {
        "retrieval": retrieval,
        "status": merge_status(state, {"stage": "retrieval"}),
        "events": push_event(state, "policy_selected", retrieval),
    }
