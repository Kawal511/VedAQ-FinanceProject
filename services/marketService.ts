
import { Quote, SymbolSearchResult } from '../types';

const API_BASE_URL = 'http://localhost:8000/api';

export const marketService = {
    async searchSymbols(query: string): Promise<SymbolSearchResult[]> {
        if (!query) return [];
        try {
            const response = await fetch(`${API_BASE_URL}/search?q=${encodeURIComponent(query)}`);
            if (!response.ok) throw new Error('Search failed');
            return await response.json();
        } catch (error) {
            console.error('Error searching symbols:', error);
            return [];
        }
    },

    async getQuote(symbol: string): Promise<Quote | null> {
        try {
            const response = await fetch(`${API_BASE_URL}/quote?symbol=${encodeURIComponent(symbol)}`);
            if (!response.ok) throw new Error('Quote fetch failed');
            return await response.json();
        } catch (error) {
            console.error('Error getting quote:', error);
            return null;
        }
    },

    async getHistory(symbol: string, interval: string = '1h', period: string = '1mo') {
        try {
            const response = await fetch(`${API_BASE_URL}/ohlcv?symbol=${encodeURIComponent(symbol)}&interval=${interval}&period=${period}`);
            if (!response.ok) throw new Error('History fetch failed');
            return await response.json();
        } catch (error) {
            console.error('Error getting history:', error);
            return null;
        }
    }
};
