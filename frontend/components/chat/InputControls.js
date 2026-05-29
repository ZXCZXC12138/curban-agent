import React from 'react';
import { Send, Sparkles } from 'lucide-react';

const InputControls = ({ inputValue, setInputValue, onSend, isProcessing }) => (
  <div className="p-6 pt-2 bg-white">
    <div className="max-w-3xl mx-auto relative">
      <div className={`
        flex items-center gap-2 p-2 rounded-full bg-[var(--bg-app)] border border-transparent
        focus-within:bg-white focus-within:border-[var(--border-subtle)] focus-within:shadow-md
        transition-all duration-300 ease-out
      `}>
        <div className="pl-4 text-[var(--color-primary)]">
          <Sparkles size={20} />
        </div>
        
        <input 
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && onSend(inputValue)}
          disabled={isProcessing}
          placeholder="Ask anything about ZeroCarbon planning..."
          className="flex-1 bg-transparent border-none outline-none text-[var(--text-main)] placeholder-[var(--text-muted)] h-12 text-[15px]"
        />

        <button 
          onClick={() => onSend(inputValue)}
          disabled={!inputValue.trim() || isProcessing}
          className={`
            w-10 h-10 rounded-full flex items-center justify-center transition-all
            ${inputValue.trim() 
              ? 'bg-[var(--color-primary)] text-white hover:shadow-lg' 
              : 'bg-transparent text-[var(--text-muted)]'}
          `}
        >
          <Send size={18} />
        </button>
      </div>
      
      <div className="text-center mt-3 text-[11px] text-[var(--text-muted)]">
        ZeroCarbon Agent can make mistakes. Consider checking important information.
      </div>
    </div>
  </div>
);

export default InputControls;
