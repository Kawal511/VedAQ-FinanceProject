
import React, { useState } from 'react';
import { 
  Play, 
  Calendar, 
  Settings, 
  Download, 
  Filter, 
  TrendingUp, 
  ArrowUpRight, 
  ArrowDownRight,
  RefreshCw,
  Search,
  PieChart,
  Grid
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { cn } from '../lib/utils';

const mockEquityData = Array.from({ length: 50 }, (_, i) => ({
  date: i,
  value: 100000 + i * 500 + Math.sin(i / 3) * 3000
}));

const Backtesting: React.FC = () => {
  const [isRunning, setIsRunning] = useState(false);
  const [showResults, setShowResults] = useState(false);

  const startBacktest = () => {
    setIsRunning(true);
    setTimeout(() => {
      setIsRunning(false);
      setShowResults(true);
    }, 2500);
  };

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            Simulation Center <span className="text-zinc-600 font-normal">/</span> <span className="text-orange-500 font-mono text-lg">Backtesting</span>
          </h2>
          <p className="text-zinc-500">Validate strategy robustness on high-fidelity historical data.</p>
        </div>
        <div className="flex items-center gap-2">
           <button className="flex items-center gap-2 px-4 py-2 bg-zinc-900 border border-zinc-800 text-white rounded-lg text-sm font-bold hover:bg-zinc-800 transition-all">
             <Download className="w-4 h-4" /> Export Report
           </button>
           <button className="flex items-center gap-2 px-4 py-2 bg-orange-600 text-white rounded-lg text-sm font-bold hover:bg-orange-500 transition-all shadow-lg">
             <RefreshCw className="w-4 h-4" /> Compare Runs
           </button>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-6 flex-1 overflow-hidden">
        {/* Sidebar: Config */}
        <div className="col-span-3 flex flex-col bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
          <div className="border-beam-animation opacity-20" />
          <h3 className="text-xs font-black text-zinc-500 uppercase tracking-widest mb-6 flex items-center gap-2">
            <Settings className="w-4 h-4" /> Simulation Config
          </h3>
          <div className="space-y-6 flex-1">
             <div>
               <label className="text-[10px] font-bold text-zinc-600 uppercase block mb-2">Target Strategy</label>
               <select className="w-full bg-zinc-900 border border-zinc-800 rounded-xl p-3 text-xs text-white outline-none">
                 <option>SMA Crossover v2.1</option>
                 <option>Mean Reversion (Alpha)</option>
                 <option>Institutional Flow Tracker</option>
               </select>
             </div>
             <div>
               <label className="text-[10px] font-bold text-zinc-600 uppercase block mb-2">Backtest Period</label>
               <div className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2">
                  <Calendar className="w-3.5 h-3.5 text-zinc-500" />
                  <span className="text-xs text-zinc-300">2020-01-01 to Present</span>
               </div>
             </div>
             <div>
               <label className="text-[10px] font-bold text-zinc-600 uppercase block mb-2">Initial Liquidity</label>
               <div className="flex items-center gap-2 bg-zinc-900 border border-zinc-800 rounded-xl px-3 py-2 font-mono">
                  <span className="text-orange-500">₹</span>
                  <input type="text" defaultValue="1,000,000" className="bg-transparent border-none text-xs text-white outline-none w-full" />
               </div>
             </div>
             <div>
               <label className="text-[10px] font-bold text-zinc-600 uppercase block mb-2">Friction Factors</label>
               <div className="space-y-3">
                  <div className="flex justify-between items-center text-[10px]">
                    <span className="text-zinc-500">Slippage (bps)</span>
                    <span className="text-white font-mono">1.5</span>
                  </div>
                  <div className="flex justify-between items-center text-[10px]">
                    <span className="text-zinc-500">Brokerage Fee</span>
                    <span className="text-white font-mono">₹20 / order</span>
                  </div>
               </div>
             </div>
          </div>
          <button 
            onClick={startBacktest}
            disabled={isRunning}
            className={cn("w-full py-4 rounded-xl font-black text-xs uppercase tracking-[0.2em] transition-all flex items-center justify-center gap-3", isRunning ? "bg-zinc-800 text-zinc-500 cursor-not-allowed" : "bg-orange-600 hover:bg-orange-500 text-white shadow-xl shadow-orange-900/20")}
          >
            {isRunning ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            {isRunning ? 'Processing...' : 'Run Simulation'}
          </button>
        </div>

        {/* Main View: Results or Empty State */}
        <div className="col-span-9 flex flex-col gap-6 overflow-y-auto">
          {showResults ? (
            <>
              {/* Metrics Row */}
              <div className="grid grid-cols-4 gap-4">
                {[
                  { label: 'Total Return', value: '+45.32%', sub: 'Alpha: 12.1%', icon: <ArrowUpRight className="text-emerald-500" /> },
                  { label: 'Sharpe Ratio', value: '1.82', sub: 'Inv Ratio: 0.94', icon: <TrendingUp className="text-orange-500" /> },
                  { label: 'Max Drawdown', value: '-12.4%', sub: 'Recovery: 42d', icon: <ArrowDownRight className="text-red-500" /> },
                  { label: 'Win Rate', value: '58.4%', sub: '742 trades', icon: <PieChart className="text-orange-500" /> },
                ].map((m, i) => (
                  <div key={i} className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-beam-container">
                    <div className="border-beam-animation opacity-20" />
                    <div className="flex justify-between mb-4">
                       <span className="text-[10px] font-black text-zinc-500 uppercase tracking-widest">{m.label}</span>
                       {m.icon}
                    </div>
                    <div className="flex items-baseline gap-2">
                       <span className="text-2xl font-bold text-white font-mono">{m.value}</span>
                       <span className="text-[10px] text-zinc-500 font-medium">{m.sub}</span>
                    </div>
                  </div>
                ))}
              </div>

              {/* Chart Panel */}
              <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 h-[400px] flex flex-col border-beam-container">
                <div className="border-beam-animation opacity-30" />
                <div className="flex items-center justify-between mb-8 relative z-10">
                   <h4 className="text-[10px] font-black text-white uppercase tracking-widest">Portfolio Performance Projection</h4>
                   <div className="flex gap-4">
                      <div className="flex items-center gap-2 text-[10px] font-bold text-orange-500">
                         <div className="w-2 h-2 rounded-full bg-orange-500" /> VEDAQ Equity
                      </div>
                      <div className="flex items-center gap-2 text-[10px] font-bold text-zinc-600">
                         <div className="w-2 h-2 rounded-full bg-zinc-800" /> Benchmark (NIFTY)
                      </div>
                   </div>
                </div>
                <div className="flex-1 relative z-10">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={mockEquityData}>
                      <defs>
                        <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#f97316" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#f97316" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f23" />
                      <XAxis dataKey="date" hide />
                      <YAxis stroke="#52525b" fontSize={10} axisLine={false} tickLine={false} tickFormatter={(val) => `₹${val/1000}k`} />
                      <Tooltip contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                      <Area type="monotone" dataKey="value" stroke="#f97316" fillOpacity={1} fill="url(#colorValue)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Bottom: Logs and Heatmap placeholder */}
              <div className="grid grid-cols-2 gap-6">
                <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-beam-container">
                  <div className="border-beam-animation opacity-20" />
                  <h4 className="text-[10px] font-black text-white uppercase tracking-widest mb-4">Execution Log</h4>
                  <div className="space-y-1">
                    {[1, 2, 3, 4, 5].map(i => (
                      <div key={i} className="flex items-center justify-between py-2.5 border-b border-zinc-800/50 last:border-0 text-[10px]">
                        <div className="flex items-center gap-2">
                          <span className="text-zinc-600 font-mono">2023-11-0{i}</span>
                          <span className={`font-bold ${i % 2 === 0 ? 'text-emerald-500' : 'text-red-500'}`}>{i % 2 === 0 ? 'BUY' : 'SELL'}</span>
                        </div>
                        <span className="text-white font-mono">RELIANCE @ ₹2,952.10</span>
                        <span className="text-emerald-500 font-bold">+₹1,240</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-beam-container">
                  <div className="border-beam-animation opacity-10" />
                  <h4 className="text-[10px] font-black text-white uppercase tracking-widest mb-4">Alpha Distribution</h4>
                  <div className="flex items-center justify-center h-full pb-8">
                     <div className="grid grid-cols-6 gap-1">
                        {Array.from({ length: 36 }).map((_, i) => (
                           <div key={i} className={cn("w-6 h-6 rounded", i % 3 === 0 ? "bg-orange-600/60" : i % 5 === 0 ? "bg-orange-600/20" : "bg-zinc-800")} title={`ROI: ${(Math.random() * 5).toFixed(1)}%`} />
                        ))}
                     </div>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-center p-12 bg-zinc-900/20 rounded-2xl border-2 border-dashed border-zinc-800">
               <Grid className="w-12 h-12 text-zinc-800 mb-6" />
               <h3 className="text-lg font-bold text-white uppercase tracking-widest mb-2">Simulation Standby</h3>
               <p className="text-zinc-500 max-w-sm mb-8">
                 Configure your strategy parameters and date ranges in the left panel to begin a VEDAQ high-fidelity simulation.
               </p>
               {isRunning && (
                 <div className="flex items-center gap-3 text-orange-500 font-black animate-pulse uppercase tracking-[0.2em] text-xs">
                   <RefreshCw className="w-4 h-4 animate-spin" /> Provisioning Computing Nodes...
                 </div>
               )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Backtesting;
