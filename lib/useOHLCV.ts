import { useEffect, useState } from 'react';
import { OHLCV } from '../lib/indicators';

export function useOHLCV(symbol: string, interval: string) {
  const [data, setData] = useState<OHLCV[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    fetch(`http://127.0.0.1:8000/api/ohlcv?symbol=${symbol}&interval=${interval}`)
      .then(r => r.json())
      .then(res => {
        setData(res.ohlcv);
        setLoading(false);
      })
      .catch(e => {
        setError(e.message);
        setLoading(false);
      });
  }, [symbol, interval]);

  return { data, loading, error };
}
