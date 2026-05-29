from __future__ import annotations

from typing import Any, Dict, List


def push_event(state: Dict[str, Any], event: str, data: Dict[str, Any]) -> List[Dict[str, Any]]:
    events = list(state.get("events", []))
    events.append({"event": event, "data": data})
    return events


def merge_status(state: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    status = dict(state.get("status", {}))
    status.update(updates)
    return status
