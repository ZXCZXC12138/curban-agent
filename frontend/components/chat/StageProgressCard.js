import React from 'react';
import { CheckCircle2 } from 'lucide-react';

const StageProgressCard = ({ stages }) => {
  if (!stages?.length) return null;
  return (
    <div className="mt-2 p-4 bg-[var(--bg-container)] rounded-2xl border border-[var(--border-subtle)]">
      <div className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wide mb-3">阶段进度</div>
      <div className="space-y-2">
        {stages.map((s, i) => (
          <div key={i} className="flex items-center gap-2">
            <CheckCircle2 size={14} className="text-[var(--color-primary)] flex-shrink-0" />
            <span className="text-sm text-[var(--text-main)]">
              <span className="font-medium text-[var(--color-primary)]">{s.stageLabel}</span>
              {s.description && <span className="text-[var(--text-secondary)] ml-1">— {s.description}</span>}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default StageProgressCard;
