
import React, { useState } from 'react';
import PolygonChart from './PolygonChart';
import TradingViewWidget from './TradingViewWidget';
import { BarChart3, LineChart, Cpu, RefreshCcw, Plus, X } from 'lucide-react';
import { IndicatorConfig } from '../lib/indicators';

interface SmartChartContainerProps {
    ticker: string;
    indicators?: IndicatorConfig[];
    onIndicatorsChange?: (indicators: IndicatorConfig[]) => void;
}

const INDICATOR_OPTIONS: { type: IndicatorConfig['type'], label: string, color: string, params: any }[] = [
    { type: 'SMA', label: 'SMA 20', color: '#3b82f6', params: { period: 20 } },
    { type: 'EMA', label: 'EMA 20', color: '#10b981', params: { period: 20 } },
    { type: 'RSI', label: 'RSI 14', color: '#f59e0b', params: { period: 14 } },
    { type: 'MACD', label: 'MACD (12,26,9)', color: '#8b5cf6', params: { fastPeriod: 12, slowPeriod: 26, signalPeriod: 9 } },
    { type: 'ATR', label: 'ATR 14', color: '#ec4899', params: { period: 14 } },
];

const SmartChartContainer: React.FC<SmartChartContainerProps> = ({ ticker, indicators, onIndicatorsChange }) => {
    const [engine, setEngine] = useState<'tradingview' | 'polygon'>('tradingview');
    const [internalIndicators, setInternalIndicators] = useState<IndicatorConfig[]>([]);
    const [isMenuOpen, setIsMenuOpen] = useState(false);

    const activeIndicators = indicators || internalIndicators;
    const setActiveIndicators = (newInds: IndicatorConfig[]) => {
        if (onIndicatorsChange) {
            onIndicatorsChange(newInds);
        } else {
            setInternalIndicators(newInds);
        }
    };

    const toggleIndicator = (opt: typeof INDICATOR_OPTIONS[0]) => {
        const id = `${opt.type}-${JSON.stringify(opt.params)}`;
        if (activeIndicators.find(i => i.id === id)) {
            setActiveIndicators(activeIndicators.filter(i => i.id !== id));
        } else {
            setActiveIndicators([...activeIndicators, { id, type: opt.type, params: opt.params, color: opt.color }]);
            if (engine !== 'polygon') setEngine('polygon');
        }
    };

    return (
        <div className="w-full h-full relative group">
            {/* Controls Overlay */}
            <div className="absolute top-4 right-4 z-50 flex items-center gap-2">
                {/* Engine Toggle */}
                <div className="flex items-center bg-[#111114]/80 backdrop-blur-md border border-zinc-800 rounded-full p-1 opacity-40 group-hover:opacity-100 transition-all duration-300 shadow-2xl">
                    <button
                        onClick={() => setEngine('tradingview')}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[10px] font-bold uppercase tracking-wider transition-all ${engine === 'tradingview'
                            ? 'bg-blue-600 text-white shadow-lg'
                            : 'text-zinc-500 hover:text-zinc-300'
                            }`}
                    >
                        <LineChart className="w-3 h-3" /> TradingView
                    </button>
                    <button
                        onClick={() => setEngine('polygon')}
                        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-[10px] font-bold uppercase tracking-wider transition-all ${engine === 'polygon'
                            ? 'bg-orange-600 text-white shadow-lg'
                            : 'text-zinc-500 hover:text-zinc-300'
                            }`}
                    >
                        <Cpu className="w-3 h-3" /> Custom
                    </button>
                </div>

                {/* Indicator Menu */}
                <div className="relative">
                    <button
                        onClick={() => setIsMenuOpen(!isMenuOpen)}
                        className="p-2 bg-[#111114]/80 backdrop-blur-md border border-zinc-800 rounded-full text-zinc-400 hover:text-white transition-all shadow-2xl group-hover:opacity-100 opacity-40"
                    >
                        <Plus className={`w-4 h-4 transition-transform ${isMenuOpen ? 'rotate-45' : ''}`} />
                    </button>

                    {isMenuOpen && (
                        <div className="absolute right-0 mt-2 w-48 bg-[#111114]/95 backdrop-blur-xl border border-zinc-800 rounded-xl shadow-2xl p-2 animate-in fade-in slide-in-from-top-2">
                            <h4 className="text-[9px] font-bold text-zinc-500 uppercase px-2 py-1 mb-1">Add Indicators</h4>
                            <div className="space-y-0.5">
                                {INDICATOR_OPTIONS.map((opt) => {
                                    const id = `${opt.type}-${JSON.stringify(opt.params)}`;
                                    const isActive = activeIndicators.some(i => i.id === id);
                                    return (
                                        <button
                                            key={id}
                                            onClick={() => toggleIndicator(opt)}
                                            className={`w-full flex items-center justify-between px-2 py-1.5 rounded-lg text-xs transition-colors ${isActive ? 'bg-blue-600/20 text-blue-400' : 'text-zinc-400 hover:bg-zinc-800 hover:text-white'
                                                }`}
                                        >
                                            <div className="flex items-center gap-2">
                                                <div className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: opt.color }} />
                                                {opt.label}
                                            </div>
                                            {isActive && <X className="w-3 h-3" />}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Active Indicators Pills */}
            <div className="absolute top-16 right-4 z-40 flex flex-wrap justify-end gap-1.5 max-w-[200px]">
                {activeIndicators.map(ind => (
                    <div key={ind.id} className="flex items-center gap-1.5 px-2 py-1 bg-zinc-900/80 border border-zinc-800 rounded-lg text-[9px] font-bold text-zinc-300 backdrop-blur-sm">
                        <div className="w-1 h-1 rounded-full" style={{ backgroundColor: ind.color }} />
                        {ind.type}
                        <button onClick={() => setActiveIndicators(activeIndicators.filter(i => i.id !== ind.id))}>
                            <X className="w-2.5 h-2.5 hover:text-white transition-colors" />
                        </button>
                    </div>
                ))}
            </div>

            {/* Primary Chart View */}
            <div className="w-full h-full">
                {engine === 'tradingview' ? (
                    <TradingViewWidget ticker={ticker} />
                ) : (
                    <PolygonChart ticker={ticker} indicators={activeIndicators} />
                )}
            </div>

            {/* Fallback Hint */}
            {engine === 'tradingview' && (
                <div className="absolute bottom-4 left-4 z-40">
                    <p className="text-[9px] text-zinc-600 font-mono flex items-center gap-1.5">
                        <RefreshCcw className="w-2.5 h-2.5" /> If chart is restricted, toggle to Polygon engine
                    </p>
                </div>
            )}
        </div>
    );
};

export default SmartChartContainer;
