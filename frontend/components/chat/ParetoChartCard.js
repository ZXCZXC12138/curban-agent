import React from 'react';
import { ScatterChart, Scatter, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

const formatVars = (vars) => {
  if (!vars || typeof vars !== 'object') return '—';
  const keys = Object.keys(vars).slice(0, 4);
  const preview = keys.map((k) => `${k}=${Number(vars[k]).toFixed(2)}`).join(', ');
  const more = Object.keys(vars).length > 4 ? ' …' : '';
  return preview + more;
};

const ParetoChartCard = ({ data }) => {
  const solutions = Array.isArray(data) ? data : [];
  const chartData = solutions.map((s) => {
    const m = s && s.metrics ? s.metrics : s;
    return {
      deltaC: m.deltaC,
      NPV: m.NPV,
      land_eff: m.land_eff,
      name: `ΔC=${m.deltaC != null ? Number(m.deltaC).toFixed(0) : '-'} NPV=${m.NPV != null ? Number(m.NPV).toFixed(0) : '-'}`,
    };
  });

  return (
    <div className="mt-2 bg-white border border-[var(--border-subtle)] rounded-2xl p-4 shadow-sm">
      <div className="text-xs font-bold text-[var(--text-muted)] uppercase mb-4 tracking-wider">
        优化后的帕累托前沿解
      </div>
      {chartData.length > 0 && (
        <>
          <div className="h-48 mb-4">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 10, bottom: 10, left: -20 }}>
                <XAxis type="number" dataKey="deltaC" name="运行碳排" hide />
                <YAxis type="number" dataKey="NPV" name="NPV" hide />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}
                  formatter={(val, name) => [name === 'deltaC' ? `ΔC ${val}` : name === 'NPV' ? `NPV ${val}` : val, name]}
                />
                <Scatter name="解" data={chartData} fill="var(--color-primary)" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)] font-semibold">
                  <th className="text-left py-1.5 pr-2">#</th>
                  <th className="text-right py-1.5 px-2">运行碳排 ΔC</th>
                  <th className="text-right py-1.5 px-2">NPV</th>
                  <th className="text-right py-1.5 px-2">土地效率</th>
                  <th className="text-left py-1.5 pl-2">形态参数（节选）</th>
                </tr>
              </thead>
              <tbody>
                {solutions.slice(0, 15).map((s, i) => {
                  const row = chartData[i] || {};
                  return (
                  <tr key={i} className="border-b border-[var(--border-subtle)]/50 text-[var(--text-main)]">
                    <td className="py-1.5 pr-2 font-medium">{i + 1}</td>
                    <td className="text-right font-mono px-2">{row.deltaC != null ? Number(row.deltaC).toFixed(2) : '-'}</td>
                    <td className="text-right font-mono px-2">{row.NPV != null ? Number(row.NPV).toFixed(0) : '-'}</td>
                    <td className="text-right font-mono px-2">{row.land_eff != null ? Number(row.land_eff).toFixed(4) : '-'}</td>
                    <td className="text-left font-mono text-[10px] pl-2 text-[var(--text-muted)] max-w-[200px] truncate" title={JSON.stringify(s.vars || {})}>
                      {formatVars(s.vars)}
                    </td>
                  </tr>
                );})}
              </tbody>
            </table>
            {chartData.length > 15 && (
              <div className="text-[10px] text-[var(--text-muted)] mt-1">仅展示前 15 条，共 {chartData.length} 条帕累托解</div>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export default ParetoChartCard;
