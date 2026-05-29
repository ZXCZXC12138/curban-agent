from __future__ import annotations

import os
from typing import Any, Dict


def _split_ids(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def select_curves(args: Dict[str, Any]) -> Dict[str, Any]:
    prompt = args.get("prompt", "Select curves")
    mocked = os.getenv("RHINO_SELECTION_IDS", "").strip()
    if mocked:
        return {"curve_ids": _split_ids(mocked), "prompt": prompt, "status": "mocked"}

    return {
        "curve_ids": [],
        "prompt": prompt,
        "status": "needs_user_input",
        "message": "Rhino is not connected. Provide geometry IDs or configure an MCP server.",
    }
