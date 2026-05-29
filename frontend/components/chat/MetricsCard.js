import React from 'react';
import { Leaf, DollarSign, Layout } from 'lucide-react';

const MetricsCard = ({ values }) => (
  <div className="mt-2 bg-white border border-[var(--border-subtle)] rounded-2xl p-4 shadow-sm">
    <div className="text-xs font-bold text-[var(--text-muted)] uppercase tracking-wider mb-3">目标函数数值</div>
    <div className="grid grid-cols-3 gap-3">
      <MetricItem label="运行碳排 ΔC" value={values?.deltaC} unit="kg" icon={Leaf} color="text-green-600" bg="bg-green-50" />
      <MetricItem label="经济回报 NPV" value={values?.NPV} unit="¥" icon={DollarSign} color="text-blue-600" bg="bg-blue-50" />
      <MetricItem label="土地效率" value={values?.land_eff} unit="" icon={Layout} color="text-orange-600" bg="bg-orange-50" />
    </div>
  </div>
);

const MetricItem = ({ label, value, unit, icon: Icon, color, bg }) => (
  <div className="bg-white border border-[var(--border-subtle)] p-3 rounded-2xl flex flex-col items-center justify-center text-center shadow-sm">
    <div className={`p-2 rounded-full mb-2 ${bg} ${color}`}>
      <Icon size={16} />
    </div>
    <div className="text-lg font-bold text-[var(--text-main)] font-mono leading-none">
      {value ?? '-'}
    </div>
    <div className="text-[10px] text-[var(--text-muted)] font-medium uppercase tracking-wide mt-1">
      {label}
    </div>
  </div>
);

export default MetricsCard;
