import React from 'react';
import { Sliders } from 'lucide-react';

const VAR_LABELS = {
  pattern_seed_road: '道路种子',
  road_step_length: '道路步长',
  road_simplify: '道路简化',
  pattern_seed: '布局种子',
  industry_far: '容积率',
  industry_road_count: '道路数量',
  sequence_seed: '序列种子',
  angle_seed: '朝向种子',
  concave_subdiv_seed: '凹角细分',
  support_building_seed: '配套建筑种子',
};

const OBJECTIVE_LABELS = {
  min_deltaC: '运行碳排 ΔC（最小化）',
  max_NPV: '经济回报 NPV（最大化）',
  max_land_eff: '土地效率（最大化）',
};

const DecisionParamsCard = ({ bounds, objectives }) => {
  const entries = bounds && typeof bounds === 'object' ? Object.entries(bounds) : [];
  const objList = Array.isArray(objectives) ? objectives : [];

  if (entries.length === 0 && objList.length === 0) return null;

  return (
    <div className="mt-2 bg-white border border-[var(--border-subtle)] rounded-2xl p-4 shadow-sm">
      <div className="flex items-center gap-2 text-[var(--color-primary)] font-semibold text-sm mb-3">
        <Sliders size={16} />
        决策参数
      </div>
      {entries.length > 0 && (
        <div className="mb-3">
          <div className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wide mb-2">决策变量与搜索范围</div>
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-xs">
            {entries.map(([key, range]) => {
              const label = VAR_LABELS[key] || key;
              const [lo, hi] = Array.isArray(range) ? range : [range?.min ?? '-', range?.max ?? '-'];
              return (
                <div key={key} className="flex justify-between font-mono text-[var(--text-main)]">
                  <span className="text-[var(--text-secondary)] truncate">{label}</span>
                  <span className="text-[var(--color-primary)]">[{Number(lo).toFixed(2)}, {Number(hi).toFixed(2)}]</span>
                </div>
              );
            })}
          </div>
        </div>
      )}
      {objList.length > 0 && (
        <div>
          <div className="text-[10px] font-bold text-[var(--text-muted)] uppercase tracking-wide mb-2">目标函数</div>
          <ul className="text-xs text-[var(--text-main)] space-y-1">
            {objList.map((o, i) => (
              <li key={i}>{OBJECTIVE_LABELS[o] || o}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default DecisionParamsCard;
