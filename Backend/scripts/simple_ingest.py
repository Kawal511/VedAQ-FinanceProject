"""
Simple Market Data Ingestion Script
====================================
Direct, simple ingestion without complex OOP overhead.
"""

import yfinance as yf
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"

# All tickers
TICKERS = [
    'AAPL', 'AMZN', 'AXISBANK.NS', 'BAJFINANCE.NS', 'BHARTIARTL.NS',
    'BRK-B', 'GOOGL', 'HD', 'HDFCBANK.NS', 'HINDUNILVR.NS',
    'ICICIBANK.NS', 'INFY.NS', 'ITC.NS', 'JNJ', 'JPM',
    'KOTAKBANK.NS', 'LT.NS', 'MA', 'MARUTI.NS', 'META',
    'MSFT', 'NVDA', 'PG', 'RELIANCE.NS', 'SBIN.NS',
    'TATAMOTORS.NS', 'TCS.NS', 'TSLA', 'UNH', 'V', 'WMT',
    '^GSPC', '^INDIAVIX', '^IXIC', '^NSEBANK', '^NSEI', '^VIX'
]

def ingest_ticker(symbol, engine):
    """Ingest data for a single ticker"""
    try:
        logger.info(f"Fetching {symbol}...")
        
        # Download data from Yahoo Finance (5 years)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5*365)
        
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date, interval='1d')
        
        if df.empty:
            logger.warning(f"  No data for {symbol}")
            return 0
        
        # Prepare dataframe
        df = df.reset_index()
        df['symbol'] = symbol
        df['timeframe'] = '1D'
        
        # Rename columns to match database
        df = df.rename(columns={
            'Date': 'time',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        })
        
        # Add adj_close
        df['adj_close'] = df['close']
        
        # Calculate turnover and vwap
        df['turnover'] = df['volume'] * df['close']
        df['vwap'] = df['close']
        
        # Select columns in correct order
        columns = ['time', 'symbol', 'timeframe', 'open', 'high', 'low', 
                   'close', 'adj_close', 'volume', 'turnover', 'vwap']
        df = df[columns]
        
        # Remove any existing data for this symbol
        with engine.connect() as conn:
            conn.execute(text(f"DELETE FROM market_data_equity WHERE symbol = '{symbol}'"))
            conn.commit()
        
        # Insert into database
        df.to_sql('market_data_equity', engine, if_exists='append', index=False, method='multi')
        
        logger.info(f"  ✓ Inserted {len(df)} rows for {symbol}")
        return len(df)
        
    except Exception as e:
        logger.error(f"  ✗ Error with {symbol}: {str(e)}")
        return 0

def main():
    """Main execution"""
    logger.info("=" * 80)
    logger.info("SIMPLE MARKET DATA INGESTION")
    logger.info("=" * 80)
    
    engine = create_engine(DATABASE_URL)
    
    total_rows = 0
    successful = 0
    
    for symbol in TICKERS:
        rows = ingest_ticker(symbol, engine)
        if rows > 0:
            successful += 1
            total_rows += rows
    
    logger.info("=" * 80)
    logger.info(f"COMPLETE: {successful}/{len(TICKERS)} tickers, {total_rows:,} total rows")
    logger.info("=" * 80)

if __name__ == "__main__":
    main()
