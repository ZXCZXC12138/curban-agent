import React, { useState, useEffect } from 'react';
import { Sliders, Save, Server } from 'lucide-react';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8000";
const STORAGE_KEY = "GRAPHRAG_LLM_API_KEY";

const ControlSidebar = () => {
  const [apiKey, setApiKey] = useState("");
  const [weights, setWeights] = useState({
    semantic_weight: 0.7,
    hop_weight: 0.3,
    constraint_weight: 1.2
  });
  const [saved, setSaved] = useState(false);

  // 初始化加载
  useEffect(() => {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) setApiKey(stored);

    fetch(`${API_BASE}/config/graphrag/weights`)
      .then(res => res.ok ? res.json() : null)
      .then(data => {
        if(data?.config) setWeights(prev => ({...prev, ...data.config}));
      })
      .catch(() => {});
  }, []);

  const handleSave = () => {
    localStorage.setItem(STORAGE_KEY, apiKey);
    fetch(`${API_BASE}/config/graphrag/weights`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ config: weights })
    }).then(() => {
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    });
  };

  return (
    <aside className="w-80 m-4 ml-0 rounded-[24px] bg-white border border-[var(--border-subtle)] shadow-sm p-6 flex flex-col gap-6 overflow-y-auto">
      <div className="flex items-center gap-2 text-sm font-bold text-[var(--text-secondary)] uppercase tracking-wider">
        <Sliders size={16} /> Configuration
      </div>

      {/* System Status */}
      <div className="space-y-4">
        <div className="p-4 rounded-2xl bg-[var(--bg-app)] border border-[var(--border-subtle)]">
          <div className="text-xs font-semibold text-[var(--text-secondary)] mb-3 flex items-center gap-2">
            <Server size={14} /> SYSTEM STATUS
          </div>
          <div className="space-y-2">
            <StatusRow label="GraphRAG" status="active" />
            <StatusRow label="Rhino.Compute" status="active" />
            <StatusRow label="Neo4j DB" status="active" />
          </div>
        </div>

        {/* API Key */}
        <div className="p-4 rounded-2xl bg-[var(--bg-app)] border border-[var(--border-subtle)]">
          <div className="text-xs font-semibold text-[var(--text-secondary)] mb-3">LLM SETTINGS</div>
          <input 
            type="password" 
            placeholder="API Key"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            className="w-full bg-white border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-xs outline-none focus:border-[var(--color-primary)] transition-colors"
          />
        </div>

        {/* Weights */}
        <div className="p-4 rounded-2xl bg-[var(--bg-app)] border border-[var(--border-subtle)]">
          <div className="text-xs font-semibold text-[var(--text-secondary)] mb-3">RETRIEVAL WEIGHTS</div>
          <div className="space-y-4">
            <Slider 
              label="Semantic" 
              value={weights.semantic_weight} 
              onChange={(v) => setWeights(p => ({...p, semantic_weight: v}))}
            />
            <Slider 
              label="Topology" 
              value={weights.hop_weight} 
              onChange={(v) => setWeights(p => ({...p, hop_weight: v}))}
            />
            <Slider 
              label="Constraints" 
              value={weights.constraint_weight} 
              max={2.0}
              onChange={(v) => setWeights(p => ({...p, constraint_weight: v}))}
            />
          </div>
        </div>
      </div>

      <button 
        onClick={handleSave}
        className="mt-auto w-full py-3 rounded-full bg-[var(--color-primary)] text-white font-medium hover:shadow-lg hover:bg-blue-700 transition-all flex items-center justify-center gap-2"
      >
        <Save size={16} /> 
        {saved ? "Saved!" : "Save Changes"}
      </button>
    </aside>
  );
};

const StatusRow = ({ label, status }) => (
  <div className="flex justify-between items-center text-xs">
    <span className="text-[var(--text-secondary)]">{label}</span>
    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${status === 'active' ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-500'}`}>
      {status.toUpperCase()}
    </span>
  </div>
);

const Slider = ({ label, value, max = 1.0, onChange }) => (
  <div>
    <div className="flex justify-between text-xs mb-1.5">
      <span className="text-[var(--text-secondary)]">{label}</span>
      <span className="font-mono text-[var(--color-primary)]">{value?.toFixed(1)}</span>
    </div>
    <input 
      type="range" min="0" max={max} step="0.1"
      value={value || 0}
      onChange={(e) => onChange(parseFloat(e.target.value))}
      className="w-full h-1 bg-gray-200 rounded-lg appearance-none cursor-pointer [&::-webkit-slider-thumb]:appearance-none [&::-webkit-slider-thumb]:w-3 [&::-webkit-slider-thumb]:h-3 [&::-webkit-slider-thumb]:rounded-full [&::-webkit-slider-thumb]:bg-[var(--color-primary)]"
    />
  </div>
);

export default ControlSidebar;
