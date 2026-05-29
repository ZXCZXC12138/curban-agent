from __future__ import annotations

import os
from typing import Any, Dict

from ...core.rhino_compute import RhinoComputeClient


def run_definition(args: Dict[str, Any]) -> Dict[str, Any]:
    definition = args.get("definition", "")
    inputs = args.get("inputs", {})
    endpoint = os.getenv("RHINO_COMPUTE_URL", "").strip()
    if endpoint:
        client = RhinoComputeClient(endpoint)
        return client.run_definition(definition, inputs)

    return {
        "definition": definition,
        "inputs": inputs,
        "status": "mocked",
        "message": "Rhino.Compute not configured. Returning placeholder output.",
        "geometry": {
            "parcel_curve_ids": ["parcel_mock_1", "parcel_mock_2"],
            "road_curve_ids": ["road_mock_1"],
            "brep_ids": ["brep_mock_1", "brep_mock_2"],
        },
    }
