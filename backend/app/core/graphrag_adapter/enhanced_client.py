from typing import Dict, Any

from .client import GraphRAGAdapter


class GraphRAGAdapterEnhanced:
    """Enhanced adapter wrapper with extra debug metadata."""

    def __init__(self, force_csv: bool = False) -> None:
        self.base = GraphRAGAdapter(force_csv=force_csv)

    def query(self, text: str) -> Dict[str, Any]:
        result = self.base.query(text)
        result["debug"] = {
            "adapter": "enhanced",
            "note": "Using dataset-based policy package builder.",
        }
        return result
