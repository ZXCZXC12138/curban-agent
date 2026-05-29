import React from 'react';
import { ArrowRight } from 'lucide-react';

const PlanCard = ({ plan }) => (
  <div className="mt-2 p-4 bg-[var(--bg-container)] rounded-2xl border border-blue-100">
    <div className="flex flex-wrap gap-2 items-center">
      {(plan?.stages || []).map((stage, i) => (
        <React.Fragment key={i}>
          <span className="px-3 py-1.5 bg-white rounded-lg text-xs font-semibold text-[var(--color-primary)] shadow-sm">
            {stage}
          </span>
          {i < plan.stages.length - 1 && <ArrowRight size={14} className="text-blue-300" />}
        </React.Fragment>
      ))}
    </div>
  </div>
);

export default PlanCard;
