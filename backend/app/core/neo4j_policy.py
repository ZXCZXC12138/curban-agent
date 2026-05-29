# -*- coding: utf-8 -*-
"""
按 design_pattern 从 Neo4j 获取参数包（form_policy + thermal_policy + scenario），
供 Curban Agent 填入 state.retrieval，再走 NN → eval → optimize。
与 neo4j_kb 知识库结构一致。
"""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List


def _parse_ranges(raw: str) -> Dict[str, List[float]]:
    cleaned = (raw or "").strip().strip("'").strip('"').replace("'", "").replace('"', "")
    out: Dict[str, List[float]] = {}
    for m in re.findall(r"([A-Za-z0-9_\/]+)\s*:\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]", cleaned):
        key, lo, hi = m[0], m[1], m[2]
        try:
            out[key] = [float(lo), float(hi)]
        except ValueError:
            continue
    return out


def get_policy_by_pattern(design_pattern_id: str, skip_scenario: bool = False) -> Dict[str, Any]:
    """
    根据当前选中的 design_pattern（DesignPattern.id）从 Neo4j 查该模式对应的参数包，
    返回与 GraphRAG query() 兼容的 retrieval 结构：form_policy, thermal_policy, scenario, mode, tags。
    若 skip_scenario=True，仅查 DesignPattern（第一跳），scenario 用默认值（消融第二跳）。
    """
    uri = os.getenv("NEO4J_URI", "").strip()
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "12345678")
    if not uri:
        return _empty_retrieval(design_pattern_id)

    try:
        from neo4j import GraphDatabase
    except ImportError:
        return _empty_retrieval(design_pattern_id)

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session() as session:
            # 1) DesignPattern（id 或 pattern_id 一致）
            r = session.run(
                "MATCH (dp:DesignPattern) WHERE dp.id = $id OR dp.pattern_id = $id "
                "RETURN dp.id AS id, dp.pattern_id AS pattern_id, dp.mode_name AS mode_name, "
                "dp.tags AS tags, dp.form_params AS form_params, dp.thermal_params AS thermal_params, dp.core_params AS core_params",
                id=design_pattern_id,
            )
            row = r.single()
            if not row:
                return _empty_retrieval(design_pattern_id)

            form_ranges = _parse_ranges(row.get("form_params") or "")
            thermal_ranges = _parse_ranges(row.get("thermal_params") or "")
            core_ranges = _parse_ranges(row.get("core_params") or "")

            form_policy = {
                "core_params": core_ranges,
                "tunable_params": list(form_ranges.keys()),
                "seed_params": {"pattern_seed": [0, 10], "angle_seed": [0, 100], "assignment": "deferred"},
                "ranges": form_ranges,
            }
            thermal_policy = {
                "core_params": thermal_ranges,
                "tunable_params": list(thermal_ranges.keys()),
            }

            # 2) Scenario: (DesignPattern)-[:DEFAULT_SCENARIO]->(ScenarioSet)-[:HAS_CONSTANT]->(ScenarioConstant)
            # 消融：skip_scenario=True 时不查第二跳，用默认 scenario
            if skip_scenario:
                scenario = dict(_empty_retrieval(design_pattern_id).get("scenario", {}))
            else:
                r2 = session.run(
                    "MATCH (dp:DesignPattern)-[:DEFAULT_SCENARIO]->(ss:ScenarioSet)-[:HAS_CONSTANT]->(c:ScenarioConstant) "
                    "WHERE dp.id = $id OR dp.pattern_id = $id "
                    "RETURN c.name AS name, c.value AS value",
                    id=design_pattern_id,
                )
                scenario = {}
                for rec in r2:
                    name = rec.get("name")
                    if name:
                        try:
                            scenario[name] = float(rec.get("value") or 0)
                        except (TypeError, ValueError):
                            scenario[name] = 0.0

                if not scenario:
                    scenario = {"EF_grid": 0.5, "EF_heat": 0.3, "G_annual": 1500.0, "p_elec": 0.8, "p_carbon": 50.0}

            tags = row.get("tags")
            if tags is None:
                tags = []
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            return {
                "message": "Neo4j 按 design_pattern 已返回参数包。",
                "mode": row.get("mode_name") or design_pattern_id,
                "tags": tags,
                "form_policy": form_policy,
                "thermal_policy": thermal_policy,
                "scenario": scenario,
                "tools": [],
                "clauses": [],
                "constraints": [],
                "evidence": {"pattern_id": design_pattern_id},
                "confidence": 80,
            }
    finally:
        driver.close()


def _empty_retrieval(design_pattern_id: str) -> Dict[str, Any]:
    from ..agents.nodes.geometry_proxy_nn import NN_INPUT_RANGES

    form_ranges = {k: [lo, hi] for k, (lo, hi) in NN_INPUT_RANGES.items()}
    thermal_ranges = {"rho_pvt_roof": [0.4, 0.8], "pvt_efficiency": [0.15, 0.25], "COP_hp": [2.5, 4.0]}
    scenario = {"EF_grid": 0.5, "EF_heat": 0.3, "G_annual": 1500.0, "p_elec": 0.8, "p_carbon": 50.0}
    return {
        "message": "Neo4j 未连接或未找到该 pattern，使用默认参数包。",
        "mode": design_pattern_id or "DEFAULT",
        "tags": ["balanced"],
        "form_policy": {
            "core_params": {},
            "tunable_params": list(form_ranges.keys()),
            "seed_params": {"pattern_seed": [0, 10], "angle_seed": [0, 100], "assignment": "deferred"},
            "ranges": form_ranges,
        },
        "thermal_policy": {"core_params": thermal_ranges, "tunable_params": list(thermal_ranges.keys())},
        "scenario": scenario,
        "tools": [],
        "clauses": [],
        "constraints": [],
        "evidence": {},
        "confidence": 50,
    }
