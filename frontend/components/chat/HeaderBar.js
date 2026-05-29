import React from 'react';
import { Sparkles, Check, Database, Play, Activity, Zap } from 'lucide-react';
import { WORKFLOW_STEPS } from './constants';

const HeaderBar = ({ currentStage }) => (
  <header className="h-16 px-6 flex items-center justify-between border-b border-[var(--border-subtle)] bg-white/80 backdrop-blur z-10">
    <div className="flex items-center gap-3">
      <span className="text-xl font-medium tracking-tight text-[var(--text-main)]">ZeroCarbon Planner</span>
      <span className="px-2 py-0.5 rounded-full bg-[var(--bg-container)] text-[var(--color-primary)] text-[11px] font-bold tracking-wide">BETA</span>
    </div>

    {/* Workflow Pills */}
    <div className="flex items-center gap-2">
      {WORKFLOW_STEPS.map((step, idx) => {
        const isCurrent = currentStage === step.id;
        const isPast = currentStage && WORKFLOW_STEPS.findIndex(s => s.id === currentStage) > idx;
        
        return (
          <div key={step.id} className="flex items-center">
            <div className={`
              flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[11px] font-medium transition-all
              ${isCurrent 
                ? 'bg-[var(--color-primary)] text-white shadow-md shadow-blue-200' 
                : isPast 
                  ? 'bg-[var(--color-primary-bg)] text-[var(--color-primary)]' 
                  : 'text-[var(--text-muted)]'}
            `}>
              {isPast ? <Check size={12} strokeWidth={3} /> : <step.icon size={12} />}
              <span>{step.label}</span>
            </div>
            {idx < WORKFLOW_STEPS.length - 1 && (
              <div className={`w-3 h-[1px] mx-1 ${isPast ? 'bg-blue-200' : 'bg-gray-200'}`} />
            )}
          </div>
        );
      })}
    </div>
  </header>
);

export default HeaderBar;
