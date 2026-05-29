"""AgentState 定义。"""

from typing import Any, Dict, List, TypedDict


class AgentState(TypedDict, total=False):
    user_query: str
    conversation_history: List[Dict[str, str]]
    rag_variant: str
    ablation: Dict[str, Any]
    intent_slots: Dict[str, Any]
    retrieval: Dict[str, Any]
    execution_plan: Dict[str, Any]
    artifacts: Dict[str, Any]
    status: Dict[str, Any]
    answer: str
    summary: Dict[str, Any]
    errors: List[Dict[str, Any]]
    events: List[Dict[str, Any]]
