
import React, { useState, useEffect } from 'react';
import { 
  BarChart4, 
  LineChart, 
  ArrowUpRight, 
  Database, 
  Target, 
  TrendingUp, 
  Waves, 
  Layers,
  PieChart,
  BarChart3,
  AlertTriangle,
  RefreshCw
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  LineChart as ReLineChart, 
  Line,
  Cell,
  Area,
  AreaChart
} from 'recharts';
import { cn } from '../lib/utils';
import { getDeepDiveAnalysis, DeepDiveMetrics } from '../services/analysisService';

const DeepDiveAnalysis: React.FC = () => {
  const [metrics, setMetrics] = useState<DeepDiveMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadAnalysisData();
  }, []);

  const loadAnalysisData = async () => {
    try {
      setLoading(true);
      setError(null);
      console.log('🔍 Fetching deep dive analysis data...');
      const data = await getDeepDiveAnalysis();
      console.log('✅ Data received:', data);
      console.log('📊 Rolling Sharpe points:', data?.rolling_sharpe?.length);
      console.log('📉 Drawdown points:', data?.drawdown_data?.length);
      setMetrics(data);
    } catch (err) {
      console.error('❌ Failed to load analysis data:', err);
      setError('Failed to load analysis data. Please ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-8 h-8 text-orange-500 animate-spin mx-auto mb-4" />
          <p className="text-zinc-400">Loading analysis data...</p>
        </div>
      </div>
    );
  }

  if (error || !metrics) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-center max-w-md">
          <AlertTriangle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <p className="text-red-400 mb-4">{error || 'No data available'}</p>
          <button 
            onClick={loadAnalysisData}
            className="px-4 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            Deep Dive Analysis <span className="text-zinc-600 font-normal">/</span> <span className="text-orange-500 font-mono text-lg">Quants</span>
          </h2>
          <p className="text-zinc-500">Deconstruct strategy performance through advanced statistical lenses.</p>
        </div>
        <div className="flex gap-2">
           <button 
             onClick={loadAnalysisData}
             className="flex items-center gap-2 px-4 py-2 bg-zinc-900 border border-zinc-800 text-white rounded-lg text-sm font-bold hover:bg-zinc-800 transition-all"
           >
             <RefreshCw className="w-4 h-4" /> Refresh Data
           </button>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-6 flex-1 min-h-0">
        {/* Rolling Statistics */}
        <div className="col-span-8 flex flex-col gap-6 overflow-y-auto min-h-0">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 flex flex-col border-beam-container" style={{ height: '350px' }}>
            <div className="border-beam-animation opacity-30" />
            <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
              <LineChart className="w-4 h-4 text-orange-500" /> Rolling Sharpe Ratio (90d window)
            </h3>
            <div style={{ width: '100%', height: '280px' }}>
              <ResponsiveContainer>
                <ReLineChart data={metrics.rolling_sharpe}>
                   <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f23" />
                   <XAxis dataKey="time" hide />
                   <YAxis stroke="#52525b" fontSize={10} domain={[0, 'auto']} axisLine={false} tickLine={false} />
                   <Tooltip contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                   <Line type="monotone" dataKey="sharpe" stroke="#f97316" strokeWidth={3} dot={false} />
                </ReLineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Drawdown Underwater Plot */}
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 flex flex-col border-beam-container" style={{ height: '300px' }}>
            <div className="border-beam-animation opacity-20" />
            <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-red-500" /> Drawdown Underwater Plot
            </h3>
            <div style={{ width: '100%', height: '230px' }}>
              <ResponsiveContainer>
                <AreaChart data={metrics.drawdown_data}>
                   <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f23" />
                   <XAxis dataKey="date" hide />
                   <YAxis stroke="#52525b" fontSize={10} axisLine={false} tickLine={false} />
                   <Tooltip contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                   <Area type="monotone" dataKey="drawdown" stroke="#ef4444" fill="#ef4444" fillOpacity={0.3} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Monthly Returns & Regime Performance */}
          <div className="grid grid-cols-2 gap-6" style={{ height: '300px' }}>
             <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container flex flex-col">
               <div className="border-beam-animation opacity-20" />
               <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
                 <BarChart4 className="w-4 h-4 text-emerald-500" /> Monthly Return Decomposition
               </h3>
               <div style={{ width: '100%', height: '230px' }}>
                 <ResponsiveContainer>
                    <BarChart data={metrics.monthly_returns.slice(-12)}>
                       <XAxis dataKey="month" fontSize={9} axisLine={false} tickLine={false} stroke="#52525b" />
                       <YAxis hide />
                       <Tooltip cursor={{fill: '#18181b'}} contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                       <Bar dataKey="return" radius={[4, 4, 0, 0]} fill="#10b981" />
                    </BarChart>
                 </ResponsiveContainer>
               </div>
             </div>

             <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container flex flex-col">
               <div className="border-beam-animation opacity-20" />
               <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
                 <Waves className="w-4 h-4 text-orange-500" /> Regime Performance Decomposition
               </h3>
               <div style={{ width: '100%', height: '230px' }}>
                 <ResponsiveContainer>
                    <BarChart data={metrics.regime_performance}>
                       <XAxis dataKey="name" fontSize={10} axisLine={false} tickLine={false} stroke="#52525b" />
                       <YAxis hide />
                       <Tooltip cursor={{fill: '#18181b'}} contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                       <Bar dataKey="return" radius={[4, 4, 0, 0]}>
                          {metrics.regime_performance.map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.fill} />
                          ))}
                       </Bar>
                    </BarChart>
                 </ResponsiveContainer>
               </div>
             </div>
          </div>

          {/* Model Accuracy Over Time & Error Analysis */}
          <div className="grid grid-cols-2 gap-6" style={{ height: '300px' }}>
             <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container flex flex-col">
               <div className="border-beam-animation opacity-20" />
               <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
                 <Target className="w-4 h-4 text-purple-500" /> Model Accuracy Over Time
               </h3>
               <div style={{ width: '100%', height: '230px' }}>
                 <ResponsiveContainer>
                    <ReLineChart data={metrics.model_accuracy}>
                       <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#1f1f23" />
                       <XAxis dataKey="window" fontSize={10} axisLine={false} tickLine={false} stroke="#52525b" />
                       <YAxis domain={[0, 1]} stroke="#52525b" fontSize={10} axisLine={false} tickLine={false} />
                       <Tooltip contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }} />
                       <Line type="monotone" dataKey="accuracy" stroke="#a855f7" strokeWidth={2} dot={false} />
                    </ReLineChart>
                 </ResponsiveContainer>
               </div>
             </div>

             <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container flex flex-col">
               <div className="border-beam-animation opacity-20" />
               <h3 className="text-xs font-black text-white uppercase tracking-widest mb-4 flex items-center gap-2">
                 <Target className="w-4 h-4 text-emerald-500" /> Prediction Calibration & Error Analysis
               </h3>
               <div className="space-y-4">
                  {[
                    { label: 'Long Signal Precision', value: metrics.prediction_calibration.long_signal_precision },
                    { label: 'Short Signal Precision', value: metrics.prediction_calibration.short_signal_precision },
                    { label: 'Signal Overlap Ratio', value: metrics.prediction_calibration.signal_overlap_ratio },
                  ].map((m, i) => (
                    <div key={i}>
                       <div className="flex justify-between text-[10px] font-bold text-zinc-500 uppercase mb-1.5">
                         <span>{m.label}</span>
                         <span className="text-white font-mono">{m.value.toFixed(2)}</span>
                       </div>
                       <div className="h-1.5 bg-zinc-900 rounded-full overflow-hidden">
                         <div className="h-full bg-emerald-600" style={{ width: `${m.value * 100}%` }} />
                       </div>
                    </div>
                  ))}
                  <div className="pt-3 border-t border-zinc-800 text-[10px] text-zinc-500">
                    <div className="flex justify-between mb-1">
                      <span>False Positives:</span>
                      <span className="text-red-400">{metrics.error_analysis.false_positives}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>False Negatives:</span>
                      <span className="text-red-400">{metrics.error_analysis.false_negatives}</span>
                    </div>
                  </div>
               </div>
             </div>
          </div>
        </div>

        {/* Feature Importance & Walk-Forward */}
        <div className="col-span-4 flex flex-col gap-6 overflow-y-auto">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container max-h-[500px] overflow-y-auto">
            <div className="border-beam-animation opacity-20" />
            <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2 sticky top-0 bg-[#111114] pb-3">
              <Layers className="w-4 h-4 text-orange-500" /> Top 20 Feature Importance
            </h3>
            <div className="space-y-5">
              {metrics.feature_importance.map((f, i) => (
                <div key={i} className="flex flex-col gap-1.5">
                  <div className="flex justify-between items-center text-[10px] font-bold">
                    <span className="text-zinc-400 truncate" title={f.name}>{f.name}</span>
                    <span className="text-orange-500 font-mono">{f.score.toFixed(1)}</span>
                  </div>
                  <div className="h-1 bg-zinc-900 rounded-full overflow-hidden">
                    <div className="h-full bg-orange-600" style={{ width: `${Math.min(100, f.score)}%` }} />
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-8 text-[10px] text-zinc-600 italic leading-relaxed">
              * Feature weights calculated using SHAP (Shapley Additive Explanations) over the last training window.
            </p>
          </div>

          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
             <div className="border-beam-animation opacity-20" />
             <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2">
               <BarChart3 className="w-4 h-4 text-purple-500" /> Walk-Forward Analysis
             </h3>
             <div className="space-y-4">
               <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-4">
                 <div className="flex justify-between items-center mb-3">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">Training Windows</span>
                   <span className="text-white font-mono text-sm">{metrics.walk_forward_metrics.training_windows}</span>
                 </div>
                 <div className="flex justify-between items-center mb-3">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">Avg OOS Sharpe</span>
                   <span className="text-emerald-400 font-mono text-sm">{metrics.walk_forward_metrics.avg_oos_sharpe.toFixed(2)}</span>
                 </div>
                 <div className="flex justify-between items-center">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">Consistency Score</span>
                   <span className="text-orange-400 font-mono text-sm">{metrics.walk_forward_metrics.consistency_score.toFixed(0)}%</span>
                 </div>
               </div>
               <p className="text-[10px] text-zinc-600 italic">
                 Analysis based on {metrics.walk_forward_metrics.training_windows} rolling windows with out-of-sample validation.
               </p>
             </div>
          </div>

          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
             <div className="border-beam-animation opacity-20" />
             <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2">
               <PieChart className="w-4 h-4 text-blue-500" /> Monte Carlo Sim
             </h3>
             <div className="space-y-4">
               <div className="bg-zinc-900/50 border border-zinc-800 rounded-lg p-4">
                 <div className="flex justify-between items-center mb-3">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">Simulations Run</span>
                   <span className="text-white font-mono text-sm">{metrics.monte_carlo_results.simulations_run.toLocaleString()}</span>
                 </div>
                 <div className="flex justify-between items-center mb-3">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">95% VaR (1d)</span>
                   <span className="text-red-400 font-mono text-sm">₹{metrics.monte_carlo_results.var_95_1d.toFixed(0)}</span>
                 </div>
                 <div className="flex justify-between items-center">
                   <span className="text-[10px] text-zinc-400 font-bold uppercase">Expected Shortfall</span>
                   <span className="text-red-400 font-mono text-sm">₹{metrics.monte_carlo_results.expected_shortfall.toFixed(0)}</span>
                 </div>
               </div>
               <p className="text-[10px] text-zinc-600 italic">
                 Risk metrics based on historical distribution of daily returns with bootstrapping.
               </p>
             </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DeepDiveAnalysis;
