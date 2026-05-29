# Curban Agent Neo4j 知识库

完全用 Neo4j 构建的 Curban Agent 知识库：以**意图/设计模式判断**为基础，在同一 DesignPattern 上扩展**参数包**（形体 + 热工 + scenario），实现「根据当前选中的 design_pattern 查参数包 → 填 state → NN → eval → optimize」。

## 前置条件

- Neo4j 4.x 或 5.x
- 环境变量：`NEO4J_URI`、`NEO4J_USER`、`NEO4J_PASSWORD`（可选，默认 user=neo4j, password=12345678）

## 构建知识库

```bash
# 在 curban-agent 根目录
export NEO4J_URI=bolt://localhost:7687
export NEO4J_USER=neo4j
export NEO4J_PASSWORD=your_password
python knowledge/scripts/build_kb.py
```

Windows: `.\scripts\build_kb.ps1`

或在 Neo4j Browser 中按顺序执行：

1. `01_design_patterns_with_params.cypher` — IntentClass、DesignPattern（id/keywords/priority + form_params, thermal_params, core_params, mode_name）
2. `02_rules_and_priority.cypher` — Rule、APPLIES_TO、PRIORITY_OVER
3. `03_scenario_constants.cypher` — ScenarioSet、ScenarioConstant、(DesignPattern)-[:DEFAULT_SCENARIO]->(ScenarioSet)-[:HAS_CONSTANT]->(ScenarioConstant)

## Schema 概要

| 节点 | 含义 | 关键属性 |
|------|------|----------|
| IntentClass | 意图类别 | id (A/AB/ABC/ABCD), name_zh, keywords |
| DesignPattern | 设计模式 + 参数包 | id (= pattern_id), name_zh, keywords, priority, form_params, thermal_params, core_params, mode_name, tags |
| Rule | 标注规则 | id, rule_type, content, example |
| ScenarioSet | 场景集合 | id (如 default) |
| ScenarioConstant | 场景常量 | name (EF_grid, EF_heat, G_annual, p_elec, p_carbon), value |

| 关系 | 含义 |
|------|------|
| Rule -[:APPLIES_TO]-> DesignPattern / IntentClass | 规则适用于某模式或意图 |
| DesignPattern -[:PRIORITY_OVER]-> DesignPattern | 匹配优先级 |
| DesignPattern -[:DEFAULT_SCENARIO]-> ScenarioSet | 模式使用的默认场景 |
| ScenarioSet -[:HAS_CONSTANT]-> ScenarioConstant | 场景包含的常量 |

## 与 Agent 的衔接

1. **意图/模式**：已由 intent 节点或上游 LLM+Neo4j 产出 `intent_slots.design_pattern`（如 INDUSTRIAL_SYNERGY、RENEWABLE_FIRST、DEFAULT）。
2. **按 pattern 取参**：设置 `ablation["USE_NEO4J_POLICY"] = "1"` 时，RAG 节点调用 `get_policy_by_pattern(design_pattern)`，从 Neo4j 查该模式的 form_policy、thermal_policy、scenario，写入 `state.retrieval`。
3. **执行**：plan → nn_geometry（若 USE_NN_GEOMETRY）或 collect_rhino → … → eval → optimize，与现有流水线一致。

## 参数格式

- **form_params / thermal_params**：与 `GraphRAGAdapter._parse_ranges` 兼容的字符串，形如 `key1:[lo,hi], key2:[lo,hi]`。
- **形体 10 维**：与 `geometry_proxy_nn.NN_INPUT_KEYS` 一致（pattern_seed_road, road_step_length, road_simplify, pattern_seed, industry_far, industry_road_count, sequence_seed, angle_seed, concave_subdiv_seed, support_building_seed）。
- **热工**：rho_pvt_roof, pvt_efficiency, COP_hp（与 eval.carbon_econ 一致）。
- **scenario**：EF_grid, EF_heat, G_annual, p_elec, p_carbon（由 ScenarioConstant 提供）。
