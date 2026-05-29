#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
执行 Neo4j 知识库构建脚本（01 -> 02 -> 03）。
依赖：neo4j 驱动、NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD 环境变量。
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path


def run_cypher_file(session, path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    # 去掉单行注释和空行，按分号拆成单条（保留 MERGE/MATCH 同句）
    lines = []
    for line in text.splitlines():
        line = re.sub(r"//.*$", "", line).strip()
        if line:
            lines.append(line)
    block = "\n".join(lines)
    # 按分号拆成单条语句（Neo4j 允许多语句用分号分隔）
    statements = [s.strip() for s in re.split(r";\s*", block) if s.strip()]
    for stmt in statements:
        if stmt:
            session.run(stmt)


def main() -> None:
    uri = os.getenv("NEO4J_URI", "").strip()
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "12345678")
    if not uri:
        print("NEO4J_URI 未设置，请设置后重试。", file=sys.stderr)
        sys.exit(1)

    try:
        from neo4j import GraphDatabase
    except ImportError:
        print("请安装 neo4j: pip install neo4j", file=sys.stderr)
        sys.exit(1)

    root = Path(__file__).resolve().parent.parent / "schema"
    order = ["01_design_patterns_with_params.cypher", "02_rules_and_priority.cypher", "03_scenario_constants.cypher"]

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        with driver.session() as session:
            for name in order:
                path = root / name
                if not path.exists():
                    print(f"跳过（不存在）: {name}")
                    continue
                print(f"执行: {name}")
                run_cypher_file(session, path)
        print("知识库构建完成。")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
