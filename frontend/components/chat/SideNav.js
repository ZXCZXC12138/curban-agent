import React from 'react';
import { MessageSquare, Layers, History, Settings, Menu } from 'lucide-react';

const SideNav = ({ connectionState }) => {
  return (
    <nav className="w-20 py-6 flex flex-col items-center gap-6 flex-shrink-0">
      <div className="p-3 rounded-full hover:bg-[var(--bg-container)] transition-colors cursor-pointer text-[var(--text-secondary)]">
        <Menu size={24} />
      </div>

      <div className="flex-1 flex flex-col gap-4 w-full px-3">
        <NavBtn icon={MessageSquare} label="Chat" active />
        <NavBtn icon={Layers} label="Layers" />
        <NavBtn icon={History} label="History" />
      </div>

      <div className="flex flex-col gap-4 items-center mb-2">
        <NavBtn icon={Settings} label="Settings" />
        <div 
          className={`w-3 h-3 rounded-full border-2 border-white shadow-sm ${
            connectionState === 'connected' ? 'bg-green-500' : 'bg-red-500'
          }`}
          title={connectionState}
        />
      </div>
    </nav>
  );
};

const NavBtn = ({ icon: Icon, active }) => (
  <button className={`
    w-12 h-12 flex items-center justify-center rounded-full transition-all duration-300
    ${active 
      ? 'bg-[var(--color-primary-bg)] text-[var(--color-primary)]' 
      : 'text-[var(--text-secondary)] hover:bg-[var(--bg-app)]'}
  `}>
    <Icon size={22} strokeWidth={active ? 2.5 : 2} fill={active ? "currentColor" : "none"} />
  </button>
);

export default SideNav;
