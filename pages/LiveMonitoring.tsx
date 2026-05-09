
import React, { useState, useEffect, useRef } from 'react';
import {
  ArrowUpRight,
  ArrowDownRight,
  DollarSign,
  Percent,
  Activity,
  Bell,
  ShieldCheck,
  Zap,
  Search,
  X
} from 'lucide-react';
import { PortfolioPosition, StockSearchResult } from '../types';
import { searchStocks, getMultiplePrices } from '../services/stockService';

const LiveMonitoring: React.FC = () => {
  const [ticker, setTicker] = useState(0);
  
  // Load portfolio from localStorage on mount
  const [portfolio, setPortfolio] = useState<PortfolioPosition[]>(() => {
    const saved = localStorage.getItem('portfolio');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {
        console.error('Failed to parse portfolio from localStorage:', e);
        return [];
      }
    }
    return [];
  });

  // Search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<StockSearchResult[]>([]);
  const [showSearchDropdown, setShowSearchDropdown] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const searchTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Buy modal state
  const [showBuyModal, setShowBuyModal] = useState(false);
  const [selectedStock, setSelectedStock] = useState<StockSearchResult | null>(null);
  const [buyQuantity, setBuyQuantity] = useState<number>(1);

  // Sell modal state
  const [showSellModal, setShowSellModal] = useState(false);
  const [selectedPosition, setSelectedPosition] = useState<PortfolioPosition | null>(null);
  const [sellQuantity, setSellQuantity] = useState<number>(1);

  // Signal feed state
  const [signals, setSignals] = useState<any[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  
  // Ref to track current portfolio symbols for price updates
  const portfolioSymbolsRef = useRef<string>('');

  // Save portfolio to localStorage whenever it changes
  useEffect(() => {
    localStorage.setItem('portfolio', JSON.stringify(portfolio));
  }, [portfolio]);

  // Connect to WebSocket for real-time signals
  useEffect(() => {
    const connectWebSocket = () => {
      const ws = new WebSocket('ws://localhost:8000/ws/signals');
      
      ws.onopen = () => {
        console.log('WebSocket connected to signal feed');
        wsRef.current = ws;
      };
      
      ws.onmessage = (event) => {
        try {
          const signal = JSON.parse(event.data);
          setSignals(prev => [
            {
              type: signal.signal === 'BUY' ? 'AI_MODEL' : signal.signal === 'SELL' ? 'TRADE' : 'SIGNAL',
              text: `${signal.signal} signal for ${signal.symbol} (Confidence: ${(signal.confidence * 100).toFixed(0)}%)`,
              conf: `${(signal.confidence * 100).toFixed(0)}%`,
              time: 'Just now',
              color: signal.signal === 'BUY' ? 'emerald' : signal.signal === 'SELL' ? 'red' : 'blue',
              symbol: signal.symbol,
              timestamp: signal.timestamp
            },
            ...prev.slice(0, 9) // Keep last 10 signals
          ]);
        } catch (error) {
          console.error('Error parsing signal:', error);
        }
      };
      
      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
      
      ws.onclose = () => {
        console.log('WebSocket disconnected, reconnecting...');
        setTimeout(connectWebSocket, 3000);
      };
    };
    
    connectWebSocket();
    
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  // Ticker for UI animation
  useEffect(() => {
    const interval = setInterval(() => {
      setTicker(t => t + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  // Update portfolio prices every 5 seconds
  useEffect(() => {
    if (portfolio.length === 0) {
      portfolioSymbolsRef.current = '';
      return;
    }

    const currentSymbols = portfolio.map(p => p.symbol).sort().join(',');
    
    const updatePrices = async () => {
      const symbols = portfolio.map(p => p.symbol);
      const priceMap = await getMultiplePrices(symbols);

      setPortfolio(prevPortfolio =>
        prevPortfolio.map(position => {
          const priceData = priceMap.get(position.symbol);
          if (priceData) {
            const currentPrice = priceData.price;
            const pnl = (currentPrice - position.avgPrice) * position.quantity;
            const pnlPercent = ((currentPrice - position.avgPrice) / position.avgPrice) * 100;

            return {
              ...position,
              currentPrice,
              pnl,
              pnlPercent
            };
          }
          return position;
        })
      );
    };

    // Update immediately when symbols change
    if (currentSymbols !== portfolioSymbolsRef.current) {
      portfolioSymbolsRef.current = currentSymbols;
      updatePrices();
    }

    // Then update every 5 seconds
    const interval = setInterval(updatePrices, 5000);
    return () => clearInterval(interval);
  }, [portfolio.length]);

  // Debounced search
  useEffect(() => {
    if (searchQuery.trim().length < 2) {
      setSearchResults([]);
      setShowSearchDropdown(false);
      return;
    }

    setIsSearching(true);

    // Clear previous timeout
    if (searchTimeoutRef.current) {
      clearTimeout(searchTimeoutRef.current);
    }

    // Set new timeout
    searchTimeoutRef.current = setTimeout(async () => {
      const results = await searchStocks(searchQuery);
      console.log('Search results:', results);
      setSearchResults(results);
      setShowSearchDropdown(results.length > 0);
      setIsSearching(false);
    }, 300); // 300ms debounce

    return () => {
      if (searchTimeoutRef.current) {
        clearTimeout(searchTimeoutRef.current);
      }
    };
  }, [searchQuery]);

  // Handle buy
  const handleBuyClick = (stock: StockSearchResult) => {
    setSelectedStock(stock);
    setBuyQuantity(1);
    setShowBuyModal(true);
    setShowSearchDropdown(false);
  };

  const handleConfirmBuy = () => {
    if (!selectedStock || buyQuantity <= 0) return;

    setPortfolio(prevPortfolio => {
      const existingPosition = prevPortfolio.find(p => p.symbol === selectedStock.symbol);

      if (existingPosition) {
        // Update existing position
        const totalQuantity = existingPosition.quantity + buyQuantity;
        const totalCost = (existingPosition.avgPrice * existingPosition.quantity) + (selectedStock.price * buyQuantity);
        const newAvgPrice = totalCost / totalQuantity;

        return prevPortfolio.map(p =>
          p.symbol === selectedStock.symbol
            ? {
              ...p,
              quantity: totalQuantity,
              avgPrice: newAvgPrice,
              pnl: (p.currentPrice - newAvgPrice) * totalQuantity,
              pnlPercent: ((p.currentPrice - newAvgPrice) / newAvgPrice) * 100
            }
            : p
        );
      } else {
        // Add new position
        return [...prevPortfolio, {
          symbol: selectedStock.symbol,
          name: selectedStock.name,
          quantity: buyQuantity,
          avgPrice: selectedStock.price,
          currentPrice: selectedStock.price,
          pnl: 0,
          pnlPercent: 0,
          yahooSymbol: selectedStock.yahooSymbol
        }];
      }
    });

    setShowBuyModal(false);
    setSearchQuery('');
    setBuyQuantity(1);
  };

  // Handle sell
  const handleSellClick = (position: PortfolioPosition) => {
    setSelectedPosition(position);
    setSellQuantity(1);
    setShowSellModal(true);
  };

  const handleConfirmSell = () => {
    if (!selectedPosition || sellQuantity <= 0 || sellQuantity > selectedPosition.quantity) return;

    setPortfolio(prevPortfolio => {
      if (sellQuantity === selectedPosition.quantity) {
        // Remove position entirely
        return prevPortfolio.filter(p => p.symbol !== selectedPosition.symbol);
      } else {
        // Reduce quantity
        return prevPortfolio.map(p =>
          p.symbol === selectedPosition.symbol
            ? {
              ...p,
              quantity: p.quantity - sellQuantity,
              pnl: (p.currentPrice - p.avgPrice) * (p.quantity - sellQuantity),
              pnlPercent: ((p.currentPrice - p.avgPrice) / p.avgPrice) * 100
            }
            : p
        );
      }
    });

    setShowSellModal(false);
    setSellQuantity(1);
  };

  // Calculate total portfolio value and P&L
  const totalValue = portfolio.reduce((sum, p) => sum + ((p.currentPrice || p.avgPrice) * p.quantity), 0);
  const totalPnL = portfolio.reduce((sum, p) => sum + (p.pnl || 0), 0);
  const totalPnLPercent = portfolio.length > 0
    ? (totalPnL / portfolio.reduce((sum, p) => sum + (p.avgPrice * p.quantity), 0)) * 100
    : 0;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            Real-time Portfolio <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
          </h2>
          <p className="text-zinc-500">Live position tracking and risk monitoring.</p>
        </div>
        <div className="flex items-center gap-4">
          <div className="px-4 py-2 bg-emerald-500/10 border border-emerald-500/20 rounded-lg">
            <span className="text-xs font-bold text-emerald-500 uppercase tracking-widest">Active Connection</span>
          </div>
        </div>
      </div>

      {/* Search Bar */}
      <div className="relative">
        <div className="bg-[#111114] border border-zinc-800 rounded-xl p-4 border-beam-container">
          <div className="border-beam-animation opacity-20" />
          <div className="relative z-10">
            <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">
              Search & Buy Stocks
            </label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-zinc-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Type stock name or symbol (e.g., RELIANCE, TCS)..."
                className="w-full bg-zinc-900 border border-zinc-700 rounded-lg pl-11 pr-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-blue-500 transition-colors"
              />
              {isSearching && (
                <div className="absolute right-3 top-1/2 -translate-y-1/2">
                  <div className="w-5 h-5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Search Dropdown */}
        {showSearchDropdown && searchResults.length > 0 && (
          <div className="absolute top-full left-0 right-0 mt-2 bg-[#111114] border border-zinc-800 rounded-xl overflow-hidden z-20 shadow-2xl">
            {searchResults.map((stock) => (
              <div
                key={stock.symbol}
                className="flex items-center justify-between p-4 hover:bg-zinc-800/50 transition-colors border-b border-zinc-800/50 last:border-b-0"
              >
                <div className="flex-1">
                  <div className="font-bold text-white text-sm">{stock.symbol}</div>
                  <div className="text-xs text-zinc-400">{stock.name}</div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="text-right">
                    <div className="text-sm font-mono font-bold text-white">₹{stock.price.toFixed(2)}</div>
                  </div>
                  <button
                    onClick={() => handleBuyClick(stock)}
                    className="px-4 py-2 bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold rounded-lg transition-colors"
                  >
                    Buy
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Hero Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Value', value: `₹${totalValue.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, icon: <DollarSign className="text-blue-500" /> },
          { label: 'Daily P&L', value: `${totalPnL >= 0 ? '+' : ''}₹${totalPnL.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`, icon: totalPnL >= 0 ? <ArrowUpRight className="text-emerald-500" /> : <ArrowDownRight className="text-red-500" />, sub: `${totalPnL >= 0 ? '+' : ''}${totalPnLPercent.toFixed(2)}%` },
          { label: 'Margin Used', value: '14.2%', icon: <Percent className="text-indigo-500" />, sub: '₹20,230' },
          { label: 'Risk Score', value: 'Safe', icon: <ShieldCheck className="text-emerald-500" />, sub: 'Beta 0.92' },
        ].map((stat, i) => (
          <div key={i} className="bg-[#111114] border border-zinc-800 rounded-xl p-6 relative overflow-hidden group border-beam-container">
            <div className="border-beam-animation opacity-20" />
            <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
              {React.cloneElement(stat.icon as React.ReactElement<any>, { size: 48 })}
            </div>
            <p className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest mb-1">{stat.label}</p>
            <div className="flex items-baseline gap-2">
              <span className="text-xl font-bold text-white font-mono">{stat.value}</span>
              {stat.sub && <span className="text-xs text-zinc-400">{stat.sub}</span>}
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Positions Table */}
        <div className="lg:col-span-2 bg-[#111114] border border-zinc-800 rounded-xl overflow-hidden flex flex-col border-beam-container">
          <div className="border-beam-animation opacity-40" />
          <div className="px-6 py-4 border-b border-zinc-800 flex items-center justify-between relative z-10">
            <h3 className="text-sm font-semibold text-white">Active Positions</h3>
            <button className="text-xs text-blue-500 hover:text-blue-400 font-medium">Export CSV</button>
          </div>
          <div className="overflow-x-auto relative z-10">
            {portfolio.length === 0 ? (
              <div className="flex items-center justify-center py-16">
                <p className="text-zinc-500 text-sm">No current active positions</p>
              </div>
            ) : (
              <table className="w-full text-left">
                <thead className="bg-zinc-900/50 text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                  <tr>
                    <th className="px-6 py-3">Symbol</th>
                    <th className="px-6 py-3">Quantity</th>
                    <th className="px-6 py-3 text-right">Avg Price</th>
                    <th className="px-6 py-3 text-right">Last Price</th>
                    <th className="px-6 py-3 text-right">P&L (₹)</th>
                    <th className="px-6 py-3 text-right">P&L (%)</th>
                    <th className="px-6 py-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/50">
                  {portfolio.map((pos) => {
                    const currentPrice = pos.currentPrice || pos.avgPrice;
                    const pnl = pos.pnl || 0;
                    const pnlPercent = pos.pnlPercent || 0;
                    return (
                    <tr key={pos.symbol} className="text-xs hover:bg-zinc-800/30 transition-colors">
                      <td className="px-6 py-4 font-bold text-white">{pos.symbol}</td>
                      <td className="px-6 py-4 text-zinc-400 font-mono">{pos.quantity}</td>
                      <td className="px-6 py-4 text-right font-mono text-zinc-400">₹{pos.avgPrice.toFixed(2)}</td>
                      <td className="px-6 py-4 text-right font-mono text-white">₹{currentPrice.toFixed(2)}</td>
                      <td className={`px-6 py-4 text-right font-mono font-bold ${pnl >= 0 ? 'text-emerald-500' : 'text-red-500'}`}>
                        {pnl >= 0 ? '+' : ''}₹{pnl.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                      </td>
                      <td className={`px-6 py-4 text-right font-mono ${pnlPercent >= 0 ? 'text-emerald-500' : 'text-red-500'}`}>
                        {pnlPercent >= 0 ? <ArrowUpRight className="inline w-3 h-3 mr-1" /> : <ArrowDownRight className="inline w-3 h-3 mr-1" />}
                        {Math.abs(pnlPercent).toFixed(2)}%
                      </td>
                      <td className="px-6 py-4 text-right">
                        <button
                          onClick={() => handleSellClick(pos)}
                          className="px-3 py-1 bg-red-500 hover:bg-red-600 text-white text-xs font-bold rounded transition-colors"
                        >
                          Sell
                        </button>
                      </td>
                    </tr>
                  );
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Live Signal Feed */}
        <div className="flex flex-col gap-6">
          <div className="bg-[#111114] border border-zinc-800 rounded-xl flex-1 flex flex-col border-beam-container">
            <div className="border-beam-animation opacity-20" />
            <div className="px-6 py-4 border-b border-zinc-800 flex items-center justify-between relative z-10">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Zap className="w-4 h-4 text-blue-400" /> Signal Feed
              </h3>
              <div className="flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                <span className="text-[10px] text-zinc-500 font-bold uppercase">Live</span>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-4 relative z-10">
              {signals.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-8 text-center">
                  <Zap className="w-8 h-8 text-zinc-600 mb-2" />
                  <p className="text-zinc-500 text-sm">Waiting for live signals...</p>
                  <p className="text-zinc-600 text-xs mt-1">Connecting to AI prediction feed</p>
                </div>
              ) : signals.map((sig, i) => (
                <div key={i} className="bg-zinc-900 border border-zinc-800 p-3 rounded-lg flex gap-3">
                  <div className={`w-1 h-full bg-${sig.color}-500 rounded-full flex-shrink-0`}></div>
                  <div className="flex-1">
                    <div className="flex justify-between items-center mb-1">
                      <span className={`text-[8px] font-bold px-1.5 py-0.5 rounded uppercase bg-${sig.color}-500/10 text-${sig.color}-500`}>
                        {sig.type}
                      </span>
                      <span className="text-[10px] text-zinc-500">{sig.time}</span>
                    </div>
                    <p className="text-xs text-zinc-300 leading-tight mb-1">{sig.text}</p>
                    <div className="flex items-center gap-1">
                      <span className="text-[9px] text-zinc-500 uppercase font-bold">Confidence:</span>
                      <span className="text-[9px] font-mono text-white">{sig.conf}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-5 border-beam-container">
            <div className="border-beam-animation opacity-20" />
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-red-500/10 rounded-lg">
                <Bell className="w-4 h-4 text-red-500" />
              </div>
              <div>
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Urgent Alerts</h4>
                <p className="text-[10px] text-zinc-500">2 priority notifications require attention</p>
              </div>
            </div>
            <button className="w-full py-2 bg-red-500/10 hover:bg-red-500/20 text-red-500 text-xs font-bold rounded-lg transition-colors">
              Review Alerts
            </button>
          </div>
        </div>
      </div>

      {/* Buy Modal */}
      {showBuyModal && selectedStock && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50" onClick={() => setShowBuyModal(false)}>
          <div className="bg-[#111114] border border-zinc-800 rounded-xl p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-bold text-white">Buy {selectedStock.symbol}</h3>
              <button onClick={() => setShowBuyModal(false)} className="text-zinc-500 hover:text-white transition-colors">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Stock</label>
                <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-3">
                  <div className="font-bold text-white">{selectedStock.symbol}</div>
                  <div className="text-xs text-zinc-400">{selectedStock.name}</div>
                </div>
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Price</label>
                <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-3">
                  <div className="font-mono font-bold text-white">₹{selectedStock.price.toFixed(2)}</div>
                </div>
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Quantity</label>
                <input
                  type="number"
                  min="1"
                  value={buyQuantity}
                  onChange={(e) => setBuyQuantity(Math.max(1, parseInt(e.target.value) || 1))}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-4 py-3 text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
                />
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Total to Pay</label>
                <div className="bg-emerald-500/10 border border-emerald-500/20 rounded-lg p-3">
                  <div className="font-mono font-bold text-emerald-500 text-xl">
                    ₹{(selectedStock.price * buyQuantity).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  onClick={() => setShowBuyModal(false)}
                  className="flex-1 px-4 py-3 bg-zinc-800 hover:bg-zinc-700 text-white font-bold rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleConfirmBuy}
                  className="flex-1 px-4 py-3 bg-emerald-500 hover:bg-emerald-600 text-white font-bold rounded-lg transition-colors"
                >
                  Confirm Buy
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Sell Modal */}
      {showSellModal && selectedPosition && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50" onClick={() => setShowSellModal(false)}>
          <div className="bg-[#111114] border border-zinc-800 rounded-xl p-6 w-full max-w-md" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-bold text-white">Sell {selectedPosition.symbol}</h3>
              <button onClick={() => setShowSellModal(false)} className="text-zinc-500 hover:text-white transition-colors">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Stock</label>
                <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-3">
                  <div className="font-bold text-white">{selectedPosition.symbol}</div>
                  <div className="text-xs text-zinc-400">{selectedPosition.name}</div>
                </div>
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Current Price</label>
                <div className="bg-zinc-900 border border-zinc-700 rounded-lg p-3">
                  <div className="font-mono font-bold text-white">₹{selectedPosition.currentPrice.toFixed(2)}</div>
                </div>
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">
                  Quantity (Available: {selectedPosition.quantity})
                </label>
                <input
                  type="number"
                  min="1"
                  max={selectedPosition.quantity}
                  value={sellQuantity}
                  onChange={(e) => setSellQuantity(Math.min(selectedPosition.quantity, Math.max(1, parseInt(e.target.value) || 1)))}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-4 py-3 text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
                />
                {sellQuantity > selectedPosition.quantity && (
                  <p className="text-xs text-red-500 mt-1">Cannot sell more than you own!</p>
                )}
              </div>

              <div>
                <label className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-2 block">Total Worth</label>
                <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3">
                  <div className="font-mono font-bold text-blue-500 text-xl">
                    ₹{(selectedPosition.currentPrice * sellQuantity).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-4">
                <button
                  onClick={() => setShowSellModal(false)}
                  className="flex-1 px-4 py-3 bg-zinc-800 hover:bg-zinc-700 text-white font-bold rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleConfirmSell}
                  disabled={sellQuantity > selectedPosition.quantity}
                  className="flex-1 px-4 py-3 bg-red-500 hover:bg-red-600 text-white font-bold rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Confirm Sell
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default LiveMonitoring;
