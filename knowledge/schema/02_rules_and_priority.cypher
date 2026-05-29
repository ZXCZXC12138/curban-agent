// =============================================================================
// Curban Agent 知识库（二）：规则与优先级
// Rule -[:APPLIES_TO]-> DesignPattern/IntentClass；DesignPattern -[:PRIORITY_OVER]-> DesignPattern
// =============================================================================

// ----- Rule：DEFAULT 参数查询 -----
MATCH (d:DesignPattern {id: 'DEFAULT'})
MERGE (r1:Rule {id: 'rule_default_param'})
SET r1.rule_type = 'DEFAULT_RULE',
    r1.content = '仅问参数/规范/数值、未表达设计模式倾向时标 DEFAULT。示例：碳价取值范围、热泵COP合理范围、窗墙比上限。',
    r1.example = '碳价取值范围是多少'
MERGE (r1)-[:APPLIES_TO]->(d);

// ----- Rule：RENEWABLE vs ENERGY 边界 -----
MATCH (r:DesignPattern {id: 'RENEWABLE_FIRST'}), (e:DesignPattern {id: 'ENERGY_FIRST'})
MERGE (r2:Rule {id: 'rule_renewable_first'})
SET r2.rule_type = 'BOUNDARY',
    r2.content = '话术含可再生能源/风光/储能/绿电/光伏/风电等且在做方案时标 RENEWABLE_FIRST；仅建筑能源/能效/热泵且未强调可再生能源时标 ENERGY_FIRST。',
    r2.example = '可再生能源优先做方案'
MERGE (r2)-[:APPLIES_TO]->(r)
MERGE (r2)-[:APPLIES_TO]->(e);

// ----- PRIORITY_OVER（可选，便于检索时按序解释） -----
MATCH (a:DesignPattern {id: 'RENEWABLE_FIRST'}), (b:DesignPattern {id: 'ENERGY_FIRST'})
MERGE (a)-[:PRIORITY_OVER]->(b);

MATCH (b:DesignPattern {id: 'ENERGY_FIRST'}), (c:DesignPattern {id: 'INDUSTRIAL_SYNERGY'})
MERGE (b)-[:PRIORITY_OVER]->(c);

MATCH (c:DesignPattern {id: 'INDUSTRIAL_SYNERGY'}), (d:DesignPattern {id: 'LOW_CARBON_TRANSPORT'})
MERGE (c)-[:PRIORITY_OVER]->(d);

MATCH (d:DesignPattern {id: 'LOW_CARBON_TRANSPORT'}), (e:DesignPattern {id: 'GREEN_BUILDING'})
MERGE (d)-[:PRIORITY_OVER]->(e);

MATCH (e:DesignPattern {id: 'GREEN_BUILDING'}), (f:DesignPattern {id: 'CARBON_SINK'})
MERGE (e)-[:PRIORITY_OVER]->(f);

MATCH (f:DesignPattern {id: 'CARBON_SINK'}), (def:DesignPattern {id: 'DEFAULT'})
MERGE (f)-[:PRIORITY_OVER]->(def);
