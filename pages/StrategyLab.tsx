
import React, { useState } from 'react';
import { useOHLCV } from '../lib/useOHLCV';
import { FeatureChart } from '../components/FeatureChart';
import { runQuickBacktest, BacktestResults } from '../services/backtestService';
import { 
  Plus, 
  Trash2, 
  Settings2, 
  Zap, 
  ShieldCheck, 
  Code, 
  Play, 
  Copy, 
  ArrowRight,
  ChevronDown,
  LayoutGrid,
  Activity,
  BarChart4,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
  X
} from 'lucide-react';
import { cn } from '../lib/utils';

const STRATEGY_TEMPLATES = [
  { id: 'sma', name: 'SMA Crossover', description: 'Classic trend-following strategy using simple moving averages.', type: 'Trend' },
  { id: 'rsi', name: 'RSI Mean Reversion', description: 'Counter-trend strategy identifying oversold conditions.', type: 'Mean Reversion' },
  { id: 'ml', name: 'ML Momentum', description: 'Assisted by LSTM models to weigh momentum confidence.', type: 'AI Assisted' },
];

const StrategyLab: React.FC = () => {

  const [conditions, setConditions] = useState([{ id: 1, left: 'RSI', op: '<', right: '30' }]);
  const [activeTab, setActiveTab] = useState<'visual' | 'code'>('visual');
  const [isRunningBacktest, setIsRunningBacktest] = useState(false);
  const [backtestResults, setBacktestResults] = useState<BacktestResults | null>(null);
  const [showResults, setShowResults] = useState(false);
  
  // --- Indicator Lab State ---
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [interval, setInterval] = useState('1h');
  const [formula, setFormula] = useState('RSI(14)');
  const { data: ohlcv, loading, error } = useOHLCV(symbol, interval);

  const addCondition = () => {
    setConditions([...conditions, { id: Date.now(), left: 'Price', op: '>', right: 'SMA(50)' }]);
  };

  const handleRunBacktest = async () => {
    setIsRunningBacktest(true);
    try {
      console.log('🚀 Starting backtest...');
      const results = await runQuickBacktest({
        fast_ma: 10,
        slow_ma: 50,
        confidence_threshold: 0.7,
        position_size: 0.2
      });
      console.log('✅ Backtest complete:', results);
      setBacktestResults(results);
      setShowResults(true);
    } catch (error) {
      console.error('❌ Backtest failed:', error);
      alert('Backtest failed. Check console for details.');
    } finally {
      setIsRunningBacktest(false);
    }
  };

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            Strategy Lab <span className="text-zinc-600 font-normal">/</span> <span className="text-orange-500 font-mono text-lg">Builder</span>
          </h2>
          <p className="text-zinc-500">Architect proprietary systematic trading logic.</p>
        </div>
        <div className="flex items-center gap-3">
          <button 
            onClick={handleRunBacktest}
            disabled={isRunningBacktest}
            className={cn(
              "flex items-center gap-2 px-4 py-2 text-white rounded-lg text-sm font-bold transition-all shadow-lg shadow-orange-900/20",
              isRunningBacktest 
                ? "bg-zinc-700 cursor-not-allowed" 
                : "bg-orange-600 hover:bg-orange-500"
            )}
          >
            <Play className={cn("w-4 h-4", isRunningBacktest && "animate-spin")} /> 
            {isRunningBacktest ? 'Running...' : 'Run Quick Backtest'}
          </button>
          <button className="flex items-center gap-2 px-4 py-2 bg-zinc-900 border border-zinc-800 text-white rounded-lg text-sm font-bold hover:bg-zinc-800 transition-all">
            <Plus className="w-4 h-4" /> Save Strategy
          </button>
        </div>
      </div>

      {/* Backtest Results Modal */}
      {showResults && backtestResults && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-6">
          <div className="bg-[#111114] border-2 border-orange-500/30 rounded-3xl p-8 max-w-4xl w-full animate-in slide-in-from-bottom-4 duration-300 shadow-2xl shadow-orange-900/20">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="text-2xl font-bold text-white mb-1">Backtest Results</h3>
                <p className="text-sm text-zinc-500">
                  {backtestResults.start_date} → {backtestResults.end_date}
                </p>
              </div>
              <button 
                onClick={() => setShowResults(false)}
                className="p-2 hover:bg-zinc-800 rounded-lg transition-colors"
              >
                <X className="w-5 h-5 text-zinc-400" />
              </button>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-3 gap-4 mb-6">
              <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-zinc-500 uppercase tracking-wider">CAGR</span>
                  <TrendingUp className="w-4 h-4 text-orange-500" />
                </div>
                <div className="flex items-baseline gap-2">
                  <span className={cn(
                    "text-3xl font-bold font-mono",
                    backtestResults.cagr >= 0 ? "text-emerald-500" : "text-red-500"
                  )}>
                    {(backtestResults.cagr * 100).toFixed(2)}%
                  </span>
                </div>
              </div>

              <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-zinc-500 uppercase tracking-wider">Sharpe Ratio</span>
                  <Activity className="w-4 h-4 text-blue-500" />
                </div>
                <div className="flex items-baseline gap-2">
                  <span className="text-3xl font-bold text-white font-mono">
                    {backtestResults.sharpe_ratio.toFixed(2)}
                  </span>
                </div>
              </div>

              <div className="bg-zinc-900/50 border border-zinc-800 rounded-xl p-5">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-zinc-500 uppercase tracking-wider">Max Drawdown</span>
                  <ArrowDownRight className="w-4 h-4 text-red-500" />
                </div>
                <div className="flex items-baseline gap-2">
                  <span className="text-3xl font-bold text-red-500 font-mono">
                    {(backtestResults.max_drawdown * 100).toFixed(2)}%
                  </span>
                </div>
              </div>
            </div>

            {/* Additional Stats */}
            <div className="grid grid-cols-2 gap-4 p-5 bg-zinc-950/50 rounded-xl border border-zinc-800">
              <div className="flex justify-between items-center py-2 border-b border-zinc-800">
                <span className="text-sm text-zinc-400">Total Trades</span>
                <span className="text-sm font-bold text-white font-mono">{backtestResults.total_trades}</span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-zinc-800">
                <span className="text-sm text-zinc-400">Win Rate</span>
                <span className={cn(
                  "text-sm font-bold font-mono",
                  backtestResults.win_rate >= 0.5 ? "text-emerald-500" : "text-orange-500"
                )}>
                  {(backtestResults.win_rate * 100).toFixed(1)}%
                </span>
              </div>
              <div className="flex justify-between items-center py-2">
                <span className="text-sm text-zinc-400">Period</span>
                <span className="text-sm font-mono text-zinc-300">
                  {Math.ceil((new Date(backtestResults.end_date).getTime() - new Date(backtestResults.start_date).getTime()) / (1000 * 60 * 60 * 24))} days
                </span>
              </div>
              <div className="flex justify-between items-center py-2">
                <span className="text-sm text-zinc-400">Avg Trades/Day</span>
                <span className="text-sm font-mono text-zinc-300">
                  {(backtestResults.total_trades / Math.ceil((new Date(backtestResults.end_date).getTime() - new Date(backtestResults.start_date).getTime()) / (1000 * 60 * 60 * 24))).toFixed(2)}
                </span>
              </div>
            </div>

            <button 
              onClick={() => setShowResults(false)}
              className="w-full mt-6 py-3 bg-orange-600 hover:bg-orange-500 text-white rounded-xl text-sm font-bold uppercase tracking-wider transition-all"
            >
              Close
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-12 gap-6 flex-1 overflow-hidden">
        {/* --- Indicator Lab Controls & Chart --- */}
        <div className="col-span-12 mb-4">
          <div className="flex items-center gap-4 mb-2">
            <label className="text-xs text-zinc-400">Symbol:</label>
            <input value={symbol} onChange={e => setSymbol(e.target.value.toUpperCase())} className="bg-zinc-900 border border-zinc-800 rounded px-2 py-1 text-xs text-white w-28" />
            <label className="text-xs text-zinc-400 ml-4">Timeframe:</label>
            <select value={interval} onChange={e => setInterval(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded px-2 py-1 text-xs text-white">
              <option value="1m">1m</option>
              <option value="5m">5m</option>
              <option value="15m">15m</option>
              <option value="1h">1h</option>
              <option value="4h">4h</option>
              <option value="1d">1d</option>
            </select>
            <label className="text-xs text-zinc-400 ml-4">Formula:</label>
            <input value={formula} onChange={e => setFormula(e.target.value)} className="bg-zinc-900 border border-zinc-800 rounded px-2 py-1 text-xs text-white w-64 font-mono" />
          </div>
          <div className="mt-2">
            {loading && <div className="text-xs text-orange-500">Loading OHLCV data...</div>}
            {error && <div className="text-xs text-red-500">{error}</div>}
            {ohlcv && ohlcv.length > 0 && <FeatureChart ohlcv={ohlcv} formula={formula} />}
          </div>
        </div>
        {/* Left: Templates */}
        <div className="col-span-3 flex flex-col gap-6">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-beam-container">
            <div className="border-beam-animation opacity-20" />
            <h3 className="text-xs font-black text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-2">
              <LayoutGrid className="w-4 h-4 text-orange-500" /> Starter Templates
            </h3>
            <div className="space-y-3">
              {STRATEGY_TEMPLATES.map(tmp => (
                <button key={tmp.id} className="w-full text-left p-4 bg-zinc-900/50 border border-zinc-800 hover:border-orange-500/50 rounded-xl transition-all group">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-bold text-white group-hover:text-orange-500 transition-colors">{tmp.name}</span>
                    <span className="text-[8px] bg-zinc-800 text-zinc-500 px-1.5 py-0.5 rounded uppercase font-bold">{tmp.type}</span>
                  </div>
                  <p className="text-[10px] text-zinc-500 leading-relaxed">{tmp.description}</p>
                </button>
              ))}
            </div>
          </div>

          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 flex-1 border-beam-container">
            <div className="border-beam-animation opacity-10" />
            <h3 className="text-xs font-black text-zinc-500 uppercase tracking-widest mb-4">Risk Guards</h3>
            <div className="space-y-4">
              <div>
                <label className="text-[10px] font-bold text-zinc-600 uppercase mb-2 block">Max Position Size</label>
                <div className="flex items-center gap-3">
                   <input type="range" className="flex-1 accent-orange-500" min="1" max="50" defaultValue="5" />
                   <span className="text-xs font-mono text-white">5%</span>
                </div>
              </div>
              <div className="pt-2">
                 <label className="text-[10px] font-bold text-zinc-600 uppercase mb-3 block">Regime Filters</label>
                 <div className="space-y-2">
                   {['Bullish Regime', 'High Volatility', 'Low Liquidity'].map(f => (
                     <label key={f} className="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" defaultChecked className="w-3.5 h-3.5 rounded bg-zinc-900 border-zinc-800 checked:bg-orange-500 text-orange-500" />
                        <span className="text-[10px] text-zinc-400 font-medium">{f}</span>
                     </label>
                   ))}
                 </div>
              </div>
            </div>
          </div>
        </div>

        {/* Center: Builder Canvas */}
        <div className="col-span-6 flex flex-col bg-[#111114] border border-zinc-800 rounded-2xl overflow-hidden border-beam-container">
          <div className="border-beam-animation opacity-30" />
          <div className="flex border-b border-zinc-800 relative z-10">
             <button 
              onClick={() => setActiveTab('visual')}
              className={cn("px-6 py-4 text-xs font-bold uppercase tracking-widest transition-all", activeTab === 'visual' ? "text-orange-500 border-b border-orange-500 bg-orange-500/5" : "text-zinc-500 hover:text-white")}
             >
               Visual Logic
             </button>
             <button 
              onClick={() => setActiveTab('code')}
              className={cn("px-6 py-4 text-xs font-bold uppercase tracking-widest transition-all", activeTab === 'code' ? "text-orange-500 border-b border-orange-500 bg-orange-500/5" : "text-zinc-500 hover:text-white")}
             >
               Code View
             </button>
          </div>

          <div className="flex-1 overflow-y-auto p-8 relative z-10">
            {activeTab === 'visual' ? (
              <div className="space-y-8">
                {/* Entry Section */}
                <div className="space-y-4">
                  <h4 className="text-[10px] font-black text-white uppercase tracking-widest flex items-center gap-2">
                    <Zap className="w-3.5 h-3.5 text-orange-500" /> Entry Conditions
                  </h4>
                  <div className="space-y-3">
                    {conditions.map((c, i) => (
                      <React.Fragment key={c.id}>
                        <div className="flex items-center gap-3 animate-in slide-in-from-left-2 duration-300">
                           <div className="flex-1 grid grid-cols-3 gap-2">
                              <select className="bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white">
                                <option>{c.left}</option>
                                <option>EMA (20)</option>
                                <option>Price</option>
                              </select>
                              <select className="bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white text-center font-mono">
                                <option>{c.op}</option>
                                <option>&gt;</option>
                                <option>==</option>
                              </select>
                              <input type="text" defaultValue={c.right} className="bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white" />
                           </div>
                           <button className="p-2 text-zinc-600 hover:text-red-500 transition-colors"><Trash2 className="w-4 h-4" /></button>
                        </div>
                        {i < conditions.length - 1 && (
                          <div className="flex justify-center">
                            <span className="text-[10px] font-black text-orange-500 bg-orange-500/10 px-2 py-0.5 rounded uppercase tracking-widest">AND</span>
                          </div>
                        )}
                      </React.Fragment>
                    ))}
                    <button 
                      onClick={addCondition}
                      className="w-full py-3 border-2 border-dashed border-zinc-800 rounded-xl text-zinc-500 hover:text-white hover:border-zinc-700 transition-all text-xs font-bold flex items-center justify-center gap-2"
                    >
                      <Plus className="w-4 h-4" /> Add Logic Condition
                    </button>
                  </div>
                </div>

                {/* Exit Section */}
                <div className="pt-8 border-t border-zinc-800/50 space-y-6">
                  <h4 className="text-[10px] font-black text-white uppercase tracking-widest flex items-center gap-2">
                    <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" /> Exit & Safeguards
                  </h4>
                  <div className="grid grid-cols-2 gap-6">
                    <div>
                       <label className="text-[10px] font-bold text-zinc-500 uppercase block mb-2">Stop Loss (%)</label>
                       <input type="number" defaultValue="2.5" className="w-full bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white" />
                    </div>
                    <div>
                       <label className="text-[10px] font-bold text-zinc-500 uppercase block mb-2">Take Profit (%)</label>
                       <input type="number" defaultValue="7.0" className="w-full bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white" />
                    </div>
                  </div>
                  <div>
                    <label className="text-[10px] font-bold text-zinc-500 uppercase block mb-2">Time-based Exit (Max Holding Period)</label>
                    <div className="flex items-center gap-3">
                      <input type="number" defaultValue="5" className="bg-zinc-900 border border-zinc-800 rounded-lg p-2.5 text-xs text-white w-24" />
                      <span className="text-[10px] font-bold text-zinc-600 uppercase tracking-widest">Trading Days</span>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="h-full bg-zinc-950 rounded-xl border border-zinc-800 p-6 font-mono text-sm overflow-hidden">
                <div className="flex items-center justify-between mb-4 pb-4 border-b border-zinc-900">
                  <span className="text-zinc-500">strategy_implementation.py</span>
                  <button className="text-orange-500 hover:text-orange-400 flex items-center gap-2 text-xs"><Copy className="w-3.5 h-3.5" /> Copy Code</button>
                </div>
                <pre className="text-blue-400 leading-relaxed overflow-x-auto">
{`class QuantitativeStrategy(VEDAQStrategy):
    def initialize(self):
        self.rsi = self.I(RSI, self.data.Close, 14)
        self.ma = self.I(SMA, self.data.Close, 50)
        
    def next(self):
        if self.rsi < 30 and self.data.Close > self.ma:
            self.buy(size=0.05)
            
        if self.data.Close > self.ma * 1.07:
            self.position.close()`}
                </pre>
              </div>
            )}
          </div>
        </div>

        {/* Right: Analysis & Meta */}
        <div className="col-span-3 flex flex-col gap-6 overflow-y-auto">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-beam-container">
            <div className="border-beam-animation opacity-20" />
            <h3 className="text-xs font-black text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-orange-500" /> Sizing Engine
            </h3>
            <div className="space-y-4">
              <div className="p-3 bg-zinc-900/80 rounded-xl border border-zinc-800">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] font-bold text-zinc-400">Model Weight</span>
                  <span className="text-xs font-mono text-white">ATR Based</span>
                </div>
                <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                  <div className="w-3/4 h-full bg-orange-600" />
                </div>
              </div>
              <div className="pt-2">
                <p className="text-[10px] text-zinc-500 italic leading-relaxed">
                  "Sizing is currently dynamically adjusted based on 20-day Average True Range. Strategy will downsize in high-volatility regimes."
                </p>
              </div>
            </div>
          </div>

          <div className="bg-orange-600/5 border border-orange-500/20 rounded-2xl p-5 flex-1 flex flex-col items-center justify-center text-center">
            <BarChart4 className="w-8 h-8 text-orange-500 mb-4" />
            <h4 className="text-xs font-bold text-white uppercase tracking-widest mb-2">Quick Evaluation</h4>
            <p className="text-[10px] text-zinc-500 mb-4">Run a 2-year backtest on historical candles instantly.</p>
            <button className="w-full py-2.5 bg-orange-600 hover:bg-orange-500 text-white rounded-xl text-[10px] font-bold uppercase tracking-[0.2em] transition-all shadow-lg shadow-orange-900/20">
              Benchmark Logic
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StrategyLab;
