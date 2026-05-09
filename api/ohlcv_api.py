
from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/ohlcv")
def get_ohlcv(symbol: str = Query("BTC-USD"), interval: str = Query("1h"), period: str = Query("1mo")):
    """
    Fetches historical OHLCV data from yfinance.
    Intervals: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo
    Periods: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
    """
    try:
        # yfinance often uses -USD for crypto
        clean_symbol = symbol.replace("USDT", "-USD")
        ticker = yf.Ticker(clean_symbol)
        df = ticker.history(period=period, interval=interval)
        
        if df.empty:
            raise HTTPException(status_code=404, detail="No data found for this symbol/interval.")

        # Convert to candlestick format
        # [timestamp, open, high, low, close, volume]
        ohlcv = []
        for index, row in df.iterrows():
            ohlcv.append({
                "time": int(index.timestamp() * 1000),
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": float(row["Volume"]),
            })
            
        return {"symbol": symbol, "interval": interval, "ohlcv": ohlcv}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/quote")
def get_quote(symbol: str = Query(...)):
    """
    Fetches current market quote/info from yfinance.
    """
    try:
        clean_symbol = symbol.replace("USDT", "-USD")
        ticker = yf.Ticker(clean_symbol)
        info = ticker.fast_info
        
        # Mapping to match the Quote interface used in frontend
        return {
            "c": float(info.last_price),
            "d": float(info.last_price - info.previous_close),
            "dp": float((info.last_price - info.previous_close) / info.previous_close * 100) if info.previous_close else 0,
            "h": float(info.day_high),
            "l": float(info.day_low),
            "o": float(info.open),
            "pc": float(info.previous_close)
        }
    except Exception as e:
        # Fallback for limited info
        try:
             ticker = yf.Ticker(symbol)
             # More expensive call
             data = ticker.info 
             return {
                "c": data.get("currentPrice", data.get("regularMarketPrice")),
                "d": data.get("regularMarketChange"),
                "dp": data.get("regularMarketChangePercent"),
                "h": data.get("dayHigh"),
                "l": data.get("dayLow"),
                "o": data.get("regularMarketOpen"),
                "pc": data.get("regularMarketPreviousClose")
             }
        except:
             raise HTTPException(status_code=500, detail=str(e))

import requests

@app.get("/api/search")
def search_symbols(q: str = Query(...)):
    """
    Real-time search recommendations using Yahoo Finance autocomplete API.
    """
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={q}&quotesCount=10&newsCount=0"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        data = response.json()
        
        results = []
        for quote in data.get('quotes', []):
            results.append({
                "symbol": quote.get('symbol'),
                "displaySymbol": quote.get('symbol'),
                "description": quote.get('longname', quote.get('shortname', 'No Description')),
                "type": quote.get('quoteType', 'Asset')
            })
        return results
    except Exception as e:
        print(f"Search error: {e}")
        return []

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
