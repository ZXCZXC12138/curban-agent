import os
from typing import Any, Dict

import httpx

from ...core.graphrag_adapter.client import GraphRAGAdapter
from ...core.graphrag_adapter.enhanced_client import GraphRAGAdapterEnhanced
from .text_format import format_plain_reply

_LLM_SYSTEM = (
    "你是 ZeroCarbon-Planner，零碳园区规划助手。"
    "回答必须使用纯文本：禁止使用 Markdown（不要用星号加粗、井号标题、方括号链接、反引号等任何标记）。"
    "分段清晰，每条说明单独一行；列举用「1. 2. 3.」或「·」，不要装饰符号。"
    "语气简洁、专业、工整。"
    "闲聊时自然回答；涉及规范或参数可简要说明；若用户需要形体生成、性能核算或帕累托优化，可提示其说明地块与约束。"
)

_INTRO_REPLY = (
    "您好，我是 ZeroCarbon Planner，零碳园区规划助手。\n\n"
    "我可以协助您：\n"
    "1. 碳排放核算与园区各阶段排放分析\n"
    "2. 能源系统优化与可再生能源配置建议\n"
    "3. 绿色建筑设计与热工参数咨询\n"
    "4. 交通与基础设施低碳规划\n"
    "5. 政策、标准与行业规范查询\n\n"
    "如需完整技术方案（形体参数、三目标性能核算、帕累托优化），请说明地块位置与约束，"
    "例如：奈曼旗零碳园区，需要生成方案并完成优化。"
)


def _fallback_answer(text: str, retrieval: Dict[str, Any]) -> str:
    if retrieval:
        return format_plain_reply(
            f"根据知识检索结果，建议采用：{retrieval.get('mode', '默认设计模式')}。\n"
            "如需进一步生成方案，请补充地块位置与约束条件。"
        )
    lower = text.lower()
    if any(k in text for k in ["你好", "嗨", "在吗", "早上好", "晚上好", "你好呀", "您好", "拜拜", "晚安"]):
        return _INTRO_REPLY
    if any(k in text for k in ["你是谁", "你叫什么", "你是做什么的", "你的角色", "你能做什么", "有什么功能"]):
        return _INTRO_REPLY
    if any(k in lower for k in ["who are you", "what are you", "your name"]):
        return (
            "I am ZeroCarbon-Planner, a zero-carbon campus planning assistant.\n"
            "Tell me your site and constraints if you need massing, evaluation, or Pareto optimization."
        )
    return (
        "请告诉我您的具体需求，例如：\n"
        "· 参数或规范咨询\n"
        "· 形体方案生成\n"
        "· 三目标性能核算\n"
        "· 帕累托多目标优化"
    )


def run_llm_answer(state: Dict[str, Any]) -> Dict[str, Any]:
    text = state.get("user_query", "")
    retrieval = state.get("retrieval", {})
    intent = state.get("intent_slots", {})
    variant = state.get("rag_variant", "")

    if not retrieval and intent.get("need_rag_for_answer"):
        adapter = GraphRAGAdapterEnhanced() if variant == "enhanced" else GraphRAGAdapter()
        retrieval = adapter.query(text)

    api_key = os.getenv("QWEN_API_KEY") or os.getenv("GRAPHRAG_LLM_API_KEY")
    base_url = os.getenv("QWEN_API_BASE", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("QWEN_MODEL", "qwen-turbo")

    if not api_key:
        return {"answer": _fallback_answer(text, retrieval)}

    try:
        with httpx.Client(timeout=20) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": _LLM_SYSTEM},
                        {"role": "user", "content": text},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content")
            if content:
                return {"answer": format_plain_reply(content)}
    except Exception:
        pass

    return {"answer": _fallback_answer(text, retrieval)}
