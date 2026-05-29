import os
from typing import Dict, Any, List

import httpx

from .utils import push_event, merge_status


def _base_intent_slots(text: str) -> Dict[str, Any]:
    lower = text.lower()
    return {
        "location": "奈曼旗" if "奈曼" in text or "naiman" in lower else "",
        "climate": "severe_cold" if any(k in text for k in ["严寒", "寒冷", "severe cold", "cold"])
        else "",
        "hard_constraints": ["deltaC<=0"] if "ΔC" in text or "delta" in lower or "净碳" in text else [],
        "priorities": ["energy_first"] if any(k in lower for k in ["能源优先", "energy", "pvt"]) else [],
        "capex_preference": "high_ok" if any(k in text for k in ["允许较高", "高投入", "高capex"]) else "",
        "deliverable": [
            "massing" if any(k in text for k in ["形体", "方案", "组团", "布局"]) else "",
            "evaluation" if any(k in text for k in ["核算", "评估", "性能"]) else "",
            "pareto" if any(k in text for k in ["帕累托", "优化", "pareto"]) else "",
        ],
    }


def _normalize_deliverable(deliverable: List[str]) -> List[str]:
    return [item for item in deliverable if item]


# 设计模式标签集与 keyword 映射（与 design_pattern_labels.md 对齐，顺序即匹配优先级）
_DESIGN_PATTERN_KEYWORDS: Dict[str, List[str]] = {
    "RENEWABLE_FIRST": ["可再生能源", "风光", "储能", "绿电", "光伏", "风电", "并网", "自发自用", "风光储"],
    "ENERGY_FIRST": ["能源优先", "建筑能源", "能效", "pvt", "热泵", "bipv", "供暖供冷", "建筑用能", "energy first", "能源系统"],
    "INDUSTRIAL_SYNERGY": ["产业协同", "产业共生", "余热利用", "循环经济", "工业园", "蒸汽", "热网", "副产品", "余热回收"],
    "LOW_CARBON_TRANSPORT": ["低碳交通", "电动化", "充电桩", "物流", "交通能耗", "电车", "货运", "充电设施", "交通碳减排"],
    "GREEN_BUILDING": ["绿色建筑", "围护结构", "被动式", "绿建标准", "节能设计", "绿建", "被动式建筑"],
    "CARBON_SINK": ["碳汇", "林地", "农业碳汇", "碳交易", "ccer", "抵消", "固碳", "碳汇林", "碳汇补偿"],
}


def _compute_design_pattern(text: str, priorities: List[str]) -> str:
    """根据用户话术按标签集顺序做关键词匹配，与 design_pattern_labels.md 一致，一视同仁不依赖 priorities。"""
    lower = text.lower()
    for pattern_id, keywords in _DESIGN_PATTERN_KEYWORDS.items():
        if any(k in text or k in lower for k in keywords):
            return pattern_id
    return "DEFAULT"


def _compute_intent_class(
    need_tools: bool,
    forbid_optimization: bool,
    need_pareto: bool,
    deliverable: List[str],
    text: str,
) -> str:
    """根据意图槽位计算 ABCD 四类：A 参数查询，AB 生成方案，ABC 性能计算，ABCD 方案优化。"""
    if not need_tools:
        return "A"
    if forbid_optimization:
        return "A"
    if need_pareto or "pareto" in (deliverable or []):
        return "ABCD"
    eval_keywords = ["评估", "核算", "算指标", "性能", "evaluate", "evaluation"]
    if "evaluation" in (deliverable or []) or any(k in text for k in eval_keywords):
        return "ABC"
    return "AB"


def _conversation_text(state: Dict[str, Any]) -> str:
    """合并多轮用户话术，避免「继续/开始生成」等短句丢失领域上下文。"""
    history = state.get("conversation_history") or []
    parts: List[str] = []
    for item in history:
        if isinstance(item, dict) and (item.get("role") or "").strip() == "user":
            content = (item.get("content") or "").strip()
            if content:
                parts.append(content)
    current = (state.get("user_query") or "").strip()
    if current:
        parts.append(current)
    return "\n".join(parts[-6:])


def _is_followup_action(text: str) -> bool:
    return any(
        k in text
        for k in [
            "继续",
            "开始",
            "出方案",
            "生成方案",
            "完整方案",
            "三目标",
            "帕累托",
            "性能核算",
            "形体参数",
            "可以了",
            "好的，",
            "来吧",
            "执行规划",
            "跑一遍",
            "算一下",
        ]
    )


def _finalize_intent_slots(intent_slots: Dict[str, Any], text: str, combined: str) -> Dict[str, Any]:
    """统一收口：优化/帕累托/三目标/完整方案 → ABCD；delta 约束识别。"""
    lower = combined.lower()
    forbid = intent_slots.get("forbid_optimization", False)
    if not forbid:
        if any(k in combined for k in ["帕累托", "优化", "三目标", "完整方案", "全流程"]):
            intent_slots["need_pareto"] = True
        if any(k in lower for k in ["pareto", "optimize", "optimization"]):
            intent_slots["need_pareto"] = True
    deliverable = _normalize_deliverable(intent_slots.get("deliverable", []))
    if intent_slots.get("need_pareto"):
        for item in ("massing", "evaluation", "pareto"):
            if item not in deliverable:
                deliverable.append(item)
    intent_slots["deliverable"] = deliverable
    if "delta" in lower or "ΔC" in combined or "净碳" in combined:
        hc = list(intent_slots.get("hard_constraints") or [])
        if "deltaC<=0" not in hc:
            hc.append("deltaC<=0")
        intent_slots["hard_constraints"] = hc
    intent_slots["intent_class"] = _compute_intent_class(
        bool(intent_slots.get("need_tools")),
        bool(intent_slots.get("forbid_optimization")),
        bool(intent_slots.get("need_pareto")),
        intent_slots.get("deliverable", []),
        combined,
    )
    if not intent_slots.get("design_pattern"):
        intent_slots["design_pattern"] = _compute_design_pattern(
            combined, intent_slots.get("priorities") or [],
        )
    return intent_slots


def _rule_need_tools(text: str, lower: str, has_domain: bool, deliverable: List[str]) -> bool:
    keyword_hits = any(
        k in text or k in lower
        for k in [
            "形体",
            "优化",
            "核算",
            "生成",
            "建模",
            "pareto",
            "massing",
            "evaluate",
        ]
    )
    deliverable_hits = any(k in deliverable for k in ["massing", "evaluation", "pareto"])
    return has_domain and (keyword_hits or deliverable_hits)


def run_intent_node(state: Dict[str, Any]) -> Dict[str, Any]:
    text = state.get("user_query", "")
    combined = _conversation_text(state)
    ablation = state.get("ablation") or {}
    # 实验/测试：若上游已用大模型+Neo4j 得到意图与模式，直接采用注入值，不再调 LLM
    injected_class = (state.get("injected_intent_class") or "").strip().upper()
    injected_pattern = (state.get("injected_design_pattern") or "").strip().upper()
    if injected_class in ("A", "AB", "ABC", "ABCD") and injected_pattern:
        need_tools = injected_class != "A"
        need_pareto = injected_class == "ABCD"
        need_rag = injected_class == "A" or bool(text)
        base_slots = _base_intent_slots(combined)
        base_slots["deliverable"] = _normalize_deliverable(base_slots.get("deliverable", []))
        intent_slots = {
            **base_slots,
            "need_tools": need_tools,
            "need_rag_for_answer": need_rag,
            "need_pareto": need_pareto,
            "forbid_optimization": False,
            "intent_class": injected_class,
            "design_pattern": injected_pattern,
        }
        intent_slots = _finalize_intent_slots(intent_slots, text, combined)
        return {
            "intent_slots": intent_slots,
            "status": merge_status(state, {"stage": "intent"}),
            "events": push_event(state, "intent_slots_ready", intent_slots),
        }

    lower = combined.lower()
    rule_only = ablation.get("RULE_ONLY_INTENT") == "1"
    force_no_tools = ablation.get("NO_TOOL_CHAIN") == "1"

    domain_keywords = ["零碳", "园区", "规划", "建筑", "能源", "碳", "形体", "性能", "核算", "优化", "帕累托"]
    chat_keywords = ["你好", "嗨", "在吗", "谢谢", "早上好", "晚上好", "晚安", "拜拜", "聊天", "闲聊"]
    rag_keywords = ["参数", "规范", "条款", "数值", "阈值", "标准", "热工", "围护", "传热", "热阻", "热惰性", "碳价", "价格", "寿命"]
    forbid_optimization_keywords = ["不要做优化", "别做优化", "不做优化", "只要参数", "仅要参数", "只要建议", "省略优化", "免了优化", "不做帕累托"]
    has_domain = any(k in combined for k in domain_keywords) or any(k in lower for k in ["carbon", "energy", "building", "pareto"])
    is_smalltalk = len(text.strip()) <= 8 and any(k in text for k in chat_keywords)
    followup = _is_followup_action(text) and len((state.get("conversation_history") or [])) > 0
    base_slots = _base_intent_slots(combined)
    base_slots["deliverable"] = _normalize_deliverable(base_slots.get("deliverable", []))

    api_key = None if rule_only else (os.getenv("QWEN_API_KEY") or os.getenv("GRAPHRAG_LLM_API_KEY"))
    base_url = os.getenv("QWEN_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("QWEN_MODEL", "qwen-turbo")

    if api_key:
        prompt = (
            "你是零碳园区规划助手，需要抽取意图槽位并判断是否需要工具链。"
            "输出 JSON，仅包含 intent_slots 和 need_tools、need_rag_for_answer、need_pareto。"
            "intent_slots 必须包含 location、climate、hard_constraints、priorities、capex_preference、deliverable。"
        )
        try:
            with httpx.Client(timeout=12) as client:
                resp = client.post(
                    f"{base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": text},
                        ],
                    },
                )
                resp.raise_for_status()
                content = resp.json().get("choices", [{}])[0].get("message", {}).get("content", "")
                if content:
                    import json

                    parsed = json.loads(content)
                    slots = parsed.get("intent_slots") or {}
                    if not slots:
                        slots = base_slots
                    slots["deliverable"] = _normalize_deliverable(slots.get("deliverable", []))
                    need_tools = bool(parsed.get("need_tools", False))
                    need_rag_for_answer = bool(parsed.get("need_rag_for_answer", False))
                    need_pareto = bool(parsed.get("need_pareto", False))
                    # Guard against LLM under-triggering tools for actionable requests.
                    rule_need_tools = _rule_need_tools(combined, lower, has_domain, slots.get("deliverable", []))
                    if rule_need_tools or followup:
                        need_tools = True
                    if followup and has_domain:
                        need_pareto = True
                    if is_smalltalk and not followup:
                        need_tools = False
                        if not any(k in lower for k in rag_keywords):
                            need_rag_for_answer = False
                    forbid_optimization = any(k in combined for k in forbid_optimization_keywords)
                    intent_slots = {
                        **slots,
                        "need_tools": need_tools,
                        "need_rag_for_answer": need_rag_for_answer,
                        "need_pareto": need_pareto,
                        "forbid_optimization": forbid_optimization,
                    }
                    intent_slots = _finalize_intent_slots(intent_slots, text, combined)
                    return {
                        "intent_slots": intent_slots,
                        "status": merge_status(state, {"stage": "intent"}),
                        "events": push_event(state, "intent_slots_ready", intent_slots),
                    }
        except Exception:
            pass

    need_tools = _rule_need_tools(combined, lower, has_domain, base_slots.get("deliverable", []))
    need_rag_for_answer = any(k in lower for k in rag_keywords)
    need_pareto = any(k in lower for k in ["帕累托", "优化", "pareto", "三目标", "完整方案"])
    if followup and has_domain:
        need_tools = True
        need_pareto = True
    if is_smalltalk and not followup:
        need_tools = False
        if not need_rag_for_answer:
            need_rag_for_answer = False
    if force_no_tools:
        need_tools = False

    forbid_optimization = any(k in combined for k in forbid_optimization_keywords)
    intent_slots = {
        **base_slots,
        "need_tools": need_tools,
        "need_rag_for_answer": need_rag_for_answer,
        "need_pareto": need_pareto,
        "forbid_optimization": forbid_optimization,
    }
    intent_slots = _finalize_intent_slots(intent_slots, text, combined)
    return {
        "intent_slots": intent_slots,
        "status": merge_status(state, {"stage": "intent"}),
        "events": push_event(state, "intent_slots_ready", intent_slots),
    }
