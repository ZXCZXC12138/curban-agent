# CUrban Agent 知识图谱：CSV 数据、Schema、参数字段与数据治理

> 版本基准：`curban-agent` 仓库  
> 知识数据路径：`data/`、`knowledge/`

---

## 一、数据来源总览

项目知识数据分 **三层**：

| 层级 | 路径 | 构建方式 | 运行时角色 |
|------|------|----------|------------|
| **A. Cypher 精简库** | `knowledge/schema/01~03.cypher` | `knowledge/scripts/build_kb.py` | **主路径**：`get_policy_by_pattern()` |
| **B. 通用图 CSV** | `data/csv_sources/nodes.csv` + `relationships.csv` | 实验脚本 `import_full_kg_from_csv.py` | 方案/参数/约束/条款；persist 写回 |
| **C. Curban 数据集 CSV** | `data/datasets/curban_agent_datasets_full_updated/*.csv` | 同上 import 脚本 | GraphRAG、槽位/策略/工具/方程扩展节点 |

```mermaid
flowchart LR
    subgraph Build["建库"]
        C1[01~03.cypher]
        CSV1[nodes.csv + relationships.csv]
        CSV2[datasets/*.csv]
    end
    NEO[(Neo4j)]
    C1 -->|build_kb.py 默认| NEO
    CSV1 -->|import_full_kg 可选| NEO
    CSV2 -->|import_full_kg 可选| NEO
    NEO --> RAG[RAG / neo4j_policy]
    CSV1 --> GRA[GraphRAGAdapter 回退]
    CSV2 --> GRA
```

---

## 二、CSV 文件清单与字段

### 2.1 `data/csv_sources/`（通用属性图，2 个文件）

#### `nodes.csv`（约 100 行，多标签合一表）

**公共列（所有节点类型共用）：**

| 列名 | 含义 | 数据治理说明 |
|------|------|----------------|
| `id` | 节点唯一 ID | 主键，导入 Neo4j 时作为 `n.id` |
| `labels` | Neo4j 标签 | 单标签，如 DesignPattern、Parameter |
| `name` | 显示名 | 中文业务名 |
| `parameterKey` | 参数键 | Parameter / Constraint 使用 |
| `value` | 数值 | ParameterValue 使用 |
| `unit` | 单位 | 与 parameterKey 配套 |
| `role` | 角色 | Input / ScenarioDefault 等 |
| `source` | 数据来源 | 政策 PDF、seed、agent 等 |
| `comparisonOp` | 比较符 | Constraint：`<=`、`between`、`>=` |
| `limitValue` / `limitValue2` | 约束上下界 | between 时两值 |
| `severity` | 严重级别 | Hard / Warn |
| `docId` ~ `rawText` | 法规文档元数据 | SourceDocument、RegulationClause 溯源 |

**节点标签（labels）及典型实例：**

| 标签 | 示例 id | 用途 |
|------|---------|------|
| DesignPattern | `DP_IndustrialSynergy` | 设计模式（与 Cypher 库 id 命名不同） |
| Scenario | `SC_Winter` | 情景 |
| ClimateZone | `CZ_SevereCold` | 气候区 |
| PlanOption | `PO_Naiman_RealSite_A` | 规划方案（persist 目标，`PLAN_OPTION_ID`） |
| Parameter | `PA_electricityPrice_procurement` | 参数定义（parameterKey） |
| ParameterValue | `PV_electricityPrice_procurement` | 参数取值 |
| Constraint | `C_elec_procurement_range` | 校核规则 |
| SourceDocument | `DOC_PriceCarbon` | 文献/政策汇编 |
| RegulationClause | （若有） | 条款节点 |

**Parameter 类参数示例（经济/能源输入）：**

`electricityPrice_procurement`、`electricityPrice_flat`、`tou_peakFactor_*`、`feedInTariff_mechanism`、`heatPrice_*`、`gasPrice_*`、`carbonPrice_avg/high`、`discountRate`、`analysisPeriod`、`pvLifetime`、`heatPumpLifetime`、`storageLifetime_*` 等。

#### `relationships.csv`

| 列名 | 含义 |
|------|------|
| `start_id` | 起点节点 id |
| `end_id` | 终点节点 id |
| `type` | 关系类型 |
| `properties` | 扩展属性（多为空） |

**关系类型（type）：**

| 关系 | 语义 | 示例 |
|------|------|------|
| `HAS_SCENARIO` | 方案/模式 → 情景 | PlanOption → Scenario |
| `HAS_CLIMATE_ZONE` | → 气候区 | PlanOption → ClimateZone |
| `HAS_DESIGN_PATTERN` | 方案 → 设计模式 | PlanOption → DesignPattern |
| `HAS_PARAMETER_VALUE` | 方案 → 参数值 | PlanOption → ParameterValue |
| `FOR_PARAMETER` | 参数值 → 参数定义 | ParameterValue → Parameter |
| `TARGETS_PARAMETER` | 约束 → 参数 | Constraint → Parameter |
| `HAS_CLAUSE` / `FROM_DOCUMENT` | 条款溯源 | （法规链） |

---

### 2.2 `data/datasets/curban_agent_datasets_full_updated/`（25 个 CSV）

| 文件 | 主键/关联键 | 核心字段 | 图谱映射（import 后） |
|------|-------------|----------|------------------------|
| **DesignPattern.csv** | `pattern_id` | `mode_name`, `tags`, `core_params`, `form_params`, `thermal_params` | 节点 `DesignPattern`（与 Cypher 可 MERGE 冲突需注意 id） |
| **ParamSlot.csv** | `param_id`, `key` | `module`, `type`, `unit`, `min_value`, `max_value`, `role`, `strategy`, `rec_min/max`, `tunable`, `priority`, `description` | `ParamSlot` |
| **ThermalParamSlot.csv** | 同上 | 热工槽位（COP_hp, U_wall, U_roof, PV/T_efficiency…） | `ThermalParamSlot` |
| **ParamPolicy.csv** | `pattern_id`, `slot_key` | `role`, `strategy`, `rec_min/max`, `tunable`, `priority`, `rationale` | `DesignPattern -[:HAS_FORM_PARAM]-> ParamSlot` |
| **ThermalPolicy.csv** | `pattern_id`, `slot_key` | 同上 | `DesignPattern -[:HAS_THERMAL_PARAM]-> ThermalParamSlot` |
| **ScenarioConstants.csv** | `constant_id`, `name` | `value`, `unit` | 与 Cypher `ScenarioConstant` 对齐 |
| **PatternCard.csv** | `id`, `pattern_id` | `content`（RAG 文本） | `PatternCard` + `HAS_PATTERN_CARD` |
| **ThermalCard.csv** | `id`, `pattern_id` | `content` | `ThermalCard` + `HAS_THERMAL_CARD` |
| **PlanOption.csv** | `id` | `scenario_id`, `climate_id`, `pattern_id` | `PlanOption` |
| **PlanOptionParam.csv** | `plan_id`, `parameter_key` | `value`, `unit`, `role`, `source` | 方案级情景默认值 |
| **Constraint.csv** | `id` | `parameter_key`, `comparison_op`, `limit_value`, `severity`, `source` | `Constraint` |
| **RegulationClause.csv** | `clause_id` | `title`, `authority`, `parameter_key`, `comparison_op`, `limit_value`, `raw_text` | 条款节点 |
| **Variable.csv** | `id`, `key` | `unit`, `role`, `variable_type`, `description` | `Variable`（含 deltaC, NPV…） |
| **MetricDefinition.csv** | `id`, `name` | `unit`, `category`, `description` | `MetricDefinition` |
| **Objective.csv** | `id`, `key` | `name`, `description` | `Objective` |
| **Model.csv** | `id`, `key` | `name`, `description` | `Model` |
| **Equation.csv** | `id` | `latex`, `signature`, `description` | `Equation` |
| **EquationVariable.csv** | — | 方程-变量绑定 | 关系表 |
| **ModelEquation.csv** | — | 模型-方程 | 关系表 |
| **ObjectiveModel.csv** | — | 目标-模型 | 关系表 |
| **PatternObjective.csv** | — | 模式-目标 | 关系表 |
| **ToolSpec.csv** | `id`, `stage` | `name`, `inputs`, `outputs`, `preconditions` | `Tool` + `WorkflowStage -[:USES_TOOL]->` |
| **IOContract.csv** | `tool_id` | `inputs`, `outputs` | 工具 IO 契约 |
| **Scenario.csv** | `id` | `name`, `description` | `Scenario` |
| **ClimateZone.csv** | `id` | `name`, `description` | `ClimateZone` |

另有 `GraphRAG_Embedding_PatternCard.json` / `ThermalCard.json`：向量检索用，非 Neo4j 节点表。

---

## 三、知识图谱 Schema（Neo4j）

### 3.1 精简库 Schema（Cypher 01~03，Agent 默认依赖）

#### 节点类型

| 节点 | 关键属性 | 说明 |
|------|----------|------|
| **IntentClass** | `id` (A/AB/ABC/ABCD), `name_zh`, `condition`, `keywords` | 意图深度 |
| **DesignPattern** | `id`, `pattern_id`, `name_zh`, `priority`, `keywords`, `mode_name`, `tags`, `form_params`, `thermal_params`, `core_params` | 设计模式 + **参数包字符串** |
| **Rule** | `id`, `rule_type`, `content`, `example` | 标注/边界规则 |
| **ScenarioSet** | `id` (default) | 情景集合 |
| **ScenarioConstant** | `name`, `value`, `unit` | 评估用常量 |

#### 关系类型

| 关系 | 起 → 止 |
|------|---------|
| `APPLIES_TO` | Rule → DesignPattern / IntentClass |
| `PRIORITY_OVER` | DesignPattern → DesignPattern（匹配优先级链） |
| `DEFAULT_SCENARIO` | DesignPattern → ScenarioSet |
| `HAS_CONSTANT` | ScenarioSet → ScenarioConstant |

#### Cypher 中的 DesignPattern（7+1 个）

`RENEWABLE_FIRST`, `ENERGY_FIRST`, `INDUSTRIAL_SYNERGY`, `LOW_CARBON_TRANSPORT`, `GREEN_BUILDING`, `CARBON_SINK`, `DEFAULT`（及 01 文件中其余条目）。

---

### 3.2 全量库 Schema（CSV 导入后扩展）

在精简库之上，`research/experiments/scripts/experiments/import_full_kg_from_csv.py` 增加：

**节点：** ParamSlot, ThermalParamSlot, PatternCard, ThermalCard, Variable, Model, Equation, Objective, MetricDefinition, Tool, WorkflowStage, Parameter, ParameterValue, PlanOption, Constraint, RegulationClause, SourceDocument 等。

**关系（节选）：**

| 关系 | 语义 |
|------|------|
| `HAS_FORM_PARAM` | DesignPattern → ParamSlot |
| `HAS_THERMAL_PARAM` | DesignPattern → ThermalParamSlot |
| `HAS_PATTERN_CARD` / `HAS_THERMAL_CARD` | DesignPattern → 卡片（RAG） |
| `HAS_PARAMETER_VALUE` | PlanOption → ParameterValue |
| `FOR_PARAMETER` | ParameterValue → Parameter |
| `USES_TOOL` | WorkflowStage → Tool |
| `HAS_SCENARIO` / `HAS_CLIMATE_ZONE` / `HAS_DESIGN_PATTERN` | 方案上下文 |

---

### 3.3 Schema 关系总图（逻辑）

```mermaid
erDiagram
    IntentClass ||--o{ Rule : APPLIES_TO
    DesignPattern ||--o{ Rule : APPLIES_TO
    DesignPattern ||--o{ DesignPattern : PRIORITY_OVER
    DesignPattern ||--|| ScenarioSet : DEFAULT_SCENARIO
    ScenarioSet ||--|{ ScenarioConstant : HAS_CONSTANT
    DesignPattern ||--o{ ParamSlot : HAS_FORM_PARAM
    DesignPattern ||--o{ ThermalParamSlot : HAS_THERMAL_PARAM
    DesignPattern ||--o{ PatternCard : HAS_PATTERN_CARD
    PlanOption ||--o{ ParameterValue : HAS_PARAMETER_VALUE
    ParameterValue }o--|| Parameter : FOR_PARAMETER
    PlanOption ||--o{ DesignPattern : HAS_DESIGN_PATTERN
    Constraint }o--|| Parameter : TARGETS_PARAMETER
```

---

## 四、参数字段体系（与 Agent 流水线对齐）

### 4.1 运行时检索输出（`state.retrieval`）

`backend/app/core/neo4j_policy.py` 中 `get_policy_by_pattern()` 将图谱转为：

| 块 | 字段 | 来源 |
|----|------|------|
| **form_policy** | `ranges`（10 维区间）, `core_params`, `tunable_params`, `seed_params` | DesignPattern.`form_params` 解析 |
| **thermal_policy** | `core_params`, `tunable_params` | DesignPattern.`thermal_params` |
| **scenario** | `EF_grid`, `EF_heat`, `G_annual`, `p_elec`, `p_carbon` | ScenarioSet → ScenarioConstant |

**参数字符串格式（全库统一）：**

```
key1:[lo,hi], key2:[lo,hi]
```

与 `GraphRAGAdapter._parse_ranges` / `neo4j_policy._parse_ranges` 兼容。

---

### 4.2 形体参数（10 维，NN 几何代理）

与 `ParamSlot.csv` / Cypher `form_params` / `geometry_proxy_nn.NN_INPUT_KEYS` 对齐：

| 参数 key | 典型范围 | 模块 |
|----------|----------|------|
| pattern_seed_road | [0, 10] | Road |
| road_step_length | [30, 100] m | Road |
| road_simplify | [10, 50] | Road |
| pattern_seed | [0, 10] | Layout |
| industry_far | [0.5, 1.5] | Industry |
| industry_road_count | [1, 6] | Industry |
| sequence_seed | [0, 100] | Layout |
| angle_seed | [0, 100] | Layout |
| concave_subdiv_seed | [0, 100] | Layout |
| support_building_seed | [0, 20] | Support |

**NN 输出 5 维（geometry_vars）：** `A_roof`, `A_facade_south`, `A_envelope`, `V_building`, `GFA`

> **注意：** `DesignPattern.csv` 中部分模式使用 `FAR`、`building_depth` 等**另一套形体键**，与 Cypher/NN 10 维**并存**；默认 Agent 路径以 Cypher + NN 10 维为准。

---

### 4.3 热工参数（评估 / 优化）

| 参数 key | Cypher 默认 | ThermalParamSlot 示例 |
|----------|-------------|------------------------|
| rho_pvt_roof | [0.4, 0.8] | — |
| pvt_efficiency | [0.15, 0.25] | PV/T_efficiency |
| COP_hp | [2.5, 4.0] | [2.5, 4.5] |
| U_wall | — | [0.2, 0.5] |
| U_roof | — | [0.2, 0.5] |

`eval.carbon_econ` 主路径使用：**rho_pvt_roof, pvt_efficiency, COP_hp**（与 01 cypher 一致）。

---

### 4.4 情景常量（Scenario）

| name | 默认值 | 单位 | 用途 |
|------|--------|------|------|
| EF_grid | 0.5 | kgCO2/kWh | 电网排放因子 |
| EF_heat | 0.3 | kgCO2/kWh | 供热排放因子 |
| G_annual | 1500 | kWh/m²·year | 年辐照 |
| p_elec | 0.8 | 元/kWh | 电价 |
| p_carbon | 50 | 元/tCO2 | 碳价 |

来源：`knowledge/schema/03_scenario_constants.cypher` 或 `ScenarioConstants.csv` / `PlanOptionParam.csv`。

---

### 4.5 三目标与约束

| 类型 | key | 来源 |
|------|-----|------|
| 目标 | `deltaC`（最小化）, `NPV`（最大化）, `land_eff`（最大化） | MetricDefinition / Variable |
| 硬约束 | `deltaC <= 0` | Constraint.csv、`intent_slots.hard_constraints` |
| 软约束 | `U_wall <= 0.5`, `COP_hp >= 2.8` | Constraint.csv / RegulationClause |

---

### 4.6 经济输入参数（csv_sources 专有条目）

面向奈曼/通辽等区域化核算，挂在 `PlanOption` 下，例如：

- 电价：`electricityPrice_procurement`, `electricityPrice_flat`, 分时系数
- 热价、气价、碳价、贴现率、设备寿命等

由 `nodes.csv` + `relationships.csv` 定义，**persist 节点**通过 `KGWriter` 写回（仅写入已在图谱中注册的 `Parameter.parameterKey`）。

---

## 五、数据治理

### 5.1 建库顺序与职责分离

| 步骤 | 脚本 | 内容 | 是否默认必需 |
|------|------|------|----------------|
| 1 | `knowledge/scripts/build_kb.py` | 01→02→03 Cypher | **是**（日常运行） |
| 2 | `research/experiments/scripts/experiments/import_full_kg_from_csv.py` | csv_sources + datasets 全量 | 否（论文/全图谱） |
| 3 | `research/.../ensure_neo4j_kg_for_experiments.py` 等 | 实验就绪补全 | 否 |

**治理原则：** 生产/演示环境至少完成步骤 1；步骤 2 会与步骤 1 在 `DesignPattern` 上 **MERGE**，需统一 `pattern_id` 命名。

---

### 5.2 命名空间与一致性问题（重要）

| 维度 | Cypher 01 | DesignPattern.csv | csv_sources |
|------|-----------|-------------------|-------------|
| 模式 ID | `RENEWABLE_FIRST`, `INDUSTRIAL_SYNERGY`… | `ENERGY_FIRST`, `BALANCED_DEFAULT`, `ECO_FIRST`… | `DP_IndustrialSynergy`（另一套 id） |
| 形体参数键 | NN 10 维 | FAR, building_depth 等 | 以 Parameter 经济键为主 |

**治理建议：**

1. 以 **Cypher `DesignPattern.id`** 作为 Agent `intent_slots.design_pattern` 的权威枚举。
2. CSV 扩展库导入前做 **id 映射表**（如 `DP_IndustrialSynergy` → `INDUSTRIAL_SYNERGY`）。
3. `DesignPattern.csv` 的 `form_params` 若与 NN 不一致，仅用于 GraphRAG，不覆盖 `neo4j_policy` 已解析的 10 维包。

---

### 5.3 运行时数据流与回退

| 条件 | 知识来源 | 状态码（`/status`） |
|------|----------|---------------------|
| Neo4j 可达 + `USE_NEO4J_POLICY=1` | `get_policy_by_pattern` | `neo4j` |
| Neo4j 不可达 + CSV 存在 | GraphRAGAdapter 读 datasets | `neo4j_unreachable_using_csv` |
| 均无 | `_empty_retrieval` + NN 默认范围 | `csv_missing` / `unavailable` |

环境变量：

- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
- `GRAPHRAG_USE_NEO4J`, `USE_NEO4J_POLICY`（ablation）
- `CSV_BASE_DIR`, `CURBAN_DATASET_DIR`
- `PLAN_OPTION_ID`（persist 方案 id，默认 `PO_Naiman_RealSite_A`）

---

### 5.4 写入治理（persist）

`backend/app/core/kg_writer.py` 中 `KGWriter.upsert_parameter_values()`：

- 仅当 `parameterKey` 已存在于 Neo4j `Parameter` 节点时才写入
- 写入结构：`PlanOption -[:HAS_PARAMETER_VALUE]-> ParameterValue -[:FOR_PARAMETER]-> Parameter`
- 字段：`value`, `unit`, `role`, `source`, `created_at`, `updated_at`
- Neo4j 未配置时跳过并返回 `neo4j_not_configured`

**治理含义：** Agent 运行产生的指标/参数不会随意造新 Parameter 键，必须与图谱预注册键一致。

---

### 5.5 槽位与策略治理（ParamSlot / Policy）

`ParamSlot.csv` / `ThermalParamSlot.csv` 定义**参数元数据治理字段**：

| 字段 | 治理用途 |
|------|----------|
| `min_value` / `max_value` | 硬边界 |
| `rec_min` / `rec_max` | 推荐区间（策略默认取中点） |
| `tunable` | 是否参与优化搜索 |
| `priority` | low / medium / high |
| `strategy` | free / range / core / thermal_core |
| `role` | seed_free / core / micro / thermal_core |

`ParamPolicy.csv` / `ThermalPolicy.csv` 将策略挂到 `pattern_id + slot_key`，实现**按设计模式差异化参数治理**。

---

### 5.6 约束与合规治理

三层约束来源：

1. **图谱 Constraint 节点**（csv_sources / Constraint.csv）：`parameter_key` + `comparison_op` + `limit_value` + `severity`
2. **RegulationClause**：带 `authority`, `effective_date`, `jurisdiction`, `raw_text` 溯源
3. **用户意图**（intent）：`hard_constraints: ["deltaC<=0"]`

`check_constraints` 节点汇总 `artifacts.metrics` 与上述规则，决定 `constraints_ok` 及是否进入 `optimize`。

---

### 5.7 版本与溯源

| 数据 | 建议溯源字段 |
|------|----------------|
| ParameterValue | `source`（政策 PDF、seed、agent） |
| RegulationClause | `authority`, `effective_date`, `jurisdiction`, `raw_text` |
| SourceDocument | `docTitle`, `authorityLevel`, `effectiveDate` |
| PlanOption | `name`, 关联 scenario/climate/pattern |

CSV 中大量标注为 `seed`、`研究框架示例`、`默认校核规则（可替换为条款抽取）`——**生产环境应替换为正式数据源并记录版本号**。

---

## 六、快速对照：谁用哪份 CSV

| 能力 | 主要数据 |
|------|----------|
| 意图 → 设计模式 | Cypher IntentClass/Rule；intent 节点关键词 |
| 按模式取参（默认） | Cypher DesignPattern + ScenarioConstant |
| GraphRAG 问答 | PatternCard/ThermalCard + Embedding JSON |
| 参数槽位查询 | ParamSlot + ParamPolicy |
| 方案持久化 | csv_sources PlanOption + Parameter |
| 约束检查 | Constraint.csv + csv_sources Constraint |
| 工具链编排 | ToolSpec + IOContract |
| 方程/目标说明 | Equation, Model, Objective, Variable |

---

## 七、相关文档与脚本

| 路径 | 说明 |
|------|------|
| `knowledge/README.md` | Neo4j 建库简要说明 |
| `knowledge/scripts/build_kb.py` | 默认建库入口 |
| `scripts/build_kb.ps1` | Windows 建库脚本 |
| `backend/app/core/neo4j_policy.py` | 运行时策略检索 |
| `backend/app/core/kg_writer.py` | 方案持久化写入 |
| `research/experiments/scripts/experiments/import_full_kg_from_csv.py` | 全量 CSV 导入 Neo4j |
