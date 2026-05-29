from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set

from .csv_store import CSVGraphStore


class KGWriter:
    def __init__(self) -> None:
        self.uri = os.getenv("NEO4J_URI", "").strip()
        self.user = os.getenv("NEO4J_USER", "neo4j")
        self.password = os.getenv("NEO4J_PASSWORD", "12345678")
        self.csv_dir = os.getenv("CSV_BASE_DIR", "data/csv_sources")
        self._parameter_cache: Set[str] | None = None

    def _driver(self):
        from neo4j import GraphDatabase  # type: ignore

        if not self.uri:
            return None
        return GraphDatabase.driver(self.uri, auth=(self.user, self.password))

    def list_parameter_keys(self) -> Set[str]:
        if self._parameter_cache is not None:
            return self._parameter_cache

        driver = self._driver()
        if driver is None:
            self._parameter_cache = set()
            return self._parameter_cache

        with driver.session() as session:
            rows = session.run(
                "MATCH (p:Parameter) WHERE p.parameterKey IS NOT NULL AND p.parameterKey <> '' "
                "RETURN p.parameterKey AS key"
            ).data()
        driver.close()
        self._parameter_cache = {row.get("key") for row in rows if row.get("key")}
        return self._parameter_cache

    def upsert_parameter_values(
        self, plan_option_id: str, values: Dict[str, Any], role: str = "Input", source: str = "agent"
    ) -> Dict[str, Any]:
        if not values:
            return {"updated": [], "skipped": []}

        parameter_keys = self.list_parameter_keys()
        valid_values = {key: value for key, value in values.items() if key in parameter_keys}
        skipped = [key for key in values.keys() if key not in parameter_keys]

        driver = self._driver()
        if driver is None:
            return {"updated": [], "skipped": skipped, "reason": "neo4j_not_configured"}

        updated: List[str] = []
        now = datetime.now(timezone.utc).isoformat()
        with driver.session() as session:
            for key, value in valid_values.items():
                pv_id = f"PV_{key}"
                session.run(
                    "MATCH (p:Parameter {parameterKey: $parameter_key}) "
                    "MATCH (po:PlanOption {id: $plan}) "
                    "OPTIONAL MATCH (po)-[:HAS_PARAMETER_VALUE]->(pv:ParameterValue)-[:FOR_PARAMETER]->(p) "
                    "WITH p, po, pv "
                    "FOREACH (_ IN CASE WHEN pv IS NULL THEN [1] ELSE [] END | "
                    "  CREATE (pv_new:ParameterValue {id: $pv_id, name: $pv_name, value: $value, unit: p.unit, role: $role, source: $source, created_at: $now, updated_at: $now}) "
                    "  CREATE (po)-[:HAS_PARAMETER_VALUE]->(pv_new) "
                    "  CREATE (pv_new)-[:FOR_PARAMETER]->(p) "
                    ") "
                    "FOREACH (_ IN CASE WHEN pv IS NOT NULL THEN [1] ELSE [] END | "
                    "  SET pv.value = $value, pv.role = $role, pv.source = $source, pv.updated_at = $now "
                    ")",
                    plan=plan_option_id,
                    parameter_key=key,
                    pv_id=pv_id,
                    pv_name=f"{key}_value",
                    value=value,
                    role=role,
                    source=source,
                    now=now,
                )
                updated.append(key)
        driver.close()
        return {"updated": updated, "skipped": skipped}

    def upsert_metrics(self, plan_option_id: str, metrics: Dict[str, Any]) -> Dict[str, Any]:
        if not metrics:
            return {"updated": []}

        driver = self._driver()
        if driver is None:
            return {"updated": [], "reason": "neo4j_not_configured"}

        updated: List[str] = []
        now = datetime.now(timezone.utc).isoformat()
        with driver.session() as session:
            for key, value in metrics.items():
                metric_id = f"{plan_option_id}:{key}"
                session.run(
                    "MATCH (po:PlanOption {id: $plan}) "
                    "MERGE (m:Metric {id: $metric_id}) "
                    "ON CREATE SET m.created_at = $now "
                    "SET m.name = $name, m.value = $value, m.source = $source, m.updated_at = $now "
                    "MERGE (po)-[:HAS_METRIC]->(m)",
                    plan=plan_option_id,
                    metric_id=metric_id,
                    name=key,
                    value=value,
                    source="agent",
                    now=now,
                )
                session.run(
                    "MATCH (m:Metric {id: $metric_id}) "
                    "MATCH (md:MetricDefinition) "
                    "WHERE md.name = $name OR md.id = $metric_def_id "
                    "MERGE (md)-[:DEFINES_METRIC]->(m)",
                    metric_id=metric_id,
                    name=key,
                    metric_def_id=f"metric_{key}",
                )
                updated.append(key)
        driver.close()
        return {"updated": updated}

    def update_csv_parameter(self, plan_option_id: str, parameter_key: str, value: Any) -> Dict[str, Any]:
        csv_dir = os.getenv("CSV_BASE_DIR", "data/csv_sources")
        store = CSVGraphStore(Path(csv_dir))
        node_id, status = store.update_parameter_value(parameter_key, str(value), plan_option_id)
        return {"parameter_value_id": node_id, "status": status}
