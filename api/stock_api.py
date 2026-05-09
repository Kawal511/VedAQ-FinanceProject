from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
from typing import List, Dict
import logging

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Comprehensive stock list - Indian and US stocks/indices
STOCKS = {
    # Indian Indices
    "NSEI": {"name": "NIFTY 50", "symbol": "^NSEI"},
    "NSEBANK": {"name": "NIFTY Bank", "symbol": "^NSEBANK"},
    "INDIAVIX": {"name": "India VIX", "symbol": "^INDIAVIX"},
    
    # Indian Stocks
    "RELIANCE": {"name": "Reliance Industries", "symbol": "RELIANCE.NS"},
    "TCS": {"name": "Tata Consultancy Services", "symbol": "TCS.NS"},
    "INFY": {"name": "Infosys", "symbol": "INFY.NS"},
    "HDFCBANK": {"name": "HDFC Bank", "symbol": "HDFCBANK.NS"},
    "ICICIBANK": {"name": "ICICI Bank", "symbol": "ICICIBANK.NS"},
    "ITC": {"name": "ITC Limited", "symbol": "ITC.NS"},
    "SBIN": {"name": "State Bank of India", "symbol": "SBIN.NS"},
    "KOTAKBANK": {"name": "Kotak Mahindra Bank", "symbol": "KOTAKBANK.NS"},
    "LT": {"name": "Larsen & Toubro", "symbol": "LT.NS"},
    "AXISBANK": {"name": "Axis Bank", "symbol": "AXISBANK.NS"},
    "HINDUNILVR": {"name": "Hindustan Unilever", "symbol": "HINDUNILVR.NS"},
    "BHARTIARTL": {"name": "Bharti Airtel", "symbol": "BHARTIARTL.NS"},
    "BAJFINANCE": {"name": "Bajaj Finance", "symbol": "BAJFINANCE.NS"},
    "MARUTI": {"name": "Maruti Suzuki", "symbol": "MARUTI.NS"},
    "TATAMOTORS": {"name": "Tata Motors", "symbol": "TATAMOTORS.NS"},
    
    # US Indices
    "GSPC": {"name": "S&P 500", "symbol": "^GSPC"},
    "IXIC": {"name": "NASDAQ Composite", "symbol": "^IXIC"},
    "VIX": {"name": "CBOE Volatility Index", "symbol": "^VIX"},
    
    # US Stocks
    "AAPL": {"name": "Apple Inc.", "symbol": "AAPL"},
    "MSFT": {"name": "Microsoft Corp", "symbol": "MSFT"},
    "GOOGL": {"name": "Alphabet Inc.", "symbol": "GOOGL"},
    "AMZN": {"name": "Amazon.com", "symbol": "AMZN"},
    "NVDA": {"name": "NVIDIA Corp", "symbol": "NVDA"},
    "META": {"name": "Meta Platforms", "symbol": "META"},
    "TSLA": {"name": "Tesla Inc.", "symbol": "TSLA"},
    "BRK-B": {"name": "Berkshire Hathaway B", "symbol": "BRK-B"},
    "JPM": {"name": "JPMorgan Chase", "symbol": "JPM"},
    "V": {"name": "Visa Inc.", "symbol": "V"},
    "JNJ": {"name": "Johnson & Johnson", "symbol": "JNJ"},
    "WMT": {"name": "Walmart Inc.", "symbol": "WMT"},
    "MA": {"name": "Mastercard Inc.", "symbol": "MA"},
    "PG": {"name": "Procter & Gamble", "symbol": "PG"},
    "UNH": {"name": "UnitedHealth Group", "symbol": "UNH"},
    "HD": {"name": "Home Depot", "symbol": "HD"},
}


@app.get("/api/search")
def search_stocks(query: str = Query(..., min_length=1)):
    """
    Search for stocks matching the query string.
    Returns a list of matching stocks with their current prices.
    """
    try:
        query_upper = query.upper()
        results = []
        
        # Search in our predefined stocks (Indian and US)
        for ticker, info in STOCKS.items():
            if query_upper in ticker or query_upper in info["name"].upper():
                try:
                    stock = yf.Ticker(info["symbol"])
                    stock_info = stock.info
                    current_price = stock_info.get("currentPrice") or stock_info.get("regularMarketPrice", 0)
                    
                    results.append({
                        "symbol": ticker,
                        "name": info["name"],
                        "price": round(current_price, 2) if current_price else 0,
                        "yahooSymbol": info["symbol"]
                    })
                except Exception as e:
                    logger.warning(f"Error fetching data for {ticker}: {str(e)}")
                    # Still include the stock but with 0 price
                    results.append({
                        "symbol": ticker,
                        "name": info["name"],
                        "price": 0,
                        "yahooSymbol": info["symbol"]
                    })
        
        # Limit to top 5 results
        return results[:5]
    
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/price")
def get_stock_price(symbol: str = Query(...)):
    """
    Get the current price for a specific stock symbol.
    """
    try:
        # Check if it's one of our known stocks
        yahoo_symbol = symbol
        if symbol in STOCKS:
            yahoo_symbol = STOCKS[symbol]["symbol"]
        elif not symbol.endswith(".NS"):
            yahoo_symbol = f"{symbol}.NS"
        
        stock = yf.Ticker(yahoo_symbol)
        stock_info = stock.info
        
        current_price = stock_info.get("currentPrice") or stock_info.get("regularMarketPrice", 0)
        previous_close = stock_info.get("previousClose", current_price)
        
        change = current_price - previous_close
        change_percent = (change / previous_close * 100) if previous_close else 0
        
        return {
            "symbol": symbol,
            "price": round(current_price, 2) if current_price else 0,
            "change": round(change, 2),
            "changePercent": round(change_percent, 2)
        }
    
    except Exception as e:
        logger.error(f"Price fetch error for {symbol}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/prices")
def get_multiple_prices(symbols: str = Query(...)):
    """
    Get current prices for multiple stock symbols.
    Symbols should be comma-separated.
    """
    try:
        symbol_list = [s.strip() for s in symbols.split(",")]
        results = {}
        
        for symbol in symbol_list:
            try:
                # Check if it's one of our known stocks
                yahoo_symbol = symbol
                if symbol in STOCKS:
                    yahoo_symbol = STOCKS[symbol]["symbol"]
                elif not symbol.endswith(".NS"):
                    yahoo_symbol = f"{symbol}.NS"
                
                stock = yf.Ticker(yahoo_symbol)
                stock_info = stock.info
                
                current_price = stock_info.get("currentPrice") or stock_info.get("regularMarketPrice", 0)
                previous_close = stock_info.get("previousClose", current_price)
                
                change = current_price - previous_close
                change_percent = (change / previous_close * 100) if previous_close else 0
                
                results[symbol] = {
                    "price": round(current_price, 2) if current_price else 0,
                    "change": round(change, 2),
                    "changePercent": round(change_percent, 2)
                }
            except Exception as e:
                logger.warning(f"Error fetching price for {symbol}: {str(e)}")
                results[symbol] = {
                    "price": 0,
                    "change": 0,
                    "changePercent": 0
                }
        
        return results
    
    except Exception as e:
        logger.error(f"Multiple prices fetch error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
