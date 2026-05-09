import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  Settings2,
  ChevronRight,
  Plus,
  Save,
  Code,
  Zap,
  Activity,
  Trash2,
  Lock,
  Calculator,
  Download,
  Terminal,
  LayoutGrid,
  RefreshCw,
  SlidersHorizontal
} from 'lucide-react';
import { cn } from '../lib/utils';
import SmartChartContainer from '../components/SmartChartContainer';
import { IndicatorConfig, IndicatorType } from '../lib/indicators';

// Indicator Registry (Institutional Standard)
const INDICATOR_REGISTRY = [
  { id: 'SMA', name: 'SMA', category: 'Trend', description: 'Simple Moving Average', formula: 'Σ(Price) / n', params: { period: 14 } },
  { id: 'EMA', name: 'EMA', category: 'Trend', description: 'Exponential Moving Average', formula: 'EMA = (P * α) + (prevEMA * (1-α))', params: { period: 20 } },
  { id: 'RSI', name: 'RSI', category: 'Momentum', description: 'Relative Strength Index', formula: '100 - (100 / (1 + RS))', params: { period: 14 } },
  { id: 'MACD', name: 'MACD', category: 'Momentum', description: 'Convergence Divergence', formula: 'EMA(12) - EMA(26)', params: { fastPeriod: 12, slowPeriod: 26, signalPeriod: 9 } },
  { id: 'ATR', name: 'ATR', category: 'Volatility', description: 'Volatility indicator', formula: 'Average(True Range, n)', params: { period: 14 } },
];

const FeatureEngineering: React.FC = () => {
  const [ticker, setTicker] = useState('AAPL');
  const [searchQuery, setSearchQuery] = useState('');
  const [indicators, setIndicators] = useState<IndicatorConfig[]>([]);
  const [selectedStudyId, setSelectedStudyId] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);

  const addIndicator = (indId: IndicatorType) => {
    const reg = INDICATOR_REGISTRY.find(r => r.id === indId);
    if (!reg) return;

    const id = `${indId}-${Math.random().toString(36).substring(7)}`;
    const newIndicator: IndicatorConfig = {
      id,
      type: indId,
      params: { ...reg.params },
      color: '#orange-500' // Default fallback
    };

    // Assign standard colors
    if (indId === 'SMA') newIndicator.color = '#3b82f6';
    if (indId === 'EMA') newIndicator.color = '#10b981';
    if (indId === 'RSI') newIndicator.color = '#f59e0b';
    if (indId === 'MACD') newIndicator.color = '#8b5cf6';
    if (indId === 'ATR') newIndicator.color = '#ec4899';

    setIndicators([...indicators, newIndicator]);
    setSelectedStudyId(id);
  };

  const removeIndicator = (id: string) => {
    setIndicators(indicators.filter(ind => ind.id !== id));
    if (selectedStudyId === id) setSelectedStudyId(null);
  };

  const updateStudyInput = (id: string, inputName: string, value: any) => {
    setIndicators(indicators.map(ind => {
      if (ind.id === id) {
        return { ...ind, params: { ...ind.params, [inputName]: value } };
      }
      return ind;
    }));
  };

  const handleExportFeatures = async () => {
    setIsExporting(true);
    await new Promise(r => setTimeout(r, 2000));
    const csvContent = "timestamp,open,high,low,close,volume," + indicators.map(s => s.type).join(",");
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.setAttribute('hidden', '');
    a.setAttribute('href', url);
    a.setAttribute('download', 'veda_features_export.csv');
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setIsExporting(false);
  };

  const currentStudy = indicators.find(s => s.id === selectedStudyId);
  const registryMeta = INDICATOR_REGISTRY.find(r => r.id === currentStudy?.type);

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            Indicator Lab <span className="text-zinc-600 font-normal">/</span> <span className="text-orange-500 font-mono text-lg">Feature Engineering</span>
          </h2>
          <p className="text-zinc-500">Orchestrate analytical features for institutional research pipelines.</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center bg-zinc-900 border border-zinc-800 rounded-lg p-1">
            <button className="px-3 py-1.5 text-[10px] font-bold uppercase tracking-widest bg-orange-600 text-white rounded-md shadow-lg shadow-orange-900/20">Active Lab</button>
            <button className="px-3 py-1.5 text-[10px] font-bold uppercase tracking-widest text-zinc-500 hover:text-white transition-colors">Shared Sets</button>
          </div>
        </div>
      </div>

      <div className="flex-1 grid grid-cols-12 gap-6 overflow-hidden">
        {/* Left: Indicator Library */}
        <div className="col-span-3 flex flex-col bg-[#0a0a0b] border border-zinc-800 rounded-2xl overflow-hidden border-beam-container">
          <div className="border-beam-animation opacity-20" />
          <div className="p-4 border-b border-zinc-800 bg-zinc-900/20">
            <h3 className="text-[10px] font-black text-zinc-500 uppercase tracking-widest mb-3">Feature Library</h3>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-500" />
              <input
                type="text"
                placeholder="Search Trend, Momentum..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-zinc-950 border border-zinc-800 rounded-xl py-2 pl-9 pr-4 text-xs focus:outline-none focus:border-orange-500 transition-all text-white"
              />
            </div>
          </div>
          <div className="flex-1 overflow-y-auto p-2 custom-scrollbar space-y-6">
            {['Trend', 'Momentum', 'Volatility', 'Volume'].map(cat => (
              <div key={cat} className="space-y-1">
                <p className="text-[10px] font-black text-zinc-700 uppercase tracking-widest px-3 mb-2">{cat}</p>
                {INDICATOR_REGISTRY.filter(i => i.category === cat && i.name.toLowerCase().includes(searchQuery.toLowerCase())).map(ind => (
                  <button
                    key={ind.id}
                    onClick={() => addIndicator(ind.id as IndicatorType)}
                    className="w-full flex items-center justify-between px-3 py-3 rounded-xl hover:bg-zinc-900 group transition-all text-left border border-transparent hover:border-zinc-800"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-xl bg-zinc-900 flex items-center justify-center border border-zinc-800 group-hover:border-orange-500/30 transition-colors">
                        <Activity className="w-4 h-4 text-zinc-600 group-hover:text-orange-500 transition-colors" />
                      </div>
                      <div>
                        <p className="text-xs font-bold text-zinc-300 group-hover:text-white transition-colors">{ind.name}</p>
                        <p className="text-[9px] text-zinc-600 font-medium">{ind.description}</p>
                      </div>
                    </div>
                    <ChevronRight className="w-4 h-4 text-zinc-800 group-hover:text-white transition-colors" />
                  </button>
                ))}
              </div>
            ))}
          </div>
        </div>

        {/* Center: Live Chart Canvas (Technical Indicator Engine) */}
        <div className="col-span-6 flex flex-col bg-[#111114] border border-zinc-800 rounded-2xl overflow-hidden relative border-beam-container">
          <div className="border-beam-animation opacity-30" />
          <div className="flex-1 w-full relative bg-[#000000]">
            <SmartChartContainer
              ticker={ticker}
              indicators={indicators}
              onIndicatorsChange={setIndicators}
            />

            {/* Overlays for active indicator status */}
            <div className="absolute bottom-4 left-4 z-10 flex gap-2 overflow-x-auto pb-2 max-w-full">
              {indicators.map(s => (
                <div
                  key={s.id}
                  onClick={() => setSelectedStudyId(s.id)}
                  className={cn(
                    "px-3 py-1 rounded bg-black/60 border text-[9px] font-black uppercase cursor-pointer backdrop-blur-md transition-all whitespace-nowrap",
                    selectedStudyId === s.id ? "border-orange-500 text-orange-500 scale-105" : "border-zinc-800 text-zinc-500 hover:text-zinc-300"
                  )}
                >
                  {s.type}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right: Real-time Study Settings */}
        <div className="col-span-3 flex flex-col gap-6 overflow-y-auto custom-scrollbar">
          {currentStudy ? (
            <>
              <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
                <div className="border-beam-animation opacity-20" />
                <div className="flex items-center justify-between mb-6">
                  <h3 className="text-[10px] font-black text-white uppercase tracking-widest flex items-center gap-2">
                    <SlidersHorizontal className="w-4 h-4 text-orange-500" /> Inputs
                  </h3>
                  <button onClick={() => removeIndicator(currentStudy.id)} className="p-1.5 text-zinc-600 hover:text-red-500 transition-colors">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
                <div className="space-y-6">
                  <div className="space-y-4">
                    <p className="text-[10px] font-bold text-zinc-600 uppercase">Hyperparameters</p>
                    <div className="p-4 bg-zinc-950 rounded-xl border border-zinc-900 space-y-4">
                      <div>
                        <label className="text-[9px] font-black text-zinc-500 uppercase tracking-widest mb-2 block">Primary Length</label>
                        <input
                          type="range"
                          min="1" max="200"
                          className="w-full accent-orange-500 bg-zinc-900"
                          onChange={(e) => updateStudyInput(currentStudy.id, "length", parseInt(e.target.value))}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="pt-6 border-t border-zinc-800">
                    <h4 className="text-[9px] font-black text-zinc-500 uppercase mb-4 tracking-widest">Logic Notation</h4>
                    <div className="bg-zinc-950 p-4 rounded-xl border border-zinc-900 font-mono text-xs text-orange-400/80 leading-relaxed">
                      {registryMeta?.formula || "Institutional Standard Vector"}
                    </div>
                  </div>
                </div>
              </div>

              <div className="bg-zinc-900/40 border border-zinc-800 rounded-2xl p-5 border-beam-container">
                <div className="border-beam-animation opacity-10" />
                <h4 className="text-[10px] font-black text-white uppercase tracking-widest">ML Compatibility</h4>
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-emerald-500/10 rounded-lg">
                    <RefreshCw className="w-4 h-4 text-emerald-500" />
                  </div>
                  <p className="text-[9px] text-zinc-500 leading-relaxed">
                    Vector output for <span className="text-white font-bold">{currentStudy.type}</span> is aligned to training sequences.
                  </p>
                </div>
              </div>
            </>
          ) : (
            <div className="bg-[#0a0a0b] border border-zinc-800 rounded-2xl p-10 flex flex-col items-center justify-center text-center opacity-40">
              <Lock className="w-8 h-8 text-zinc-800 mb-4" />
              <p className="text-[10px] font-black text-zinc-600 uppercase tracking-widest leading-loose">
                Select an active study on the chart to adjust research parameters
              </p>
            </div>
          )}

          <div className="mt-auto bg-orange-600/5 border border-orange-500/10 rounded-2xl p-5">
            <div className="flex items-center gap-4 mb-4">
              <div className="p-2.5 bg-orange-500/10 rounded-xl border border-orange-500/20 shadow-inner">
                <Terminal className="w-4 h-4 text-orange-500" />
              </div>
              <div>
                <h4 className="text-[10px] font-black text-white uppercase tracking-widest">Python Export</h4>
                <p className="text-[10px] text-zinc-600">Pandas-TA Compliant</p>
              </div>
            </div>
            <button className="w-full py-3 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded-xl text-orange-500 text-[10px] font-black uppercase tracking-[0.2em] transition-all flex items-center justify-center gap-2">
              <Code className="w-3.5 h-3.5" /> Copy Code
            </button>
          </div>
        </div>
      </div>

      {/* Persistent Bottom Toolbar (Control Center) */}
      <div className="h-16 bg-[#111114] border border-zinc-800 rounded-2xl px-6 flex items-center justify-between shadow-2xl relative border-beam-container">
        <div className="border-beam-animation opacity-40" />
        <div className="flex items-center gap-6 relative z-10">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1.5 px-3 py-1.5 bg-zinc-950 rounded-lg border border-zinc-800 text-[10px] font-bold text-zinc-400">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" /> NETWORK STATUS: OPTIMAL
            </div>
            <div className="flex items-center gap-2 text-[10px] font-bold text-zinc-600">
              <LayoutGrid className="w-3.5 h-3.5" /> Features Bound: {indicators.length}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 relative z-10">
          <button className="flex items-center gap-2 px-4 py-2 bg-zinc-950 border border-zinc-800 text-zinc-400 hover:text-white rounded-lg text-[10px] font-bold uppercase tracking-widest transition-all hover:border-zinc-700">
            <Calculator className="w-4 h-4" /> Custom Formula
          </button>
          <button className="flex items-center gap-2 px-4 py-2 bg-zinc-950 border border-zinc-800 text-zinc-400 hover:text-white rounded-lg text-[10px] font-bold uppercase tracking-widest transition-all hover:border-zinc-700">
            <Save className="w-4 h-4" /> Save Lab Preset
          </button>
          <div className="h-6 w-px bg-zinc-800 mx-2" />
          <button
            onClick={handleExportFeatures}
            disabled={isExporting}
            className={cn(
              "flex items-center gap-2 px-6 py-2 rounded-lg text-[10px] font-black uppercase tracking-[0.2em] transition-all shadow-lg",
              isExporting ? "bg-refresh-cw className='w-4 h-4 animate-spin'" : "bg-orange-600 hover:bg-orange-500 text-white shadow-orange-900/20"
            )}
          >
            {isExporting ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
            {isExporting ? "Processing Vector..." : "Export Feature Vector"}
          </button>
        </div>
      </div>
    </div>
  );
};

export default FeatureEngineering;
