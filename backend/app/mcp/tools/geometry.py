from __future__ import annotations

from typing import Any, Dict, List


def derive_vars(args: Dict[str, Any]) -> Dict[str, Any]:
    brep_ids: List[str] = args.get("brep_ids", [])
    count = max(1, len(brep_ids))
    return {
        "A_roof": 1200.0 * count,
        "A_facade_south": 800.0 * count,
        "A_facade_east": 600.0 * count,
        "A_envelope": 2600.0 * count,
        "V_building": 15000.0 * count,
        "GFA": 5000.0 * count,
    }
