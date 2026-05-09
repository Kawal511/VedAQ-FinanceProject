import React, { useState, useEffect, useRef } from 'react';
import { Search, Loader2 } from 'lucide-react';
import { marketService } from '../services/marketService';
import { SymbolSearchResult } from '../types';

interface SymbolSelectorProps {
    onSelect: (ticker: string, companyName: string) => void;
}

const SymbolSelector: React.FC<SymbolSelectorProps> = ({ onSelect }) => {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState<SymbolSearchResult[]>([]);
    const [loading, setLoading] = useState(false);
    const [isOpen, setIsOpen] = useState(false);
    const containerRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        };
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    useEffect(() => {
        const timer = setTimeout(async () => {
            if (query.trim()) {
                setLoading(true);
                const searchResults = await marketService.searchSymbols(query);
                setResults(searchResults);
                setLoading(false);
                setIsOpen(true);
            } else {
                setResults([]);
                setIsOpen(false);
            }
        }, 300);

        return () => clearTimeout(timer);
    }, [query]);

    return (
        <div className="relative w-full max-w-md" ref={containerRef}>
            <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                    <Search className="h-5 w-5 text-zinc-500" />
                </div>
                <input
                    type="text"
                    className="block w-full pl-10 pr-3 py-2.5 bg-[#111114] border border-zinc-800 rounded-xl text-white placeholder-zinc-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50 transition-all text-sm"
                    placeholder="Search symbols (e.g. AAPL, TSLA)..."
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    onFocus={() => query.trim() && setIsOpen(true)}
                />
                {loading && (
                    <div className="absolute inset-y-0 right-0 pr-3 flex items-center">
                        <Loader2 className="h-4 w-4 text-zinc-500 animate-spin" />
                    </div>
                )}
            </div>

            {isOpen && results.length > 0 && (
                <div className="absolute z-50 mt-2 w-full bg-[#111114] border border-zinc-800 rounded-xl shadow-2xl overflow-hidden max-h-60 overflow-y-auto">
                    {results.map((result) => (
                        <button
                            key={result.symbol}
                            className="w-full px-4 py-3 text-left hover:bg-zinc-800/50 transition-colors border-b border-zinc-800/50 last:border-0"
                            onClick={() => {
                                onSelect(result.symbol, result.description);
                                setQuery(result.symbol);
                                setIsOpen(false);
                            }}
                        >
                            <div className="flex justify-between items-center">
                                <span className="font-bold text-white font-mono">{result.symbol}</span>
                                <span className="text-[10px] text-zinc-600 uppercase font-bold">{result.type}</span>
                            </div>
                            <div className="text-xs text-zinc-500 truncate">{result.description}</div>
                        </button>
                    ))}
                </div>
            )}
        </div>
    );
};

export default SymbolSelector;
