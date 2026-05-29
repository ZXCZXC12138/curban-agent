import React from 'react';
import { Database, Search, Link2 } from 'lucide-react';

const GraphRAGCard = ({ data }) => {
  const { mode, confidence, tags, evidence } = data;
  return (
    <div className="mt-2 bg-white border border-[var(--border-subtle)] rounded-2xl shadow-sm p-4 hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start mb-3">
        <div className="flex items-center gap-2 text-[var(--color-primary)] font-semibold text-sm">
          <Database size={16} /> Knowledge Match
        </div>
        <span className="text-[10px] font-bold bg-green-50 text-green-700 px-2 py-1 rounded-full border border-green-100">
          {confidence}% Confidence
        </span>
      </div>
      
      <div className="text-[15px] font-medium text-[var(--text-main)] mb-2">
        Identified Mode: <span className="text-[var(--color-primary)]">{mode}</span>
      </div>

      <div className="flex flex-wrap gap-2 mb-4">
        {tags?.map((t, i) => (
          <span key={i} className="text-[11px] px-2.5 py-1 rounded-full bg-[var(--bg-app)] text-[var(--text-secondary)] font-medium">
            #{t}
          </span>
        ))}
      </div>

      {evidence?.topk && (
        <div className="bg-[var(--bg-app)] rounded-xl p-3 text-xs text-[var(--text-secondary)]">
          <div className="font-semibold mb-1 flex items-center gap-1.5">
            <Search size={12} /> Evidence Chain
          </div>
          {evidence.topk.slice(0, 2).map((item, i) => (
            <div key={i} className="truncate opacity-80 pl-4 border-l-2 border-[var(--border-subtle)] mt-1">
              {item}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default GraphRAGCard;
