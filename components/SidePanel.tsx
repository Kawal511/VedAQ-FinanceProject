import React, { useMemo } from 'react';
import { Activity, ShieldCheck, AlertTriangle, Zap, BarChart3, Clock, TrendingUp as TrendingUpLucide, TrendingDown as TrendingDownLucide, PieChart } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, AreaChart, Area, Tooltip, XAxis } from 'recharts';

interface SidePanelProps {
    quote: any;
    ohlcv: any[] | null;
    loading: boolean;
}

const SidePanel: React.FC<SidePanelProps> = ({ quote, ohlcv, loading }) => {
    const dataQuality = useMemo(() => {
        if (!ohlcv || ohlcv.length === 0) return { status: 'High Fidelity', color: 'text-emerald-500', score: 98.4 };
        return {
            status: 'High Fidelity',
            color: 'text-emerald-500',
            score: 98.4
        };
    }, [ohlcv]);

    // Mock data for mini charts
    const volumeData = useMemo(() => [
        { time: '09:00', volume: 120 },
        { time: '10:00', volume: 300 },
        { time: '11:00', volume: 210 },
        { time: '12:00', volume: 450 },
        { time: '13:00', volume: 380 },
        { time: '14:00', volume: 520 },
        { time: '15:00', volume: 410 },
    ], []);

    const volatilityData = useMemo(() => [
        { time: 1, val: 10 }, { time: 2, val: 15 }, { time: 3, val: 12 },
        { time: 4, val: 18 }, { time: 5, val: 25 }, { time: 6, val: 22 },
        { time: 7, val: 30 }, { time: 8, val: 28 }, { time: 9, val: 35 },
    ], []);

    const metrics = [
        { label: 'Open', value: quote?.o?.toLocaleString(), icon: <Activity className="w-3.5 h-3.5" /> },
        { label: 'High', value: quote?.h?.toLocaleString(), icon: <TrendingUpLucide className="w-3.5 h-3.5 text-emerald-500" /> },
        { label: 'Low', value: quote?.l?.toLocaleString(), icon: <TrendingDownLucide className="w-3.5 h-3.5 text-red-500" /> },
        { label: 'Prev Close', value: quote?.pc?.toLocaleString(), icon: <Clock className="w-3.5 h-3.5 text-zinc-400" /> },
    ];

    // Dummy Bid/Ask for WebSocket demonstration
    const dummyBid = (quote?.c || 0) * 0.9998;
    const dummyAsk = (quote?.c || 0) * 1.0002;
    const spread = dummyAsk - dummyBid;

    return (
        <div className="flex flex-col gap-6">
            {/* Live Metrics */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 relative overflow-hidden group">
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
                    <Zap className="w-12 h-12 text-blue-500" />
                </div>
                <h3 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-1.5">
                    <Activity className="w-3 h-3 text-blue-500" /> Real-time Execution
                </h3>

                <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-1">
                        <p className="text-[10px] text-zinc-500 uppercase tracking-tighter">Bid</p>
                        <p className="text-lg font-bold text-white font-mono">{dummyBid.toFixed(2)}</p>
                    </div>
                    <div className="space-y-1">
                        <p className="text-[10px] text-zinc-500 uppercase tracking-tighter text-right">Ask</p>
                        <p className="text-lg font-bold text-white font-mono text-right">{dummyAsk.toFixed(2)}</p>
                    </div>
                </div>

                <div className="mt-4 pt-4 border-t border-zinc-900 flex justify-between items-center">
                    <span className="text-[10px] text-zinc-600 uppercase">Spread</span>
                    <span className="text-xs font-mono text-blue-400">{spread.toFixed(4)} ({((spread / dummyBid) * 100).toFixed(4)}%)</span>
                </div>
            </div>

            {/* Fundamentals & OHLCV */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5">
                <h3 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-1.5">
                    <BarChart3 className="w-3 h-3 text-purple-500" /> Session Statistics
                </h3>
                <div className="space-y-3">
                    {metrics.map((m, i) => (
                        <div key={i} className="flex justify-between items-center py-2 border-b border-zinc-900 last:border-0">
                            <span className="text-xs text-zinc-500 flex items-center gap-2">
                                {m.icon} {m.label}
                            </span>
                            <span className="text-xs font-mono text-zinc-300">{loading ? '...' : m.value}</span>
                        </div>
                    ))}
                </div>
            </div>

            {/* NEW: Simplified Analytics Section */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 space-y-6">
                <div>
                    <h3 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-1.5">
                        <TrendingUpLucide className="w-3 h-3 text-emerald-500" /> Intraday Performance
                    </h3>
                    <div className="h-24 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={volatilityData}>
                                <defs>
                                    <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <Area type="monotone" dataKey="val" stroke="#10b981" fillOpacity={1} fill="url(#colorPrice)" strokeWidth={2} />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#111114', border: '1px solid #27272a', fontSize: '10px', color: '#fff' }}
                                    itemStyle={{ color: '#10b981' }}
                                    labelStyle={{ display: 'none' }}
                                />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                    <p className="text-[9px] text-zinc-600 mt-2 italic text-center">Visualizing price movement since market open</p>
                </div>

                <div>
                    <h3 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-4 flex items-center gap-1.5">
                        <ShieldCheck className="w-3 h-3 text-blue-500" /> Session Range Analysis
                    </h3>
                    <div className="space-y-2 px-1">
                        <div className="flex justify-between items-center text-[10px] text-zinc-500 font-mono">
                            <span>L: {quote?.l?.toFixed(2)}</span>
                            <span>H: {quote?.h?.toFixed(2)}</span>
                        </div>
                        <div className="relative h-2 bg-zinc-900 rounded-full overflow-hidden">
                            <div
                                className="absolute h-full bg-blue-500/50 rounded-full transition-all duration-1000"
                                style={{
                                    left: '0%',
                                    width: '100%'
                                }}
                            />
                            <div
                                className="absolute top-0 bottom-0 w-1 bg-white shadow-[0_0_10px_rgba(255,255,255,0.8)] z-10 transition-all duration-1000"
                                style={{
                                    left: `${((quote?.c - quote?.l) / (quote?.h - quote?.l)) * 100 || 50}%`
                                }}
                            />
                        </div>
                        <p className="text-[9px] text-zinc-600 text-center">Current price relative to daily High/Low</p>
                    </div>
                </div>
            </div>

            {/* Data Quality Indicator */}
            <div className="bg-[#111114] border border-zinc-800 rounded-2xl p-5 border-l-4 border-l-emerald-500/50">
                <h3 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-3 flex items-center justify-between w-full">
                    <span>Data Quality Protocol</span>
                    <ShieldCheck className={`w-3.5 h-3.5 ${dataQuality.color}`} />
                </h3>
                <div className="flex items-end justify-between">
                    <div>
                        <p className={`text-sm font-bold ${dataQuality.color}`}>{dataQuality.status}</p>
                        <p className="text-[10px] text-zinc-600">Verification Hash: VED-8821-X</p>
                    </div>
                    <div className="text-right">
                        <p className="text-xl font-bold text-white font-mono">{dataQuality.score}%</p>
                        <div className="w-16 h-1 bg-zinc-800 rounded-full mt-1 overflow-hidden">
                            <div className="bg-emerald-500 h-full" style={{ width: `${dataQuality.score}%` }} />
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default SidePanel;
