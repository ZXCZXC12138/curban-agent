# CUrban Agent

零碳园区规划 Agent（LangGraph + FastAPI + Next.js + Neo4j）。

本目录由 `zerocarbon_run` 精简复制而来：运行代码在 `backend/`、`frontend/`、`knowledge/`、`data/`；论文与实验在 `research/`。

## 快速启动

```powershell
cd C:\Users\Administrator\Desktop\test\test\curban-agent
copy .env.example .env   # 首次：填入 QWEN_API_KEY 等
python -m venv .venv
.\.venv\Scripts\pip install -r backend\requirements.txt
cd frontend; npm install; cd ..
.\scripts\build_kb.ps1    # Neo4j 已启动时导入知识库
.\scripts\start.ps1       # 后端 :8000 + 前端 :3000
```

- 前端：http://localhost:3000  
- 后端：http://127.0.0.1:8000/health  

## 目录

| 路径 | 说明 |
|------|------|
| `backend/app/` | FastAPI、`agents/graph.py` 与各 node |
| `knowledge/schema/` | Neo4j Cypher |
| `knowledge/scripts/build_kb.py` | 建库脚本 |
| `data/csv_sources/` | CSV 回退与 persist |
| `data/datasets/` | GraphRAG 数据集 CSV |
| `frontend/` | Next.js 聊天 UI |
| `docs/` | 架构与知识图谱等技术文档 |
| `research/` | 论文、实验脚本、消融工具（不参与日常运行） |

## Docker（可选）

```powershell
docker compose up --build
```

需自备 `.env`（可参考 `.env.example`）。
