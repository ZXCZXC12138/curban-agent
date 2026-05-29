// =============================================================================
// Curban Agent 知识库（一）：意图/设计模式 + 参数包
// 以意图/模式判断为基础，在同一 DesignPattern 上扩展 form_params, thermal_params, scenario
// 格式与 _parse_ranges 兼容：key:[lo,hi], key2:[lo,hi]
// =============================================================================

// ----- 1. IntentClass（意图类别 A/AB/ABC/ABCD） -----
MERGE (a:IntentClass {id: 'A'})
SET a.name_zh = '参数查询',
    a.condition = '仅需参数/规范/数值，不需要工具链生成或优化',
    a.keywords = ['参数', '规范', '取值范围', '单位', '推荐值', '哪里查'];
MERGE (ab:IntentClass {id: 'AB'})
SET ab.name_zh = '生成方案',
    ab.condition = '需要生成方案/形体，不需要评估或优化',
    ab.keywords = ['生成', '方案', '形体', 'massing'];
MERGE (abc:IntentClass {id: 'ABC'})
SET abc.name_zh = '性能计算',
    abc.condition = '生成方案并评估/核算性能指标',
    abc.keywords = ['评估', '核算', '性能', 'evaluate'];
MERGE (abcd:IntentClass {id: 'ABCD'})
SET abcd.name_zh = '方案优化',
    abcd.condition = '生成、评估并做帕累托/多目标优化',
    abcd.keywords = ['帕累托', '优化', 'pareto'];

// ----- 2. DesignPattern -----（设计模式：id/keywords/priority + 参数包） -----
// 形体参数 10 维与 geometry_proxy_nn.NN_INPUT_RANGES 一致
// 热工参数与 eval.carbon_econ 一致：rho_pvt_roof, pvt_efficiency, COP_hp
// pattern_id 与 id 同值，兼容现有 adapter 查询

MERGE (p1:DesignPattern {id: 'RENEWABLE_FIRST'})
SET p1.name_zh = '可再生能源优先',
    p1.priority = 1,
    p1.keywords = ['可再生能源', '风光', '储能', '绿电', '光伏', '风电', '并网', '自发自用', '风光储'],
    p1.pattern_id = 'RENEWABLE_FIRST',
    p1.mode_name = 'RENEWABLE_FIRST',
    p1.tags = ['pvt', 'net_zero'],
    p1.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p1.thermal_params = 'rho_pvt_roof:[0.5,0.8], pvt_efficiency:[0.18,0.25], COP_hp:[3.0,4.0]',
    p1.core_params = '';
MERGE (p2:DesignPattern {id: 'ENERGY_FIRST'})
SET p2.name_zh = '能源优先',
    p2.priority = 2,
    p2.keywords = ['能源优先', '建筑能源', '能效', 'pvt', '热泵', 'bipv', '供暖供冷', '建筑用能', '能源系统'],
    p2.pattern_id = 'ENERGY_FIRST',
    p2.mode_name = 'ENERGY_FIRST',
    p2.tags = ['pvt', 'energy_saving'],
    p2.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p2.thermal_params = 'rho_pvt_roof:[0.4,0.7], pvt_efficiency:[0.15,0.22], COP_hp:[2.8,3.8]',
    p2.core_params = '';
MERGE (p3:DesignPattern {id: 'INDUSTRIAL_SYNERGY'})
SET p3.name_zh = '产业协同',
    p3.priority = 3,
    p3.keywords = ['产业协同', '产业共生', '余热利用', '循环经济', '工业园', '蒸汽', '热网', '副产品', '余热回收', '厂房', '产业园'],
    p3.pattern_id = 'INDUSTRIAL_SYNERGY',
    p3.mode_name = 'INDUSTRIAL_SYNERGY',
    p3.tags = ['industry'],
    p3.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p3.thermal_params = 'rho_pvt_roof:[0.4,0.8], pvt_efficiency:[0.15,0.25], COP_hp:[2.5,4.0]',
    p3.core_params = '';
MERGE (p4:DesignPattern {id: 'LOW_CARBON_TRANSPORT'})
SET p4.name_zh = '低碳交通',
    p4.priority = 4,
    p4.keywords = ['低碳交通', '电动化', '充电桩', '物流', '交通能耗', '电车', '货运', '充电设施', '交通碳减排'],
    p4.pattern_id = 'LOW_CARBON_TRANSPORT',
    p4.mode_name = 'LOW_CARBON_TRANSPORT',
    p4.tags = ['balanced'],
    p4.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p4.thermal_params = 'rho_pvt_roof:[0.4,0.8], pvt_efficiency:[0.15,0.25], COP_hp:[2.5,4.0]',
    p4.core_params = '';
MERGE (p5:DesignPattern {id: 'GREEN_BUILDING'})
SET p5.name_zh = '绿色建筑',
    p5.priority = 5,
    p5.keywords = ['绿色建筑', '围护结构', '被动式', '绿建标准', '节能设计', '绿建', '被动式建筑'],
    p5.pattern_id = 'GREEN_BUILDING',
    p5.mode_name = 'GREEN_BUILDING',
    p5.tags = ['energy_saving'],
    p5.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p5.thermal_params = 'rho_pvt_roof:[0.4,0.8], pvt_efficiency:[0.15,0.25], COP_hp:[2.5,4.0]',
    p5.core_params = '';
MERGE (p6:DesignPattern {id: 'CARBON_SINK'})
SET p6.name_zh = '碳汇与补偿',
    p6.priority = 6,
    p6.keywords = ['碳汇', '林地', '农业碳汇', '碳交易', 'ccer', '抵消', '固碳', '碳汇林', '碳汇补偿'],
    p6.pattern_id = 'CARBON_SINK',
    p6.mode_name = 'CARBON_SINK',
    p6.tags = ['balanced'],
    p6.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p6.thermal_params = 'rho_pvt_roof:[0.4,0.8], pvt_efficiency:[0.15,0.25], COP_hp:[2.5,4.0]',
    p6.core_params = '';
MERGE (p0:DesignPattern {id: 'DEFAULT'})
SET p0.name_zh = '未识别/默认',
    p0.priority = 99,
    p0.keywords = [],
    p0.pattern_id = 'DEFAULT',
    p0.mode_name = 'DEFAULT',
    p0.tags = ['balanced'],
    p0.form_params = 'pattern_seed_road:[0,10], road_step_length:[30,100], road_simplify:[10,50], pattern_seed:[0,10], industry_far:[0.5,1.5], industry_road_count:[1,6], sequence_seed:[0,100], angle_seed:[0,100], concave_subdiv_seed:[0,100], support_building_seed:[0,20]',
    p0.thermal_params = 'rho_pvt_roof:[0.4,0.8], pvt_efficiency:[0.15,0.25], COP_hp:[2.5,4.0]',
    p0.core_params = '';
