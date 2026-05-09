
import React, { useState, useEffect, useRef } from 'react';
import { useMarketData } from '../lib/useMarketData';
import { marketService } from '../services/marketService';
import SymbolSelector from '../components/SymbolSelector';
import DateRangePicker from '../components/DateRangePicker';
import SidePanel from '../components/SidePanel';
import OptionsChain from '../components/OptionsChain';
import { Zap, TrendingUp, TrendingDown, Maximize2, Minimize2, PanelRightClose, PanelRight } from 'lucide-react';

declare global {
  interface Window {
    TradingView: any;
    tvWidget: any;
  }
}

import SmartChartContainer from '../components/SmartChartContainer';

const MarketData: React.FC = () => {
  const { currentTicker, currentCompanyName, dateRange, setTicker, setDateRange } = useMarketData();
  const [quote, setQuote] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [isSidePanelOpen, setIsSidePanelOpen] = useState(true);

  useEffect(() => {
    const fetchQuote = async () => {
      setLoading(true);
      const data = await marketService.getQuote(currentTicker);
      setQuote(data);
      setLoading(false);
    };
    fetchQuote();

    // Polling for live quote
    const interval = setInterval(fetchQuote, 15000);
    return () => clearInterval(interval);
  }, [currentTicker]);

  const renderPriceHeader = () => {
    if (loading || !quote || typeof quote.c === 'undefined') return <div className="h-10 w-48 bg-zinc-800 rounded animate-pulse" />;
    const change = quote.d ?? 0;
    const percent = quote.dp ?? 0;
    const isPositive = change >= 0;

    return (
      <div className="flex flex-wrap items-center gap-x-8 gap-y-2">
        <div>
          <p className="text-[10px] text-zinc-500 uppercase tracking-widest font-bold mb-0.5 flex items-center gap-1">
            <Zap className="w-2.5 h-2.5 text-blue-500" /> Market Appraisal
          </p>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white font-mono">${(quote.c ?? 0).toLocaleString()}</span>
            <span className={`text-sm font-medium ${isPositive ? 'text-emerald-500' : 'text-red-500'}`}>
              {isPositive ? '+' : ''}{change.toFixed(2)} ({percent.toFixed(2)}%)
            </span>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="p-6 h-full flex flex-col space-y-6 overflow-y-auto">
      {/* Top Navigation Row */}
      <div className="flex flex-col xl:flex-row xl:items-center justify-between gap-6">
        <div className="space-y-1">
          <div className="flex items-baseline gap-2">
            <h2 className="text-2xl font-bold text-white tracking-tight">{currentTicker}</h2>
            <span className="text-zinc-600 font-light">/</span>
            <span className="text-zinc-500 text-sm font-medium">{currentCompanyName}</span>
          </div>
          <p className="text-xs text-zinc-600 font-mono uppercase tracking-tighter">YFINANCE-DATA-STREAM :: {currentTicker} :: STABLE_FEED</p>
        </div>

        <div className="flex flex-wrap items-center gap-4">
          <SymbolSelector onSelect={(ticker, name) => setTicker(ticker, name)} />
          <DateRangePicker from={dateRange.from} to={dateRange.to} onChange={setDateRange} />
          <button
            onClick={() => setIsSidePanelOpen(!isSidePanelOpen)}
            className="p-2.5 bg-[#111114] border border-zinc-800 rounded-xl hover:bg-zinc-800 transition-colors"
          >
            {isSidePanelOpen ? <PanelRightClose className="w-5 h-5 text-zinc-400" /> : <PanelRight className="w-5 h-5 text-zinc-400" />}
          </button>
        </div>
      </div>

      {/* Main Dashboard Layout */}
      <div className="flex-1 min-h-[900px] flex flex-col lg:flex-row gap-6">
        {/* Left Column: Chart & Options */}
        <div className="flex-1 flex flex-col gap-6 order-2 lg:order-1">
          {/* Main Chart Card */}
          <div className="flex-[2] bg-[#111114] border border-zinc-800 rounded-2xl p-6 flex flex-col shadow-2xl relative min-h-[600px]">
            <div className="flex items-center justify-between mb-8">
              {renderPriceHeader()}
              <div className="flex gap-2">
                <button className="p-2 hover:bg-zinc-800 rounded-lg transition-colors"><Maximize2 className="w-4 h-4 text-zinc-500" /></button>
              </div>
            </div>
            <div className="flex-1 w-full rounded-xl overflow-hidden bg-[#0a0a0b]">
              <SmartChartContainer ticker={currentTicker} />
            </div>
          </div>

          {/* Options Chain (Bottom Module) */}
          <OptionsChain ticker={currentTicker} />
        </div>

        {/* Right Column: Side Panel Executions */}
        {isSidePanelOpen && (
          <div className="w-full lg:w-80 space-y-6 order-1 lg:order-2 animate-in slide-in-from-right-4 duration-500">
            <SidePanel quote={quote} ohlcv={null} loading={loading} />
          </div>
        )}
      </div>
    </div>
  );
};

export default MarketData;
