
import React from 'react';
import { NAVIGATION_ITEMS } from '../constants';
import { PageType } from '../types';
import { Settings, Bell, Search, User, ArrowLeft } from 'lucide-react';
import { cn } from '../lib/utils';

interface LayoutProps {
  children: React.ReactNode;
  currentPage: PageType;
  onPageChange: (page: PageType) => void;
  onLogoClick: () => void;
}

const Layout: React.FC<LayoutProps> = ({ children, currentPage, onPageChange, onLogoClick }) => {
  return (
    <div className="flex h-screen bg-[#000000] text-gray-200 animate-in fade-in duration-700">
      {/* Sidebar */}
      <aside className="w-64 bg-[#0a0a0b] border-r border-zinc-800 flex flex-col flex-shrink-0">
        <div className="p-6">
          <div 
            className="flex items-center gap-3 mb-8 cursor-pointer group"
            onClick={onLogoClick}
          >
            <div className="w-8 h-8 relative">
              <img 
                src="https://api.a0.dev/assets/image?text=minimalist%20grayscale%20swirl%20geometric%20leaf%20logo%20modern%20clean&aspect=1:1" 
                alt="VEDAQ Logo"
                className="w-full h-full object-contain filter grayscale group-hover:grayscale-0 transition-all duration-300 brightness-150"
              />
            </div>
            <h1 className="text-xl font-black tracking-tight bg-gradient-to-r from-white to-zinc-500 bg-clip-text text-transparent group-hover:from-white transition-all">
              VEDAQ
            </h1>
          </div>

          <button
            onClick={onLogoClick}
            className="flex items-center gap-2 text-zinc-500 hover:text-white mb-6 text-[10px] font-bold uppercase tracking-[0.2em] transition-colors group px-1"
          >
            <ArrowLeft className="w-3.5 h-3.5 group-hover:-translate-x-1 transition-transform text-orange-500" />
            Terminal Exit
          </button>

          <nav className="space-y-1">
            {NAVIGATION_ITEMS.map((item) => (
              <button
                key={item.id}
                onClick={() => onPageChange(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  currentPage === item.id
                    ? 'bg-orange-600/10 text-orange-500 border border-orange-500/20 shadow-inner'
                    : 'text-zinc-400 hover:text-white hover:bg-zinc-800'
                }`}
              >
                {React.cloneElement(item.icon as React.ReactElement<any>, { className: cn("w-5 h-5", currentPage === item.id ? "text-orange-500" : "text-zinc-400") })}
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="mt-auto p-4 border-t border-zinc-800">
          <div className="flex items-center gap-3 p-2 hover:bg-zinc-800 rounded-lg cursor-pointer transition-colors">
            <div className="w-8 h-8 bg-zinc-700 rounded-full flex items-center justify-center overflow-hidden">
               <User className="w-4 h-4" />
            </div>
            <div>
              <p className="text-sm font-medium text-white">Institutional Account</p>
              <p className="text-xs text-zinc-500">Tier 1 Access</p>
            </div>
          </div>
        </div>
      </aside>

      <main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="h-16 border-b border-zinc-800 bg-[#000000]/80 backdrop-blur-md flex items-center justify-between px-8 sticky top-0 z-10">
          <div className="flex items-center gap-4 flex-1">
            <div className="relative max-w-md w-full">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500" />
              <input
                type="text"
                placeholder="Search VEDAQ Terminal..."
                className="w-full bg-zinc-900 border border-zinc-800 rounded-full py-1.5 pl-10 pr-4 text-sm focus:outline-none focus:ring-1 focus:ring-orange-500 transition-all"
              />
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button className="p-2 text-zinc-400 hover:text-white transition-colors relative">
              <Bell className="w-5 h-5" />
              <span className="absolute top-2 right-2 w-2 h-2 bg-orange-500 rounded-full border-2 border-[#000000]"></span>
            </button>
            <button className="p-2 text-zinc-400 hover:text-white transition-colors">
              <Settings className="w-5 h-5" />
            </button>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto bg-[#000000] p-8">
          <div className="max-w-7xl mx-auto h-full">
            {children}
          </div>
        </div>
      </main>
    </div>
  );
};

export default Layout;
