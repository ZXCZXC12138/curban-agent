import csv
import json
import math
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Set, Tuple


class GraphRAGAdapter:
    def __init__(self, force_csv: bool = False) -> None:
        self.dataset_dir = Path(os.getenv("CURBAN_DATASET_DIR", "data/datasets/curban_agent_datasets_full_updated"))
        self.embedding_pattern = self.dataset_dir / "GraphRAG_Embedding_PatternCard.json"
        self.embedding_thermal = self.dataset_dir / "GraphRAG_Embedding_ThermalCard.json"
        self.use_neo4j = False if force_csv else (os.getenv("GRAPHRAG_USE_NEO4J", "true").lower() in {"1", "true", "yes"})
        self.neo4j_uri = os.getenv("NEO4J_URI", "").strip()
        self.neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        self.neo4j_password = os.getenv("NEO4J_PASSWORD", "12345678")
        self.weight_config_path = Path(
            os.getenv("GRAPHRAG_WEIGHT_CONFIG", Path(__file__).with_name("weights.json"))
        )
        self.weight_config = self._load_weight_config()

    def _load_weight_config(self) -> Dict[str, Any]:
        default = {
            "semantic_weight": 0.7,
            "hop_weight": 0.3,
            "param_weight": 1.0,
            "constraint_weight": 1.2,
            "clause_weight": 1.1,
            "tool_weight": 0.5,
            "severity_weights": {"high": 1.5, "medium": 1.0, "low": 0.5, "default": 1.0},
            "authority_weights": {"national": 1.5, "regional": 1.2, "default": 1.0},
        }
        try:
            if self.weight_config_path.exists():
                with self.weight_config_path.open("r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict):
                    default.update(data)
        except Exception:
            pass
        return default

    def _load_csv(self, name: str) -> List[Dict[str, str]]:
        path = self.dataset_dir / name
        if not path.exists():
            return []
        if name == "DesignPattern.csv":
            return self._load_design_patterns(path)
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [dict(row) for row in reader]

    def _load_from_neo4j(self) -> Dict[str, List[Dict[str, Any]]] | None:
        if not self.use_neo4j or not self.neo4j_uri:
            return None
        try:
            from neo4j import GraphDatabase  # type: ignore

            driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
            with driver.session() as session:
                patterns = session.run(
                    "MATCH (p:DesignPattern) "
                    "RETURN p.pattern_id AS pattern_id, p.mode_name AS mode_name, p.tags AS tags, "
                    "p.core_params AS core_params, p.form_params AS form_params, p.thermal_params AS thermal_params"
                ).data()
                param_slots = session.run(
                    "MATCH (p:ParamSlot) "
                    "RETURN p.param_id AS param_id, p.module AS module, p.key AS key, p.type AS type, "
                    "p.unit AS unit, p.min_value AS min_value, p.max_value AS max_value"
                ).data()
                thermal_slots = session.run(
                    "MATCH (p:ThermalParamSlot) "
                    "RETURN p.param_id AS param_id, p.module AS module, p.key AS key, p.type AS type, "
                    "p.unit AS unit, p.min_value AS min_value, p.max_value AS max_value"
                ).data()
                constants = session.run(
                    "MATCH (c:ScenarioConstant) "
                    "RETURN c.constant_id AS constant_id, c.name AS name, c.value AS value, c.unit AS unit"
                ).data()
            driver.close()
            return {
                "patterns": patterns,
                "param_slots": param_slots,
                "thermal_slots": thermal_slots,
                "constants": constants,
            }
        except Exception:
            return None

    def _extract_param_keys(self, policy: Dict[str, Any]) -> List[str]:
        keys: Set[str] = set()
        form_policy = policy.get("form_policy", {})
        thermal_policy = policy.get("thermal_policy", {})
        for entry in [form_policy.get("core_params", {}), form_policy.get("ranges", {})]:
            keys.update(entry.keys())
        for entry in [thermal_policy.get("core_params", {})]:
            keys.update(entry.keys())
        return sorted(key for key in keys if key)

    def _query_tools_and_clauses(self, param_keys: List[str], pattern_id: str | None = None) -> Dict[str, Any]:
        if not self.use_neo4j or not self.neo4j_uri:
            return {}

    def _multi_hop_scores(self, pattern_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        if not self.use_neo4j or not self.neo4j_uri or not pattern_ids:
            return {}
        try:
            from neo4j import GraphDatabase  # type: ignore

            driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
            with driver.session() as session:
                rows = session.run(
                    "UNWIND $pattern_ids AS pid "
                    "MATCH (dp:DesignPattern {pattern_id: pid}) "
                    "OPTIONAL MATCH (dp)-[r:HAS_FORM_PARAM|HAS_THERMAL_PARAM|HAS_CORE_PARAM]->(slot) "
                    "WITH dp, collect(DISTINCT slot.key) AS param_keys "
                    "OPTIONAL MATCH (c:Constraint)-[:CONSTRAINS_PARAMETER]->(p:Parameter) "
                    "WHERE p.parameterKey IN param_keys "
                    "WITH dp, param_keys, "
                    "sum(CASE c.severity "
                    "WHEN 'high' THEN $severity_high "
                    "WHEN 'medium' THEN $severity_medium "
                    "WHEN 'low' THEN $severity_low "
                    "ELSE $severity_default END) AS constraint_weight, "
                    "count(DISTINCT c) AS constraint_count "
                    "OPTIONAL MATCH (cl:RegulationClause)-[:CONSTRAINS_PARAMETER]->(p2:Parameter) "
                    "WHERE p2.parameterKey IN param_keys "
                    "WITH dp, param_keys, constraint_count, constraint_weight, "
                    "sum(CASE cl.authority "
                    "WHEN 'national' THEN $authority_national "
                    "WHEN 'regional' THEN $authority_regional "
                    "ELSE $authority_default END) AS clause_weight, "
                    "count(DISTINCT cl) AS clause_count "
                    "OPTIONAL MATCH (t:Tool) "
                    "WHERE any(key IN param_keys WHERE toLower(coalesce(t.inputs, "")) CONTAINS toLower(key)) "
                    "WITH dp, param_keys, constraint_count, constraint_weight, clause_count, clause_weight, "
                    "count(DISTINCT t) AS tool_count "
                    "RETURN dp.pattern_id AS pattern_id, "
                    "size(param_keys) AS param_count, "
                    "constraint_count AS constraint_count, "
                    "constraint_weight AS constraint_weight, "
                    "clause_count AS clause_count, "
                    "clause_weight AS clause_weight, "
                    "tool_count AS tool_count",
                    pattern_ids=pattern_ids,
                    severity_high=self.weight_config.get("severity_weights", {}).get("high", 1.5),
                    severity_medium=self.weight_config.get("severity_weights", {}).get("medium", 1.0),
                    severity_low=self.weight_config.get("severity_weights", {}).get("low", 0.5),
                    severity_default=self.weight_config.get("severity_weights", {}).get("default", 1.0),
                    authority_national=self.weight_config.get("authority_weights", {}).get("national", 1.5),
                    authority_regional=self.weight_config.get("authority_weights", {}).get("regional", 1.2),
                    authority_default=self.weight_config.get("authority_weights", {}).get("default", 1.0),
                ).data()
            driver.close()
            output: Dict[str, Dict[str, Any]] = {}
            for row in rows:
                output[row.get("pattern_id") or ""] = {
                    "param_count": row.get("param_count", 0),
                    "constraint_count": row.get("constraint_count", 0),
                    "constraint_weight": row.get("constraint_weight", 0.0),
                    "clause_count": row.get("clause_count", 0),
                    "clause_weight": row.get("clause_weight", 0.0),
                    "tool_count": row.get("tool_count", 0),
                }
            return output
        except Exception:
            return {}
        try:
            from neo4j import GraphDatabase  # type: ignore

            driver = GraphDatabase.driver(self.neo4j_uri, auth=(self.neo4j_user, self.neo4j_password))
            with driver.session() as session:
                tools = session.run(
                    "MATCH (s:WorkflowStage)-[:USES_TOOL]->(t:Tool) "
                    "RETURN s.id AS stage, t.id AS tool_id, t.name AS tool_name "
                    "ORDER BY s.id, t.id"
                ).data()

                clauses = []
                constraints = []
                if param_keys:
                    clauses = session.run(
                        "MATCH (c:RegulationClause)-[:CONSTRAINS_PARAMETER]->(p:Parameter) "
                        "WHERE p.parameterKey IN $keys "
                        "RETURN c.clause_id AS clause_id, c.title AS title, c.authority AS authority, "
                        "c.jurisdiction AS jurisdiction, c.parameterKey AS parameter_key, "
                        "c.comparisonOp AS comparison_op, c.limitValue AS limit_value, c.limitValue2 AS limit_value2",
                        keys=param_keys,
                    ).data()

                    constraints = session.run(
                        "MATCH (c:Constraint)-[:CONSTRAINS_PARAMETER]->(p:Parameter) "
                        "WHERE p.parameterKey IN $keys "
                        "RETURN c.id AS id, c.name AS name, c.parameterKey AS parameter_key, "
                        "c.comparisonOp AS comparison_op, c.limitValue AS limit_value, c.limitValue2 AS limit_value2, "
                        "c.severity AS severity, c.source AS source",
                        keys=param_keys,
                    ).data()

                graph_context: Dict[str, Any] = {}
                pattern_cards = []
                thermal_cards = []
                if pattern_id:
                    record = session.run(
                        "MATCH (dp:DesignPattern {pattern_id: $pattern_id}) "
                        "OPTIONAL MATCH (dp)-[r:HAS_FORM_PARAM|HAS_THERMAL_PARAM|HAS_CORE_PARAM]->(slot) "
                        "WITH dp, collect(DISTINCT {rel: type(r), key: slot.key, module: slot.module, unit: slot.unit}) AS slots "
                        "RETURN dp.pattern_id AS pattern_id, dp.mode_name AS mode_name, slots AS slots",
                        pattern_id=pattern_id,
                    ).single()
                    if record:
                        graph_context = dict(record)

                    pattern_cards = session.run(
                        "MATCH (:DesignPattern {pattern_id: $pattern_id})-[:HAS_PATTERN_CARD]->(c:PatternCard) "
                        "RETURN c.content AS content",
                        pattern_id=pattern_id,
                    ).data()
                    thermal_cards = session.run(
                        "MATCH (:DesignPattern {pattern_id: $pattern_id})-[:HAS_THERMAL_CARD]->(c:ThermalCard) "
                        "RETURN c.content AS content",
                        pattern_id=pattern_id,
                    ).data()
            driver.close()
            return {
                "tools": tools,
                "clauses": clauses,
                "constraints": constraints,
                "graph_context": graph_context,
                "pattern_cards": [row.get("content") for row in pattern_cards if row.get("content")],
                "thermal_cards": [row.get("content") for row in thermal_cards if row.get("content")],
            }
        except Exception:
            return {}

    def _split_csv_line(self, line: str, expected: int) -> List[str]:
        fields: List[str] = []
        current: List[str] = []
        depth = 0
        in_quote = False
        for ch in line:
            if ch == "'":
                in_quote = not in_quote
                current.append(ch)
                continue
            if ch == "[" and not in_quote:
                depth += 1
                current.append(ch)
                continue
            if ch == "]" and not in_quote and depth > 0:
                depth -= 1
                current.append(ch)
                continue
            if ch == "," and not in_quote and depth == 0:
                fields.append("".join(current).strip())
                current = []
                continue
            current.append(ch)
        fields.append("".join(current).strip())

        if len(fields) > expected:
            head = fields[: expected - 1]
            tail = ",".join(fields[expected - 1 :])
            return head + [tail]
        if len(fields) < expected:
            fields.extend([""] * (expected - len(fields)))
        return fields

    def _load_design_patterns(self, path: Path) -> List[Dict[str, str]]:
        rows: List[Dict[str, str]] = []
        with path.open("r", encoding="utf-8-sig") as handle:
            header = handle.readline()
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                fields = self._split_csv_line(line, expected=6)
                rows.append(
                    {
                        "pattern_id": fields[0],
                        "mode_name": fields[1],
                        "tags": fields[2],
                        "core_params": fields[3],
                        "form_params": fields[4],
                        "thermal_params": fields[5],
                    }
                )
        return rows

    def _load_jsonl(self, path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            return []
        records: List[Dict[str, Any]] = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                records.append(json.loads(line))
        return records

    def _parse_tags(self, raw: Any) -> List[str]:
        if isinstance(raw, list):
            return [str(tag).strip() for tag in raw if str(tag).strip()]
        cleaned = str(raw).strip().strip("'").strip('"')
        cleaned = cleaned.replace("[", "").replace("]", "")
        cleaned = cleaned.replace("'", "").replace('"', "")
        return [tag.strip() for tag in cleaned.split(",") if tag.strip()]

    def _parse_ranges(self, raw: str) -> Dict[str, List[float]]:
        cleaned = raw.strip().strip("'").strip('"')
        if not cleaned:
            return {}
        cleaned = cleaned.replace("'", "").replace('"', "")
        output: Dict[str, List[float]] = {}
        for match in re.findall(r"([A-Za-z0-9_\/]+)\s*:\s*\[\s*([0-9.]+)\s*,\s*([0-9.]+)\s*\]", cleaned):
            key, lo, hi = match
            try:
                output[key] = [float(lo), float(hi)]
            except ValueError:
                continue
        return output

    def _semantic_tags(self, text: str) -> List[str]:
        """与 DesignPattern 及评估期望对齐：支持 COMPACT_FIRST / INDUSTRY_FIRST 等。"""
        lower = text.lower()
        tags: List[str] = []
        if any(k in text for k in ["严寒", "寒冷", "severe cold"]):
            tags.append("severe_cold")
        if any(k in lower for k in ["pvt", "pv/t", "光伏", "光热"]):
            tags.append("pvt")
        if any(k in lower for k in ["net zero", "碳中和", "净零"]):
            tags.append("net_zero")
        if any(k in lower for k in ["balanced", "均衡"]):
            tags.append("balanced")
        if any(k in text for k in ["热工", "围护", "传热", "热阻", "保温", "气密", "遮阳", "窗墙比", "规范", "标准", "条款", "节能", "能效"]):
            tags.append("energy_saving")
        if any(k in text for k in ["产业", "碳价", "碳交易", "能耗", "建筑能耗"]) or any(k in lower for k in ["industry", "carbon price", "carbon trading"]):
            tags.append("industry")
        if any(k in text for k in ["紧凑", "compact"]):
            tags.append("compact")
        if not tags:
            tags.append("balanced")
        return list(dict.fromkeys(tags))

    def _query_embedding(self, text: str, dim: int) -> List[float]:
        seed = abs(hash(text)) % (10**6)
        rng = (math.sin(seed + idx) for idx in range(dim))
        return [float(value) for value in rng]

    def _cosine(self, a: List[float], b: List[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _score_patterns(
        self,
        query: str,
        patterns: List[Dict[str, Any]],
        hop_scores: Dict[str, Dict[str, Any]] | None = None,
    ) -> List[Dict[str, Any]]:
        embeddings = {item["pattern_id"]: item.get("embedding", []) for item in self._load_jsonl(self.embedding_pattern)}
        query_tags = set(self._semantic_tags(query))
        query_emb = self._query_embedding(query, len(next(iter(embeddings.values()), [])) or 4)
        scored: List[Dict[str, Any]] = []
        hop_scores = hop_scores or {}
        max_hop = 0.0
        for stats in hop_scores.values():
            score = float(stats.get("param_count", 0)) * float(self.weight_config.get("param_weight", 1.0))
            score += float(stats.get("constraint_weight", 0)) * float(self.weight_config.get("constraint_weight", 1.2))
            score += float(stats.get("clause_weight", 0)) * float(self.weight_config.get("clause_weight", 1.1))
            score += float(stats.get("tool_count", 0)) * float(self.weight_config.get("tool_weight", 0.5))
            if score > max_hop:
                max_hop = score

        for pattern in patterns:
            pattern_tags = set(self._parse_tags(pattern.get("tags", [])))
            overlap = len(query_tags & pattern_tags) / max(1, len(query_tags | pattern_tags))
            emb = embeddings.get(pattern.get("pattern_id", ""), [])
            cosine = self._cosine(query_emb, emb) if emb else 0.0
            base_score = overlap * 0.7 + cosine * 0.3

            stats = hop_scores.get(pattern.get("pattern_id", ""), {})
            hop_score = 0.0
            if max_hop > 0:
                raw = float(stats.get("param_count", 0)) * float(self.weight_config.get("param_weight", 1.0))
                raw += float(stats.get("constraint_weight", 0)) * float(self.weight_config.get("constraint_weight", 1.2))
                raw += float(stats.get("clause_weight", 0)) * float(self.weight_config.get("clause_weight", 1.1))
                raw += float(stats.get("tool_count", 0)) * float(self.weight_config.get("tool_weight", 0.5))
                hop_score = raw / max_hop

            score = round(
                base_score * float(self.weight_config.get("semantic_weight", 0.7))
                + hop_score * float(self.weight_config.get("hop_weight", 0.3)),
                3,
            )
            scored.append(
                {
                    "pattern": pattern,
                    "score": score,
                    "semantic_score": round(base_score, 3),
                    "hop_score": round(hop_score, 3),
                }
            )
        return sorted(scored, key=lambda item: item["score"], reverse=True)

    def _build_policy(self, pattern: Dict[str, Any], param_slots: List[Dict[str, str]], thermal_slots: List[Dict[str, str]], constants: List[Dict[str, str]]) -> Dict[str, Any]:
        form_ranges = self._parse_ranges(pattern.get("form_params", ""))
        thermal_ranges = self._parse_ranges(pattern.get("thermal_params", ""))
        core_ranges = self._parse_ranges(pattern.get("core_params", ""))

        form_policy = {
            "core_params": core_ranges,
            "tunable_params": [slot.get("key") for slot in param_slots if slot.get("key")],
            "seed_params": {"pattern_seed": [0, 10], "angle_seed": [0, 100], "assignment": "deferred"},
            "ranges": form_ranges,
        }
        thermal_policy = {
            "core_params": thermal_ranges,
            "tunable_params": [slot.get("key") for slot in thermal_slots if slot.get("key")],
        }
        scenario = {row.get("name"): float(row.get("value") or 0) for row in constants if row.get("name")}
        return {
            "mode": pattern.get("mode_name", ""),
            "tags": pattern.get("tags", []),
            "form_policy": form_policy,
            "thermal_policy": thermal_policy,
            "scenario": scenario,
        }

    def query(self, text: str) -> Dict[str, Any]:
        dataset = self._load_from_neo4j()
        if dataset:
            patterns = dataset["patterns"]
            param_slots = dataset["param_slots"]
            thermal_slots = dataset["thermal_slots"]
            constants = dataset["constants"]
        else:
            patterns = self._load_csv("DesignPattern.csv")
            param_slots = self._load_csv("ParamSlot.csv")
            thermal_slots = self._load_csv("ThermalParamSlot.csv")
            constants = self._load_csv("ScenarioConstants.csv")

        for pattern in patterns:
            pattern["tags"] = self._parse_tags(pattern.get("tags", ""))

        pattern_ids = [pattern.get("pattern_id") for pattern in patterns if pattern.get("pattern_id")]
        hop_scores = self._multi_hop_scores(pattern_ids)
        scored = self._score_patterns(text, patterns, hop_scores)
        topk = scored[:3]
        best = topk[0]["pattern"] if topk else {}

        policy = self._build_policy(best, param_slots, thermal_slots, constants)
        param_keys = self._extract_param_keys(policy)
        graph_meta = self._query_tools_and_clauses(param_keys, best.get("pattern_id"))
        evidence = {
            "topk": [item["pattern"].get("pattern_id") for item in topk],
            "scores": {item["pattern"].get("pattern_id"): item["score"] for item in topk},
            "semantic_scores": {item["pattern"].get("pattern_id"): item.get("semantic_score") for item in topk},
            "hop_scores": {item["pattern"].get("pattern_id"): item.get("hop_score") for item in topk},
        }

        return {
            "message": "GraphRAG 已完成检索并输出策略包。",
            "mode": policy.get("mode"),
            "tags": policy.get("tags"),
            "form_policy": policy.get("form_policy"),
            "thermal_policy": policy.get("thermal_policy"),
            "scenario": policy.get("scenario"),
            "tools": graph_meta.get("tools", []),
            "clauses": graph_meta.get("clauses", []),
            "constraints": graph_meta.get("constraints", []),
            "graph_context": graph_meta.get("graph_context", {}),
            "evidence": evidence,
            "confidence": int((topk[0]["score"] if topk else 0.5) * 100),
        }
