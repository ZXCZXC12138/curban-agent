from typing import Dict, Any
from pathlib import Path
import json
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .agents.graph import build_graph, build_eval_retrieval_graph


def _merge_default_ablation(ablation: Dict[str, str] | None) -> Dict[str, str]:
    """未显式指定时默认走神经几何代理，避免未启动 Rhino Compute 时在 collect_rhino 节点失败。
    默认启用按 design_pattern 的 Neo4j 策略检索，避免 GraphRAGAdapter 在精简图谱元数据上 query 失败。

    需要高保真 Rhino/GH 管线时，请在请求里传入 ablation: {\"USE_NN_GEOMETRY\": \"0\"}。
    需要纯向量/CSV GraphRAG 路径时，传入 {\"USE_NEO4J_POLICY\": \"0\"}。"""
    merged: Dict[str, str] = dict(ablation or {})
    merged.setdefault("USE_NN_GEOMETRY", "1")
    merged.setdefault("USE_NEO4J_POLICY", "1")
    return merged


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"] ,
    allow_headers=["*"]
)


class ChatRequest(BaseModel):
    message: str
    rag_variant: str | None = None
    ablation: Dict[str, str] | None = None
    history: list[dict[str, str]] | None = None


class WeightConfigRequest(BaseModel):
    config: Dict[str, Any]


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/status")
async def status():
    """简要环境状态，用于排查「知识库未就绪」等提示。"""
    import os
    from pathlib import Path
    kb = "unavailable"
    csv_dir = Path(os.getenv("CURBAN_DATASET_DIR", "data/datasets/curban_agent_datasets_full_updated"))
    if not csv_dir.is_absolute():
        csv_dir = Path.cwd() / csv_dir
    use_neo4j = os.getenv("GRAPHRAG_USE_NEO4J", "true").lower() in ("1", "true", "yes")
    neo4j_uri = os.getenv("NEO4J_URI", "").strip()
    if use_neo4j and neo4j_uri:
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(
                neo4j_uri,
                auth=(
                    os.getenv("NEO4J_USER", "neo4j"),
                    os.getenv("NEO4J_PASSWORD", "12345678"),
                ),
            )
            driver.verify_connectivity()
            driver.close()
            kb = "neo4j"
        except Exception:
            kb = "neo4j_unreachable"
    if kb != "neo4j":
        design_pattern = csv_dir / "DesignPattern.csv"
        if design_pattern.exists():
            kb = "csv" if kb == "unavailable" else "neo4j_unreachable_using_csv"
        elif kb == "unavailable":
            kb = "csv_missing"
    return {"knowledge_base": kb, "csv_path": str(csv_dir)}


def _weight_config_path() -> Path:
    env_path = os.getenv("GRAPHRAG_WEIGHT_CONFIG", "")
    if env_path:
        return Path(env_path)
    return Path(__file__).resolve().parent / "core" / "graphrag_adapter" / "weights.json"


@app.get("/config/graphrag/weights")
async def get_graphrag_weights():
    path = _weight_config_path()
    if not path.exists():
        return {"config": {}}
    with path.open("r", encoding="utf-8") as handle:
        return {"config": json.load(handle)}


@app.post("/config/graphrag/weights")
async def update_graphrag_weights(payload: WeightConfigRequest):
    path = _weight_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload.config, handle, ensure_ascii=False, indent=2)
    return {"status": "ok"}


class EvalRetrievalRequest(BaseModel):
    message: str
    ablation: Dict[str, str] | None = None


@app.post("/eval/retrieval")
async def eval_retrieval(req: EvalRetrievalRequest):
    """仅跑 intent + RAG，返回 intent_slots 与 retrieval，供消融评估用。"""
    graph = build_eval_retrieval_graph()
    state = {"user_query": req.message, "ablation": req.ablation or {}}
    try:
        result = graph.invoke(state, config={"configurable": {"thread_id": "eval_retrieval"}})
        return {
            "intent_slots": result.get("intent_slots"),
            "retrieval": result.get("retrieval"),
        }
    except Exception:
        return {"intent_slots": None, "retrieval": None}


@app.post("/chat")
async def chat(req: ChatRequest):
    graph = build_graph()
    state = {
        "user_query": req.message,
        "ablation": _merge_default_ablation(req.ablation),
        "conversation_history": req.history or [],
    }
    if req.rag_variant:
        state["rag_variant"] = req.rag_variant
    config = {"configurable": {"thread_id": "http"}}
    try:
        # 一次 stream 同时拿「经过的节点名」和「最终 state」，供消融工具调用组合正确率
        nodes_visited = []
        result = None
        for chunk in graph.stream(
            state,
            stream_mode=["updates", "values"],
            config=config,
        ):
            if isinstance(chunk, (list, tuple)) and len(chunk) == 2:
                mode, data = chunk[0], chunk[1]
                if mode == "updates" and isinstance(data, dict):
                    for node_name in data.keys():
                        nodes_visited.append(node_name)
                elif mode == "values" and isinstance(data, dict):
                    result = data
            elif isinstance(chunk, dict):
                result = chunk
        if result is None:
            result = {}
        return {
            "intent_slots": result.get("intent_slots"),
            "retrieval": result.get("retrieval"),
            "execution_plan": result.get("execution_plan"),
            "artifacts": result.get("artifacts"),
            "status": result.get("status"),
            "summary": result.get("summary"),
            "nodes_visited": nodes_visited,
        }
    except Exception:
        return {
            "intent_slots": None,
            "retrieval": None,
            "execution_plan": None,
            "artifacts": None,
            "status": {"stage": "error"},
            "summary": {"message": _FALLBACK_PLAN_MSG},
            "nodes_visited": [],
        }


_FALLBACK_PLAN_MSG = (
    "当前环境未就绪（如 Rhino Compute、知识库等），暂无法执行完整方案生成。\n\n"
    "您可以先进行参数或规范咨询，例如：围护结构热工参数、碳价取值范围。\n"
    "也可说明地块位置与约束，我再为您给出规划建议。"
)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    graph = build_graph()
    try:
        while True:
            payload = await websocket.receive_json()
            message = payload.get("message", "")
            rag_variant = payload.get("rag_variant")
            ablation = _merge_default_ablation(payload.get("ablation"))
            history = payload.get("history") or []
            state: Dict[str, Any] = {
                "user_query": message,
                "ablation": ablation,
                "conversation_history": history,
            }
            if rag_variant:
                state["rag_variant"] = rag_variant
            try:
                for chunk in graph.stream(
                    state,
                    stream_mode="updates",
                    config={"configurable": {"thread_id": "ws"}},
                ):
                    await _emit_updates(websocket, chunk)
            except Exception:
                await websocket.send_json({"event": "summary", "data": {"message": _FALLBACK_PLAN_MSG}})
            await websocket.send_json({"event": "complete"})
    except WebSocketDisconnect:
        return


async def _emit_updates(websocket: WebSocket, chunk: Dict[str, Any]) -> None:
    """chunk 形如 {node_name: node_output}，从 node_output.events 取出并下发前端。"""
    for _node_name, node_output in chunk.items():
        if not isinstance(node_output, dict):
            continue
        for ev in node_output.get("events", []):
            await websocket.send_json({"event": ev.get("event"), "data": ev.get("data")})
