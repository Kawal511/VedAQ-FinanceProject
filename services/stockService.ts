import { StockSearchResult, StockPrice } from '../types';

const API_BASE_URL = 'http://localhost:8000';

/**
 * Search for stocks matching the query string
 */
export async function searchStocks(query: string): Promise<StockSearchResult[]> {
    try {
        const response = await fetch(`${API_BASE_URL}/api/search?q=${encodeURIComponent(query)}`);
        if (!response.ok) {
            throw new Error(`Search failed: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error('Error searching stocks:', error);
        return [];
    }
}

/**
 * Get current price for a single stock symbol
 */
export async function getStockPrice(symbol: string): Promise<StockPrice | null> {
    try {
        const response = await fetch(`${API_BASE_URL}/api/price?symbol=${encodeURIComponent(symbol)}`);
        if (!response.ok) {
            throw new Error(`Price fetch failed: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        console.error(`Error fetching price for ${symbol}:`, error);
        return null;
    }
}

/**
 * Get current prices for multiple stock symbols
 */
export async function getMultiplePrices(symbols: string[]): Promise<Map<string, StockPrice>> {
    try {
        const symbolsParam = symbols.join(',');
        const response = await fetch(`${API_BASE_URL}/api/prices?symbols=${encodeURIComponent(symbolsParam)}`);
        if (!response.ok) {
            throw new Error(`Prices fetch failed: ${response.statusText}`);
        }
        const data = await response.json();

        // Convert object to Map
        const priceMap = new Map<string, StockPrice>();
        for (const [symbol, priceData] of Object.entries(data)) {
            priceMap.set(symbol, {
                symbol,
                ...(priceData as Omit<StockPrice, 'symbol'>)
            });
        }

        return priceMap;
    } catch (error) {
        console.error('Error fetching multiple prices:', error);
        return new Map();
    }
}
