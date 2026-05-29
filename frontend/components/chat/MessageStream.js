import React from 'react';
import { Bot, User } from 'lucide-react';
import GraphRAGCard from './GraphRAGCard';
import PlanCard from './PlanCard';
import MetricsCard from './MetricsCard';
import ConstraintCard from './ConstraintCard';
import ParetoChartCard from './ParetoChartCard';
import DecisionParamsCard from './DecisionParamsCard';
import StageProgressCard from './StageProgressCard';
import GeometryProxyCard from './GeometryProxyCard';

const MessageStream = ({ messages, chatEndRef, isProcessing }) => (
  <div className="flex-1 overflow-y-auto px-4 py-6 scroll-smooth">
    <div className="max-w-3xl mx-auto space-y-8">
      {messages.map((msg, i) => (
        <div key={i} className={`flex gap-4 fade-in-up ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
          {/* Avatar */}
          <div className={`
            w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-sm
            ${msg.role === 'user' 
              ? 'bg-[var(--color-primary)] text-white' 
              : 'bg-white border border-[var(--border-subtle)] text-[var(--color-primary)] shadow-sm'}
          `}>
            {msg.role === 'user' ? 'U' : <Bot size={18} />}
          </div>

          {/* Bubble */}
          <div className={`flex flex-col gap-2 max-w-[85%] ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
            {msg.content && (
              <div className={`
                px-5 py-3.5 rounded-2xl text-[15px] leading-relaxed shadow-sm whitespace-pre-line
                ${msg.role === 'user' 
                  ? 'bg-[var(--color-primary-bg)] text-[var(--text-main)] rounded-tr-sm' 
                  : 'bg-white border border-[var(--border-subtle)] text-[var(--text-main)] rounded-tl-sm'}
              `}>
                {msg.content}
              </div>
            )}

            {/* Cards */}
            {msg.type === 'rag' && <GraphRAGCard data={msg} />}
            {msg.type === 'plan' && <PlanCard plan={msg.plan} />}
            {msg.type === 'stage_progress' && <StageProgressCard stages={msg.stages} />}
            {msg.type === 'geometry_proxy' && <GeometryProxyCard nnInput={msg.nnInput} nnOutput={msg.nnOutput} />}
            {msg.type === 'decision_params' && <DecisionParamsCard bounds={msg.bounds} objectives={msg.objectives} />}
            {msg.type === 'metrics' && <MetricsCard values={msg.values} />}
            {msg.type === 'constraints' && <ConstraintCard result={msg.result} />}
            {msg.type === 'pareto' && <ParetoChartCard data={msg.data} />}
            
            <span className="text-[10px] text-[var(--text-muted)] px-1" suppressHydrationWarning>{msg.time}</span>
          </div>
        </div>
      ))}
      
      {isProcessing && (
        <div className="flex gap-4">
          <div className="w-8 h-8 rounded-full bg-white border border-[var(--border-subtle)] flex items-center justify-center animate-pulse">
            <Bot size={18} className="text-[var(--text-muted)]" />
          </div>
          <div className="flex items-center gap-1.5 h-8 px-4 bg-white rounded-full border border-[var(--border-subtle)] shadow-sm">
            <span className="w-1.5 h-1.5 bg-[var(--color-primary)] rounded-full animate-bounce" />
            <span className="w-1.5 h-1.5 bg-[var(--color-primary)] rounded-full animate-bounce delay-100" />
            <span className="w-1.5 h-1.5 bg-[var(--color-primary)] rounded-full animate-bounce delay-200" />
          </div>
        </div>
      )}
      <div ref={chatEndRef} />
    </div>
  </div>
);

export default MessageStream;
