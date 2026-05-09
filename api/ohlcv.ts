// Simple OHLCV API route for Vite dev server (Node.js)
// Fetches real OHLCV data for a symbol and timeframe from a public API (e.g., Binance)
// This is a minimal, production-ready handler for demonstration

import type { ViteDevServer } from 'vite';
// Using native fetch available in Node.js 18+

export function setupOHLCVApi(server: ViteDevServer) {
  server.middlewares.use(async (req, res, next) => {
    const url = req.url || '';

    // Log incoming requests to the proxy for debugging
    if (url.startsWith('/api/proxy')) {
      console.log(`[Proxy] Incoming request: ${url}`);
    }

    // Finnhub Proxy
    if (url.startsWith('/api/proxy/finnhub')) {
      const query = url.split('?')[1] || '';
      const path = url.replace('/api/proxy/finnhub', '').split('?')[0];
      const targetUrl = `https://finnhub.io/api/v1${path}?${query}`;

      try {
        const response = await fetch(targetUrl);
        const text = await response.text();
        try {
          const data = JSON.parse(text);
          res.setHeader('Content-Type', 'application/json');
          res.setHeader('Access-Control-Allow-Origin', '*');
          res.end(JSON.stringify(data));
        } catch (e) {
          // If not JSON, it might be an error page from the provider
          console.error(`[Proxy] Finnhub returned non-JSON: ${text.substring(0, 100)}`);
          res.statusCode = 502;
          res.end(JSON.stringify({ error: 'Upstream returned invalid response', details: text.substring(0, 200) }));
        }
      } catch (e) {
        res.statusCode = 500;
        res.end(JSON.stringify({ error: (e as Error).message }));
      }
      return;
    }

    // Polygon Proxy
    if (url.startsWith('/api/proxy/polygon')) {
      const query = url.split('?')[1] || '';
      const path = url.replace('/api/proxy/polygon', '').split('?')[0];
      const targetUrl = `https://api.polygon.io${path}?${query}`;

      try {
        const response = await fetch(targetUrl);
        const text = await response.text();
        try {
          const data = JSON.parse(text);
          res.setHeader('Content-Type', 'application/json');
          res.setHeader('Access-Control-Allow-Origin', '*');
          res.end(JSON.stringify(data));
        } catch (e) {
          console.error(`[Proxy] Polygon returned non-JSON: ${text.substring(0, 100)}`);
          res.statusCode = 502;
          res.end(JSON.stringify({ error: 'Upstream returned invalid response', details: text.substring(0, 200) }));
        }
      } catch (e) {
        res.statusCode = 500;
        res.end(JSON.stringify({ error: (e as Error).message }));
      }
      return;
    }

    next();
  });

  server.middlewares.use('/api/ohlcv', async (req, res, next) => {
    const url = new URL(req.url || '', 'http://localhost');
    const symbol = url.searchParams.get('symbol') || 'BTCUSDT';
    const interval = url.searchParams.get('interval') || '1h';
    try {
      // Example: Binance Klines endpoint
      const binanceUrl = `https://api.binance.com/api/v3/klines?symbol=${symbol}&interval=${interval}&limit=500`;
      const response = await fetch(binanceUrl);
      if (!response.ok) throw new Error('Failed to fetch data');
      const data = await response.json();
      // Format: [timestamp, open, high, low, close, volume, ...]
      const ohlcv = data.map((d: any[]) => ({
        time: d[0],
        open: parseFloat(d[1]),
        high: parseFloat(d[2]),
        low: parseFloat(d[3]),
        close: parseFloat(d[4]),
        volume: parseFloat(d[5]),
      }));
      res.setHeader('Content-Type', 'application/json');
      res.end(JSON.stringify({ symbol, interval, ohlcv }));
    } catch (e) {
      res.statusCode = 500;
      res.end(JSON.stringify({ error: (e as Error).message }));
    }
  });
}
