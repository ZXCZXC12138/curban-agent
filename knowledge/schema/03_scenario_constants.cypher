// =============================================================================
// Curban Agent 知识库（三）：场景常量（eval.carbon_econ 用）
// ScenarioSet 为默认场景；(DesignPattern)-[:DEFAULT_SCENARIO]->(ScenarioSet)-[:HAS_CONSTANT]->(ScenarioConstant)
// =============================================================================

// ----- 默认场景集 -----
MERGE (ss:ScenarioSet {id: 'default'})
SET ss.name_zh = '默认场景';

// ----- 场景常量（与 eval 中 scenario 键一致）并挂到 default 场景集 -----
MERGE (c1:ScenarioConstant {name: 'EF_grid'})
SET c1.value = 0.5, c1.unit = '';
MATCH (ss:ScenarioSet {id: 'default'}), (c1:ScenarioConstant {name: 'EF_grid'})
MERGE (ss)-[:HAS_CONSTANT]->(c1);

MERGE (c2:ScenarioConstant {name: 'EF_heat'})
SET c2.value = 0.3, c2.unit = '';
MATCH (ss:ScenarioSet {id: 'default'}), (c2:ScenarioConstant {name: 'EF_heat'})
MERGE (ss)-[:HAS_CONSTANT]->(c2);

MERGE (c3:ScenarioConstant {name: 'G_annual'})
SET c3.value = 1500, c3.unit = 'kWh/m2';
MATCH (ss:ScenarioSet {id: 'default'}), (c3:ScenarioConstant {name: 'G_annual'})
MERGE (ss)-[:HAS_CONSTANT]->(c3);

MERGE (c4:ScenarioConstant {name: 'p_elec'})
SET c4.value = 0.8, c4.unit = '元/kWh';
MATCH (ss:ScenarioSet {id: 'default'}), (c4:ScenarioConstant {name: 'p_elec'})
MERGE (ss)-[:HAS_CONSTANT]->(c4);

MERGE (c5:ScenarioConstant {name: 'p_carbon'})
SET c5.value = 50, c5.unit = '元/tCO2';
MATCH (ss:ScenarioSet {id: 'default'}), (c5:ScenarioConstant {name: 'p_carbon'})
MERGE (ss)-[:HAS_CONSTANT]->(c5);

// ----- 每个 DesignPattern 指向默认场景集 -----
MATCH (ss:ScenarioSet {id: 'default'})
MATCH (dp:DesignPattern)
MERGE (dp)-[:DEFAULT_SCENARIO]->(ss);
