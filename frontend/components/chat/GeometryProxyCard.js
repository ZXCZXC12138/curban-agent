import React from 'react';
import { CheckCircle2, ArrowDown, Layout } from 'lucide-react';

// 几何代理输入参数的中文标签（与 backend geometry_proxy_nn NN_INPUT_KEYS 对应）
const NN_INPUT_LABELS = {
  pattern_seed_road: '道路形态种子',
  road_step_length: '道路步长 (m)',
  road_simplify: '道路简化',
  pattern_seed: '形态种子',
  industry_far: '产业容积率',
  industry_road_count: '产业道路数',
  sequence_seed: '序列种子',
  angle_seed: '角度种子',
  concave_subdiv_seed: '凹形细分种子',
  support_building_seed: '配套建筑种子',
};

// 几何代理输出的中文标签（与 backend NN_OUTPUT_KEYS 对应）
const NN_OUTPUT_LABELS = {
  A_roof: '屋面面积 (m²)',
  A_facade_south: '南立面面积 (m²)',
  A_envelope: '围护面积 (m²)',
  V_building: '建筑体积 (m³)',
  GFA: '建筑面积 (m²)',
};

const formatValue = (v) => {
  if (v == null) return '—';
  const n = Number(v);
  return Number.isFinite(n) ? (n % 1 === 0 ? n : n.toFixed(2)) : String(v);
};

const KeyValueGrid = ({ data, labels }) => (
  <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1.5 text-sm">
    {Object.entries(data || {}).map(([key, val]) => (
      <div key={key} className="flex justify-between gap-2 py-0.5 border-b border-[var(--border-subtle)] last:border-0">
        <span className="text-[var(--text-muted)] truncate">{labels[key] || key}</span>
        <span className="font-mono font-medium text-[var(--text-main)] tabular-nums">{formatValue(val)}</span>
      </div>
    ))}
  </div>
);

const GeometryProxyCard = ({ nnInput, nnOutput }) => {
  const hasInput = nnInput && typeof nnInput === 'object' && Object.keys(nnInput).length > 0;
  const hasOutput = nnOutput && typeof nnOutput === 'object' && Object.keys(nnOutput).length > 0;
  const geometryVars = nnOutput; // nn_output 即 geometry_vars

  if (!hasInput && !hasOutput) return null;

  return (
    <div className="mt-2 p-4 bg-[var(--bg-container)] rounded-2xl border border-[var(--border-subtle)] shadow-sm">
      <div className="flex items-center gap-2 mb-4">
        <CheckCircle2 size={18} className="text-[var(--color-primary)] flex-shrink-0" />
        <div>
          <div className="text-sm font-semibold text-[var(--color-primary)] uppercase tracking-wide">形体映射 · 设计决策</div>
          <div className="text-xs text-[var(--text-muted)] mt-0.5">几何代理模型输入与输出</div>
        </div>
      </div>

      {hasInput && (
        <div className="mb-4">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider mb-2">
            <Layout size={12} /> 输入 · 形态参数
          </div>
          <div className="bg-white/60 rounded-xl p-3 border border-[var(--border-subtle)]">
            <KeyValueGrid data={nnInput} labels={NN_INPUT_LABELS} />
          </div>
        </div>
      )}

      {hasInput && hasOutput && (
        <div className="flex justify-center py-1">
          <ArrowDown size={14} className="text-[var(--color-primary)] opacity-60" />
        </div>
      )}

      {hasOutput && (
        <div>
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider mb-2">
            <Layout size={12} /> 输出 · 几何量
          </div>
          <div className="bg-white/60 rounded-xl p-3 border border-[var(--border-subtle)]">
            <KeyValueGrid data={geometryVars} labels={NN_OUTPUT_LABELS} />
          </div>
        </div>
      )}
    </div>
  );
};

export default GeometryProxyCard;
