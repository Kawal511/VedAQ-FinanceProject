
import { useState, useCallback } from 'react';

export interface MarketDataState {
  currentTicker: string;
  currentCompanyName: string;
  dateRange: {
    from: string;
    to: string;
  };
}

export function useMarketData() {
  const [marketState, setMarketState] = useState<MarketDataState>({
    currentTicker: 'AAPL',
    currentCompanyName: 'Apple Inc.',
    dateRange: {
      from: new Date(new Date().setFullYear(new Date().getFullYear() - 1)).toISOString().split('T')[0],
      to: new Date().toISOString().split('T')[0],
    },
  });

  const setTicker = useCallback((ticker: string, companyName: string) => {
    setMarketState(prev => ({
      ...prev,
      currentTicker: ticker,
      currentCompanyName: companyName,
    }));
  }, []);

  const setDateRange = useCallback((from: string, to: string) => {
    setMarketState(prev => ({
      ...prev,
      dateRange: { from, to },
    }));
  }, []);

  return {
    ...marketState,
    setTicker,
    setDateRange,
  };
}
