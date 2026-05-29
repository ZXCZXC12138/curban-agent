from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass
class Node:
    row: Dict[str, str]

    @property
    def id(self) -> str:
        return self.row.get("id", "")

    @property
    def labels(self) -> List[str]:
        return [label.strip() for label in self.row.get("labels", "").split(";") if label.strip()]

    @property
    def parameter_key(self) -> str:
        return self.row.get("parameterKey", "")

    @property
    def name(self) -> str:
        return self.row.get("name", "")

    @property
    def unit(self) -> str:
        return self.row.get("unit", "")

    @property
    def value(self) -> str:
        return self.row.get("value", "")


@dataclass
class Relationship:
    start_id: str
    end_id: str
    rel_type: str
    properties: str


class CSVGraphStore:
    def __init__(self, base_dir: Path, nodes_csv: str = "nodes.csv", rels_csv: str = "relationships.csv") -> None:
        if not base_dir.is_absolute():
            project_root = Path(__file__).resolve().parents[3]
            base_dir = (project_root / base_dir).resolve()
        self.base_dir = base_dir
        self.nodes_path = base_dir / nodes_csv
        self.rels_path = base_dir / rels_csv

    def _read_nodes(self) -> List[Node]:
        with self.nodes_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [Node(row) for row in reader]

    def _read_relationships(self) -> List[Relationship]:
        with self.rels_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            rels: List[Relationship] = []
            for row in reader:
                rels.append(
                    Relationship(
                        start_id=row.get("start_id", ""),
                        end_id=row.get("end_id", ""),
                        rel_type=row.get("type", ""),
                        properties=row.get("properties", ""),
                    )
                )
            return rels

    def get_plan_context(self, plan_option_id: str) -> Dict[str, object]:
        nodes = self._read_nodes()
        rels = self._read_relationships()
        node_by_id = {n.id: n for n in nodes}

        def _related(rel_type: str) -> Optional[Node]:
            for rel in rels:
                if rel.start_id == plan_option_id and rel.rel_type == rel_type:
                    return node_by_id.get(rel.end_id)
            return None

        design_pattern = _related("HAS_DESIGN_PATTERN")
        scenario = _related("HAS_SCENARIO")
        climate = _related("HAS_CLIMATE_ZONE")

        params: Dict[str, Dict[str, str]] = {}
        for rel in rels:
            if rel.start_id != plan_option_id or rel.rel_type != "HAS_PARAMETER_VALUE":
                continue
            pv = node_by_id.get(rel.end_id)
            if not pv:
                continue
            for rel2 in rels:
                if rel2.start_id == pv.id and rel2.rel_type == "FOR_PARAMETER":
                    param = node_by_id.get(rel2.end_id)
                    if param and param.parameter_key:
                        params[param.parameter_key] = {
                            "value": pv.value,
                            "unit": param.unit,
                        }
                    break

        tags = [t for t in [scenario.name if scenario else None, climate.name if climate else None] if t]
        return {
            "plan_option_id": plan_option_id,
            "design_pattern": design_pattern.name if design_pattern else "",
            "tags": tags,
            "parameters": params,
        }
