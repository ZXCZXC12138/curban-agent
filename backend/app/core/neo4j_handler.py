import os
from pathlib import Path
from typing import Dict, Any

from .csv_store import CSVGraphStore


class Neo4jHandler:
    def __init__(self, uri: str, auth: str):
        self.uri = uri
        self.auth = auth

    def _driver(self):
        from neo4j import GraphDatabase  # type: ignore
        user, password = self.auth.split("/", 1)
        return GraphDatabase.driver(self.uri, auth=(user, password))

    def get_plan_context(self, plan_option_id: str) -> Dict[str, Any]:
        try:
            driver = self._driver()
            context: Dict[str, Any] = {"plan_option_id": plan_option_id}
            with driver.session() as session:
                dp = session.run(
                    "MATCH (po:PlanOption {id: $plan})-[:HAS_DESIGN_PATTERN]->(dp:DesignPattern) "
                    "RETURN dp.pattern_id AS pattern_id, dp.mode_name AS mode_name",
                    plan=plan_option_id,
                ).single()
                sc = session.run(
                    "MATCH (po:PlanOption {id: $plan})-[:HAS_SCENARIO]->(sc:Scenario) "
                    "RETURN sc.name AS name",
                    plan=plan_option_id,
                ).single()
                cz = session.run(
                    "MATCH (po:PlanOption {id: $plan})-[:HAS_CLIMATE_ZONE]->(cz:ClimateZone) "
                    "RETURN cz.name AS name",
                    plan=plan_option_id,
                ).single()

                params = session.run(
                    "MATCH (po:PlanOption {id: $plan})-[:HAS_PARAMETER_VALUE]->(pv:ParameterValue)-[:FOR_PARAMETER]->(p:Parameter) "
                    "RETURN p.parameterKey AS key, pv.value AS value, p.unit AS unit",
                    plan=plan_option_id,
                ).data()
            driver.close()
        except Exception:
            csv_dir = Path(os.getenv("CSV_BASE_DIR", "data/csv_sources"))
            return CSVGraphStore(csv_dir).get_plan_context(plan_option_id)

        if dp:
            context["design_pattern"] = dp.get("pattern_id") or dp.get("mode_name") or ""
        else:
            context["design_pattern"] = ""
        tags = []
        if sc and sc.get("name"):
            tags.append(sc["name"])
        if cz and cz.get("name"):
            tags.append(cz["name"])
        context["tags"] = tags
        context["parameters"] = {
            row["key"]: {"value": row["value"], "unit": row.get("unit", "")} for row in params if row.get("key")
        }
        return context

    def _to_float(self, value: Any, default: float = 0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def compute_objectives(self, parameters: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        def get(key: str, default: float = 0.0) -> float:
            entry = parameters.get(key, {})
            return self._to_float(entry.get("value"), default)

        grid_emission = get("grid_emission_factor", 0.5)
        heat_emission = get("heat_emission_factor", 0.3)
        grid_electricity = get("grid_electricity", 10000.0)
        total_heat = get("total_heat_demand", 8000.0)
        forest_sink = get("forest_area", 10.0) * get("forest_sink_rate", 10000.0)
        crop_sink = get("crop_area", 50.0) * get("crop_sink_rate", 5000.0)

        carbon = grid_emission * grid_electricity + heat_emission * total_heat - forest_sink - crop_sink

        annual_solar = get("annual_solar_radiation", 1500.0)
        pvt_area = get("pvt_area", 1000.0)
        pvt_eff = get("pvt_electric_efficiency", 0.15)
        pv_energy = annual_solar * pvt_area * pvt_eff / 1000.0

        carbon_price = get("carbonPrice_avg", 62.36)
        economy = max(0.0, 1.0 - (carbon * carbon_price) / 1_000_000)

        return {
            "carbon": f"{carbon:.2f}",
            "pv": f"{pv_energy:,.0f}",
            "economy": f"{economy:.3f}",
        }

    def query_metrics(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        plan_id = payload.get("plan_option_id") or os.getenv("PLAN_OPTION_ID", "PO_Naiman_RealSite_A")
        context = self.get_plan_context(plan_id)
        parameters = context.get("parameters", {})
        return self.compute_objectives(parameters)
