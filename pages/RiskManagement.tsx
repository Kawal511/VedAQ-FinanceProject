
import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Activity, 
  Target, 
  TrendingDown, 
  AlertTriangle, 
  Grid, 
  Save, 
  RotateCcw,
  Zap,
  BarChart3,
  RefreshCw
} from 'lucide-react';
import { cn } from '../lib/utils';
import { riskService, PortfolioMetrics, StressTestResponse, RiskLimit, BreachEvent, CorrelationMatrix } from '../services/riskService';

const SYMBOLS_SHORT = ['REL', 'TCS', 'HDF', 'INF', 'SBIN', 'ITC'];

const STRESS_SCENARIOS = [
  { id: 'market_crash', name: '2008 Housing Crash Equivalent', severity: 0.45 },
  { id: 'flash_crash', name: 'Flash Crash Simulation', severity: 0.15 },
  { id: 'rate_spike', name: 'Interest Rate Spike (+50bps)', severity: 0.25 },
  { id: 'sector_rotation', name: 'Tech Sector Rotation', severity: 0.12 },
];

const RiskManagement: React.FC = () => {
  // State management
  const [metrics, setMetrics] = useState<PortfolioMetrics | null>(null);
  const [stressResults, setStressResults] = useState<StressTestResponse[]>([]);
  const [limits, setLimits] = useState<RiskLimit[]>([]);
  const [breaches, setBreaches] = useState<BreachEvent[]>([]);
  const [correlation, setCorrelation] = useState<CorrelationMatrix | null>(null);
  const [positionExposure, setPositionExposure] = useState<any[]>([]);
  const [sectorExposure, setSectorExposure] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [runningStress, setRunningStress] = useState(false);
  const [savingLimits, setSavingLimits] = useState(false);

  // Fetch all risk data on mount
  useEffect(() => {
    loadAllRiskData();
  }, []);

  const loadAllRiskData = async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch all data in parallel
      const [metricsData, limitsData, breachData, corrData, posData, secData] = await Promise.all([
        riskService.getPortfolioMetrics(),
        riskService.getRiskLimits(),
        riskService.getBreachHistory(10),
        riskService.getCorrelationMatrix(SYMBOLS_SHORT),
        riskService.getPositionExposure(),
        riskService.getSectorExposure()
      ]);

      setMetrics(metricsData);
      setLimits(limitsData);
      setBreaches(breachData);
      setCorrelation(corrData);
      setPositionExposure(posData);
      setSectorExposure(secData);

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load risk data');
      console.error('Error loading risk data:', err);
    } finally {
      setLoading(false);
    }
  };

  const runAllStressTests = async () => {
    setRunningStress(true);
    const results: StressTestResponse[] = [];
    
    try {
      for (const scenario of STRESS_SCENARIOS) {
        const result = await riskService.runStressTest({
          scenario: scenario.id,
          severity: scenario.severity
        });
        results.push(result);
      }
      setStressResults(results);
    } catch (err) {
      console.error('Error running stress tests:', err);
      setError('Failed to run stress tests');
    } finally {
      setRunningStress(false);
    }
  };

  // Run stress tests on component mount
  useEffect(() => {
    if (!loading && stressResults.length === 0) {
      runAllStressTests();
    }
  }, [loading]);

  const handleResetLimits = () => {
    if (confirm('Reset all risk limits to default values?')) {
      loadAllRiskData();
    }
  };

  const handleLimitChange = (limitName: string, newCurrent: number) => {
    // Update local state immediately for responsiveness
    setLimits(limits.map(limit => {
      if (limit.name === limitName) {
        const utilization = newCurrent / limit.limit;
        let status: 'normal' | 'warning' | 'breach' = 'normal';
        if (newCurrent >= limit.limit) status = 'breach';
        else if (utilization >= 0.8) status = 'warning';
        
        return { ...limit, current: newCurrent, utilization, status };
      }
      return limit;
    }));
  };

  const handleSaveConfiguration = async () => {
    setSavingLimits(true);
    try {
      // Save all updated limits to backend
      await Promise.all(
        limits.map(limit => 
          riskService.updateRiskLimit(limit.name, limit.limit)
        )
      );
      alert('Risk configuration saved successfully!');
    } catch (err) {
      alert('Failed to save configuration: ' + (err instanceof Error ? err.message : 'Unknown error'));
    } finally {
      setSavingLimits(false);
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-8 h-8 text-orange-500 animate-spin mx-auto mb-4" />
          <p className="text-zinc-400">Loading risk data...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-3">
            Risk Control Center <span className="text-zinc-600 font-normal">/</span> <span className="text-orange-500 font-mono text-lg">Safeguards</span>
          </h2>
          <p className="text-zinc-500">Monitor and enforce institutional risk boundaries.</p>
        </div>
        <div className="flex items-center gap-2">
           <button 
             onClick={loadAllRiskData}
             className="flex items-center gap-2 px-4 py-2 bg-zinc-900 border border-zinc-800 text-white rounded-lg text-sm font-bold hover:bg-zinc-800 transition-all"
           >
             <RefreshCw className="w-4 h-4" /> Refresh
           </button>
           <button 
             onClick={handleResetLimits}
             className="flex items-center gap-2 px-4 py-2 bg-zinc-900 border border-zinc-800 text-white rounded-lg text-sm font-bold hover:bg-zinc-800 transition-all"
           >
             <RotateCcw className="w-4 h-4" /> Reset Limits
           </button>
           <button 
             onClick={handleSaveConfiguration}
             disabled={savingLimits}
             className="flex items-center gap-2 px-4 py-2 bg-orange-600 text-white rounded-lg text-sm font-bold hover:bg-orange-500 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
           >
             <Save className="w-4 h-4" /> {savingLimits ? 'Saving...' : 'Save Configuration'}
           </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-900/20 border border-red-800 rounded-lg p-4 flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-red-500" />
          <p className="text-red-400 text-sm">{error}</p>
        </div>
      )}

      {/* Top Metrics Row */}
      <div className="grid grid-cols-4 gap-6">
         {[
           { 
             label: '95% VaR (Daily)', 
             value: metrics ? `₹${Math.abs(metrics.var_95).toLocaleString()}` : '--', 
             desc: metrics ? `${((Math.abs(metrics.var_95) / metrics.total_exposure) * 100).toFixed(1)}% of Portfolio` : 'Loading...', 
             status: 'normal' 
           },
           { 
             label: '95% CVaR', 
             value: metrics ? `₹${Math.abs(metrics.cvar_95).toLocaleString()}` : '--', 
             desc: 'Conditional Value at Risk', 
             status: metrics && Math.abs(metrics.cvar_95) > 60000 ? 'warning' : 'normal'
           },
           { 
             label: 'Beta (v NIFTY)', 
             value: metrics ? metrics.beta.toFixed(2) : '--', 
             desc: 'Market Sensitivity', 
             status: 'normal' 
           },
           { 
             label: 'Margin Usage', 
             value: metrics ? `${(metrics.margin_usage * 100).toFixed(1)}%` : '--', 
             desc: metrics ? `Leverage: ${metrics.leverage_ratio.toFixed(2)}x` : 'Current Leverage', 
             status: metrics && metrics.margin_usage > 0.2 ? 'warning' : 'normal'
           },
         ].map((m, i) => (
           <div key={i} className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
             <div className="border-beam-animation opacity-30" />
             <div className="flex justify-between items-start mb-4">
                <span className="text-[10px] font-black text-zinc-500 uppercase tracking-widest">{m.label}</span>
                <Activity className={cn("w-4 h-4", m.status === 'warning' ? "text-orange-500" : "text-zinc-700")} />
             </div>
             <div className="text-2xl font-bold text-white font-mono mb-1">{m.value}</div>
             <div className="text-[10px] text-zinc-600 font-medium uppercase tracking-tight">{m.desc}</div>
           </div>
         ))}
      </div>

      <div className="grid grid-cols-12 gap-6 flex-1 overflow-hidden">
        {/* Left: Stress Testing */}
        <div className="col-span-8 flex flex-col gap-6 overflow-y-auto">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
             <div className="border-beam-animation opacity-20" />
             <div className="flex items-center justify-between mb-6">
               <h3 className="text-xs font-black text-white uppercase tracking-widest flex items-center gap-2">
                 <Zap className="w-4 h-4 text-orange-500" /> Scenario Stress Analysis
               </h3>
               <button
                 onClick={runAllStressTests}
                 disabled={runningStress}
                 className="text-xs px-3 py-1 bg-orange-600/20 text-orange-500 rounded border border-orange-600/30 hover:bg-orange-600/30 transition-colors disabled:opacity-50"
               >
                 {runningStress ? 'Running...' : 'Run Tests'}
               </button>
             </div>
             <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead className="text-[10px] text-zinc-500 font-black uppercase tracking-widest border-b border-zinc-800/50">
                    <tr>
                      <th className="pb-4">Market Scenario</th>
                      <th className="pb-4 text-right">Synthetic Impact</th>
                      <th className="pb-4 text-right">Probability</th>
                      <th className="pb-4 text-right">95% VaR</th>
                    </tr>
                  </thead>
                  <tbody className="text-xs divide-y divide-zinc-900">
                    {stressResults.length > 0 ? stressResults.map((result, i) => {
                      const scenario = STRESS_SCENARIOS.find(s => s.id === result.scenario);
                      return (
                        <tr key={i} className="hover:bg-zinc-800/30 transition-colors">
                          <td className="py-4 text-zinc-300 font-medium">{scenario?.name || result.scenario}</td>
                          <td className={cn(
                            "py-4 text-right font-mono font-bold",
                            result.portfolio_impact < 0 ? "text-red-500" : "text-emerald-500"
                          )}>
                            {(result.portfolio_impact * 100).toFixed(1)}%
                          </td>
                          <td className="py-4 text-right text-zinc-500">
                            {(result.probability * 100).toFixed(0)}%
                          </td>
                          <td className="py-4 text-right text-orange-500 font-mono">
                            {(result.var_95 * 100).toFixed(1)}%
                          </td>
                        </tr>
                      );
                    }) : (
                      STRESS_SCENARIOS.map((s, i) => (
                        <tr key={i} className="hover:bg-zinc-800/30 transition-colors">
                          <td className="py-4 text-zinc-300 font-medium">{s.name}</td>
                          <td className="py-4 text-right font-mono text-zinc-600">--</td>
                          <td className="py-4 text-right text-zinc-600">--</td>
                          <td className="py-4 text-right text-zinc-600">--</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
             </div>
          </div>

          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 flex-1 border-beam-container">
             <div className="border-beam-animation opacity-10" />
             <div className="flex items-center justify-between mb-8">
               <h3 className="text-xs font-black text-white uppercase tracking-widest flex items-center gap-2">
                 <Grid className="w-4 h-4 text-orange-500" /> Asset Correlation Matrix
               </h3>
               <div className="flex gap-2">
                  <div className="flex items-center gap-1.5 text-[8px] font-bold text-zinc-500 uppercase">
                    <div className="w-2 h-2 rounded bg-red-900" /> High (0.8+)
                  </div>
                  <div className="flex items-center gap-1.5 text-[8px] font-bold text-zinc-500 uppercase">
                    <div className="w-2 h-2 rounded bg-zinc-800" /> Low (0.2-)
                  </div>
               </div>
             </div>
             
             {correlation && correlation.symbols.length > 0 ? (
               <div className="grid grid-cols-7 gap-1">
                 <div /> {/* Top Left Corner */}
                 {correlation.symbols.map(s => <div key={s} className="text-[10px] font-black text-zinc-600 text-center">{s}</div>)}
                 {correlation.symbols.map((s1, i) => (
                   <React.Fragment key={s1}>
                     <div className="text-[10px] font-black text-zinc-600 flex items-center">{s1}</div>
                     {correlation.symbols.map((s2, j) => {
                       const corrValue = correlation.matrix[i]?.[j] ?? 0;
                       const intensity = i === j 
                         ? 'bg-orange-600' 
                         : corrValue > 0.7 
                           ? 'bg-red-900/40' 
                           : corrValue > 0.4
                             ? 'bg-zinc-900'
                             : 'bg-zinc-800/50';
                       return (
                         <div 
                           key={s2} 
                           className={cn("aspect-square rounded flex items-center justify-center text-[8px] font-mono transition-all hover:scale-110 cursor-help", intensity)}
                           title={`${s1} x ${s2} Correlation: ${corrValue.toFixed(2)}`}
                         >
                           {corrValue.toFixed(1)}
                         </div>
                       );
                     })}
                   </React.Fragment>
                 ))}
               </div>
             ) : (
               <div className="text-center py-12 text-zinc-600 text-sm">
                 No correlation data available
               </div>
             )}
          </div>

          {/* Position & Sector Exposure */}
          <div className="grid grid-cols-2 gap-6">
            {/* Position Exposure */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
              <div className="border-beam-animation opacity-10" />
              <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2">
                <BarChart3 className="w-4 h-4 text-orange-500" /> Position Exposure
              </h3>
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {positionExposure.length > 0 ? positionExposure.map((pos, i) => (
                  <div key={i} className="p-3 bg-zinc-950 border border-zinc-900 rounded-lg">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-white">{pos.symbol}</span>
                      <span className="text-xs text-orange-500 font-mono">{pos.exposure_pct.toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between text-[10px] text-zinc-500">
                      <span>{pos.sector}</span>
                      <span>₹{pos.value.toLocaleString()}</span>
                    </div>
                    <div className="mt-2 bg-zinc-900 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className="h-full bg-orange-500" 
                        style={{ width: `${Math.min(pos.exposure_pct, 100)}%` }}
                      />
                    </div>
                  </div>
                )) : (
                  <div className="text-center py-8 text-zinc-600 text-sm">
                    No position data available
                  </div>
                )}
              </div>
            </div>

            {/* Sector Exposure */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
              <div className="border-beam-animation opacity-10" />
              <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2">
                <Target className="w-4 h-4 text-orange-500" /> Sector Exposure
              </h3>
              <div className="space-y-3 max-h-64 overflow-y-auto">
                {sectorExposure.length > 0 ? sectorExposure.map((sec, i) => (
                  <div key={i} className="p-3 bg-zinc-950 border border-zinc-900 rounded-lg">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-white">{sec.sector}</span>
                      <span className="text-xs text-emerald-500 font-mono">{sec.exposure_pct.toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between text-[10px] text-zinc-500 mb-2">
                      <span>{sec.position_count} positions</span>
                      <span>₹{sec.total_value.toLocaleString()}</span>
                    </div>
                    <div className="bg-zinc-900 rounded-full h-1.5 overflow-hidden">
                      <div 
                        className={cn(
                          "h-full",
                          sec.exposure_pct > 40 ? "bg-red-500" :
                          sec.exposure_pct > 25 ? "bg-orange-500" :
                          "bg-emerald-500"
                        )}
                        style={{ width: `${Math.min(sec.exposure_pct, 100)}%` }}
                      />
                    </div>
                  </div>
                )) : (
                  <div className="text-center py-8 text-zinc-600 text-sm">
                    No sector data available
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Right: Limits and Breaches */}
        <div className="col-span-4 flex flex-col gap-6 overflow-y-auto">
          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 border-beam-container">
             <div className="border-beam-animation opacity-20" />
             <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6">Hard Limit Configuration</h3>
             <div className="space-y-6">
                {limits.map(l => (
                  <div key={l.name}>
                     <div className="flex justify-between mb-2">
                        <span className="text-[10px] font-bold text-zinc-500 uppercase">{l.name}</span>
                        <div className="flex items-center gap-2">
                          <span className={cn(
                            "text-xs font-mono font-bold",
                            l.status === 'breach' ? 'text-red-500' :
                            l.status === 'warning' ? 'text-orange-500' :
                            'text-emerald-500'
                          )}>
                            {l.current.toFixed(1)}{l.name.includes('Leverage') ? 'x' : '%'}
                          </span>
                          <span className="text-[10px] text-zinc-600">
                            / {l.limit.toFixed(0)}{l.name.includes('Leverage') ? 'x' : '%'}
                          </span>
                        </div>
                     </div>
                     <div className="relative">
                       <input 
                         type="range" 
                         className="w-full accent-orange-600 cursor-pointer" 
                         value={l.current}
                         min={0}
                         max={l.limit * 1.5}
                         step={0.1}
                         onChange={(e) => handleLimitChange(l.name, parseFloat(e.target.value))}
                         title={`Adjust ${l.name} current value`}
                       />
                       <div 
                         className="absolute top-1/2 h-1 bg-red-500/30 pointer-events-none"
                         style={{ 
                           left: `${(l.limit / (l.limit * 1.5)) * 100}%`,
                           width: '2px',
                           transform: 'translateY(-50%)'
                         }}
                       />
                     </div>
                     <div className="flex justify-between mt-1">
                       <span className="text-[8px] text-zinc-700">
                         Utilization: {(l.utilization * 100).toFixed(0)}%
                       </span>
                       <span className={cn(
                         "text-[8px] font-bold uppercase",
                         l.status === 'breach' ? 'text-red-500' :
                         l.status === 'warning' ? 'text-orange-500' :
                         'text-zinc-600'
                       )}>
                         {l.status}
                       </span>
                     </div>
                  </div>
                ))}
             </div>
          </div>

          <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-6 flex-1 border-beam-container">
             <div className="border-beam-animation opacity-10" />
             <h3 className="text-xs font-black text-white uppercase tracking-widest mb-6 flex items-center gap-2">
               <AlertTriangle className="w-4 h-4 text-orange-500" /> Breach History
             </h3>
             <div className="space-y-4">
                {breaches.length > 0 ? breaches.map((b) => (
                  <div key={b.id} className="p-3 bg-zinc-950 border border-zinc-900 rounded-xl">
                     <div className="flex justify-between items-center mb-1">
                        <span className="text-[10px] font-black text-zinc-300">{b.limit_name}</span>
                        <span className="text-red-500 font-bold text-[10px]">
                          {b.current_value > b.limit_value ? '+' : ''}{(b.current_value - b.limit_value).toFixed(1)}
                        </span>
                     </div>
                     <p className="text-[8px] text-zinc-600 mb-2">
                       {new Date(b.timestamp).toLocaleString()}
                     </p>
                     <div className="flex items-center justify-between">
                       <span className="text-[8px] bg-zinc-800 text-zinc-400 px-1.5 py-0.5 rounded font-bold uppercase">
                         {b.action_taken}
                       </span>
                       {b.resolved && (
                         <span className="text-[8px] text-emerald-600 font-bold">✓ Resolved</span>
                       )}
                     </div>
                  </div>
                )) : (
                  <div className="text-center py-8 text-zinc-600 text-sm">
                    No breach events recorded
                  </div>
                )}
             </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RiskManagement;
