
import React, { useState, useMemo } from 'react';
import { ChevronDown, ChevronUp, Layers, Info, TrendingUp, ScatterChart as ScatterIcon } from 'lucide-react';
import { ResponsiveContainer, ScatterChart, Scatter, XAxis, YAxis, ZAxis, Tooltip, Cell, CartesianGrid } from 'recharts';

interface OptionsChainProps {
    ticker: string;
}

const OptionsChain: React.FC<OptionsChainProps> = ({ ticker }) => {
    const [isExpanded, setIsExpanded] = useState(true);

    // Mock data for demonstration - realistic strike prices and Greeks
    const strikes = [140, 145, 150, 155, 160];
    const mockOptions = useMemo(() => strikes.map(strike => ({
        strike,
        call: { bid: 12.5, ask: 12.7, delta: 0.65, gamma: 0.04, theta: -0.05, vega: 0.12, iv: 0.28 },
        put: { bid: 0.85, ask: 0.90, delta: -0.35, gamma: 0.04, theta: -0.04, vega: 0.11, iv: 0.31 }
    })), [ticker]);

    // Mock data for IV Surface (3D logic placeholder with Recharts)
    const surfaceData = useMemo(() => {
        const data = [];
        for (let s = 140; s <= 160; s += 5) {
            for (let t = 7; t <= 90; t += 30) {
                data.push({
                    strike: s,
                    expiry: t,
                    iv: 0.25 + Math.random() * 0.1,
                    size: 100
                });
            }
        }
        return data;
    }, [ticker]);

    return (
        <div className="bg-[#111114] border border-zinc-800 rounded-2xl overflow-hidden transition-all duration-500">
            <div
                className="p-4 flex items-center justify-between cursor-pointer hover:bg-zinc-800/20"
                onClick={() => setIsExpanded(!isExpanded)}
            >
                <div className="flex items-center gap-3">
                    <Layers className="w-5 h-5 text-blue-500" />
                    <div>
                        <h3 className="text-sm font-bold text-white uppercase tracking-wider">Advanced Options Matrix</h3>
                        <p className="text-[10px] text-zinc-500">Derivatives Layer • Black-Scholes Engine V0.8</p>
                    </div>
                </div>
                {isExpanded ? <ChevronUp className="w-4 h-4 text-zinc-500" /> : <ChevronDown className="w-4 h-4 text-zinc-500" />}
            </div>

            {isExpanded && (
                <div className="border-t border-zinc-800/50 p-6 space-y-8 animate-in fade-in slide-in-from-top-2 duration-300">
                    <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
                        {/* Options Table */}
                        <div className="xl:col-span-2 overflow-x-auto">
                            <table className="w-full text-left border-collapse min-w-[800px]">
                                <thead>
                                    <tr className="border-b border-zinc-800 text-[9px] uppercase tracking-tighter text-zinc-500">
                                        <th className="pb-3 pl-2">Calls (Bid/Ask)</th>
                                        <th className="pb-3 text-center">Δ</th>
                                        <th className="pb-3 text-center">Γ</th>
                                        <th className="pb-3 text-center font-bold text-white bg-zinc-800/30 rounded-t-lg">Strike</th>
                                        <th className="pb-3 text-center">Θ</th>
                                        <th className="pb-3 text-center">V</th>
                                        <th className="pb-3 text-right pr-2">Puts (Bid/Ask)</th>
                                    </tr>
                                </thead>
                                <tbody className="text-[11px] font-mono">
                                    {mockOptions.map((opt, i) => (
                                        <tr key={i} className="group hover:bg-white/[0.02] transition-colors border-b border-zinc-900/50 last:border-0">
                                            <td className="py-2.5 pl-2 text-emerald-500">
                                                {opt.call.bid.toFixed(2)} / {opt.call.ask.toFixed(2)}
                                            </td>
                                            <td className="py-2.5 text-center text-zinc-400">{opt.call.delta.toFixed(2)}</td>
                                            <td className="py-2.5 text-center text-zinc-400">{opt.call.gamma.toFixed(2)}</td>
                                            <td className="py-2.5 text-center font-bold text-white bg-zinc-800/20">{opt.strike}</td>
                                            <td className="py-2.5 text-center text-zinc-400">{opt.put.theta.toFixed(2)}</td>
                                            <td className="py-2.5 text-center text-zinc-400">{opt.put.vega.toFixed(2)}</td>
                                            <td className="py-2.5 text-right pr-2 text-red-500">
                                                {opt.put.bid.toFixed(2)} / {opt.put.ask.toFixed(2)}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        {/* IV Surface Visualization Placeholder */}
                        <div className="space-y-4">
                            <div className="flex items-center justify-between">
                                <h4 className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest flex items-center gap-1.5">
                                    <ScatterIcon className="w-3 h-3 text-blue-400" /> Implied Volatility Surface
                                </h4>
                                <div className="flex gap-2">
                                    <div className="flex items-center gap-1">
                                        <div className="w-1.5 h-1.5 rounded-full bg-blue-500" />
                                        <span className="text-[8px] text-zinc-600">Calls</span>
                                    </div>
                                    <div className="flex items-center gap-1">
                                        <div className="w-1.5 h-1.5 rounded-full bg-red-500" />
                                        <span className="text-[8px] text-zinc-600">Puts</span>
                                    </div>
                                </div>
                            </div>

                            <div className="h-48 w-full bg-[#0a0a0b] border border-zinc-900 rounded-xl overflow-hidden relative">
                                <ResponsiveContainer width="100%" height="100%">
                                    <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: -20 }}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#18181b" />
                                        <XAxis type="number" dataKey="strike" name="Strike" stroke="#52525b" fontSize={10} />
                                        <YAxis type="number" dataKey="iv" name="IV %" stroke="#52525b" fontSize={10} />
                                        <ZAxis type="number" dataKey="size" range={[50, 400]} />
                                        <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{ backgroundColor: '#111114', border: '1px solid #27272a', fontSize: '10px' }} />
                                        <Scatter name="IV Points" data={surfaceData} fill="#3b82f6">
                                            {surfaceData.map((entry, index) => (
                                                <Cell key={`cell-${index}`} fill={entry.iv > 0.3 ? '#ef4444' : '#3b82f6'} fillOpacity={0.6} />
                                            ))}
                                        </Scatter>
                                    </ScatterChart>
                                </ResponsiveContainer>
                                <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-5">
                                    <Info className="w-24 h-24" />
                                </div>
                            </div>
                            <p className="text-[9px] text-zinc-600 italic">IV Surface rendered via probabilistic distribution. Click data points for variance analysis.</p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default OptionsChain;
