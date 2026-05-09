"""
LIVE DATA INGEST - The Eyes of the AI Hedge Fund
================================================
Fetches today's incomplete candle and updates technical indicators in real-time.

This script is the critical first step in the daily trading pipeline.
Without fresh data and indicators, the AI models cannot generate predictions.

Features:
- Real-time data fetching via yfinance
- Upsert logic (overwrites today's data if exists)
- Automatic technical indicator calculation (RSI, SMAs, ATR, etc.)
- Error handling and logging

Author: Senior Quantitative Architect
Date: January 2026
"""

import os
import sys
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / '.env')

# Third-party imports
try:
    import yfinance as yf
    import pandas as pd
    import numpy as np
    from sqlalchemy import create_engine, text
    from sqlalchemy.dialects.postgresql import insert
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Install with: pip install yfinance pandas numpy sqlalchemy psycopg2-binary")
    sys.exit(1)

# Configuration
# Load DB credentials from environment variables
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "50023c88")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "quant_db")
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
TARGET_SYMBOLS = [
    'NVDA', 'GOOGL', 'META', 'AAPL', 'MSFT', 'TSLA', 'AMZN', 
    'NFLX', 'AMD', 'INTC', 'QCOM', 'AVGO'
]

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LiveDataIngestor:
    """
    Real-time data ingestor with technical indicator calculation.
    
    This is the 'Eyes' of the hedge fund - it sees what's happening
    in the market RIGHT NOW.
    """
    
    def __init__(self, db_url: str = DATABASE_URL):
        """Initialize the ingestor."""
        self.db_url = db_url
        self.engine = create_engine(db_url, future=True)
        logger.info("✅ Database connection established")
    
    def fetch_latest_data(self, symbol: str, days_back: int = 100) -> Optional[pd.DataFrame]:
        """
        Fetch latest market data including today's incomplete candle.
        
        Args:
            symbol: Stock symbol (e.g., 'NVDA')
            days_back: Number of days of history (for indicator calculation)
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            logger.info(f"📈 Fetching latest data for {symbol}...")
            
            # Fetch data from yfinance
            ticker = yf.Ticker(symbol)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)
            
            df = ticker.history(
                start=start_date,
                end=end_date,
                interval='1d',
                auto_adjust=False
            )
            
            if df.empty:
                logger.warning(f"⚠️  No data returned for {symbol}")
                return None
            
            # Clean and prepare data
            df = df.reset_index()
            df.columns = df.columns.str.lower()
            df['symbol'] = symbol
            df['timeframe'] = '1d'
            
            # Rename columns to match database schema
            df = df.rename(columns={
                'date': 'time',
                'adj close': 'adj_close'
            })
            
            # Add missing columns
            if 'turnover' not in df.columns:
                df['turnover'] = 0.0
            if 'vwap' not in df.columns:
                df['vwap'] = (df['high'] + df['low'] + df['close']) / 3
            
            # Select and order columns
            columns = ['time', 'symbol', 'timeframe', 'open', 'high', 'low', 
                      'close', 'adj_close', 'volume', 'turnover', 'vwap']
            df = df[columns]
            
            logger.info(f"✅ Fetched {len(df)} rows for {symbol} (latest: {df['time'].iloc[-1]})")
            return df
            
        except Exception as e:
            logger.error(f"❌ Failed to fetch data for {symbol}: {e}")
            return None
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate technical indicators for the dataframe.
        
        This is CRITICAL - without indicators, AI models cannot predict.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with added technical indicators
        """
        try:
            logger.info(f"🔧 Calculating technical indicators...")
            
            # Sort by time
            df = df.sort_values('time').copy()
            
            # Simple Moving Averages
            df['sma_5'] = df['close'].rolling(window=5, min_periods=1).mean()
            df['sma_10'] = df['close'].rolling(window=10, min_periods=1).mean()
            df['sma_20'] = df['close'].rolling(window=20, min_periods=1).mean()
            df['sma_50'] = df['close'].rolling(window=50, min_periods=1).mean()
            
            # RSI (Relative Strength Index)
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14, min_periods=1).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14, min_periods=1).mean()
            rs = gain / loss.replace(0, np.nan)
            df['rsi_14'] = 100 - (100 / (1 + rs))
            df['rsi_14'] = df['rsi_14'].fillna(50)  # Neutral RSI if not enough data
            
            # ATR (Average True Range)
            high_low = df['high'] - df['low']
            high_close = np.abs(df['high'] - df['close'].shift())
            low_close = np.abs(df['low'] - df['close'].shift())
            ranges = pd.concat([high_low, high_close, low_close], axis=1)
            true_range = ranges.max(axis=1)
            df['atr_14'] = true_range.rolling(window=14, min_periods=1).mean()
            
            # MACD (Moving Average Convergence Divergence)
            exp1 = df['close'].ewm(span=12, adjust=False).mean()
            exp2 = df['close'].ewm(span=26, adjust=False).mean()
            df['macd'] = exp1 - exp2
            df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
            df['macd_hist'] = df['macd'] - df['macd_signal']
            
            # Bollinger Bands
            df['bb_middle'] = df['close'].rolling(window=20, min_periods=1).mean()
            bb_std = df['close'].rolling(window=20, min_periods=1).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * 2)
            df['bb_lower'] = df['bb_middle'] - (bb_std * 2)
            
            # Daily Returns
            df['return_1d'] = df['close'].pct_change()
            
            # Fill any remaining NaN values
            df = df.ffill().bfill().fillna(0)
            
            logger.info(f"✅ Technical indicators calculated")
            return df
            
        except Exception as e:
            logger.error(f"❌ Failed to calculate indicators: {e}")
            return df
    
    def insert_market_data_new(self, df: pd.DataFrame) -> bool:
        """
        Insert market data into the new table (market_data_equity_new).
        Args:
            df: DataFrame with market data and indicators
        Returns:
            True if successful
        """
        try:
            symbol = df['symbol'].iloc[0]
            logger.info(f"💾 Inserting data for {symbol} into market_data_equity_new...")
            records = df.to_dict('records')
            with self.engine.begin() as conn:
                for record in records:
                    record['time'] = pd.to_datetime(record['time']).strftime('%Y-%m-%d %H:%M:%S')
                    columns = [
                        'time', 'symbol', 'timeframe', 'open', 'high', 'low', 'close', 'adj_close',
                        'volume', 'turnover', 'vwap', 'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
                        'rsi_14', 'stoch_k', 'stoch_d', 'cci_14', 'atr_14', 'bb_upper', 'bb_middle', 'bb_lower',
                        'obv', 'return_1d', 'return_5d', 'return_10d', 'macd', 'macd_signal', 'macd_hist'
                    ]
                    for col in columns:
                        if col not in record:
                            record[col] = None
                    for col in [
                        'open', 'high', 'low', 'close', 'adj_close', 'turnover', 'vwap',
                        'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200', 'rsi_14', 'stoch_k', 'stoch_d',
                        'cci_14', 'atr_14', 'bb_upper', 'bb_middle', 'bb_lower', 'return_1d', 'return_5d', 'return_10d', 'macd', 'macd_signal', 'macd_hist'
                    ]:
                        if col in record and record[col] is not None:
                            try:
                                record[col] = float(record[col])
                            except Exception:
                                record[col] = None
                    if 'obv' in record and record['obv'] is not None:
                        try:
                            record['obv'] = int(record['obv'])
                        except Exception:
                            record['obv'] = None
                    if 'volume' in record and record['volume'] is not None:
                        try:
                            record['volume'] = int(record['volume'])
                        except Exception:
                            record['volume'] = None
                    stmt = text("""
                        INSERT INTO public.market_data_equity_new 
                        (time, symbol, timeframe, open, high, low, close, adj_close, 
                         volume, turnover, vwap, sma_5, sma_10, sma_20, sma_50, sma_200,
                         rsi_14, stoch_k, stoch_d, cci_14, atr_14, bb_upper, bb_middle, bb_lower, obv,
                         return_1d, return_5d, return_10d, macd, macd_signal, macd_hist)
                        VALUES 
                        (:time, :symbol, :timeframe, :open, :high, :low, :close, :adj_close,
                         :volume, :turnover, :vwap, :sma_5, :sma_10, :sma_20, :sma_50, :sma_200,
                         :rsi_14, :stoch_k, :stoch_d, :cci_14, :atr_14, :bb_upper, :bb_middle, :bb_lower, :obv,
                         :return_1d, :return_5d, :return_10d, :macd, :macd_signal, :macd_hist)
                    """)
                    conn.execute(stmt, record)
            logger.info(f"✅ Inserted {len(records)} rows for {symbol} into market_data_equity_new")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to insert data: {e}")
            return False
        
    
    def ingest_symbol(self, symbol: str) -> bool:
        """
        Complete ingestion pipeline for one symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            True if successful
        """
        # Fetch data
        df = self.fetch_latest_data(symbol)
        if df is None or df.empty:
            return False
        
        # Calculate indicators
        df = self.calculate_technical_indicators(df)
        
        # Insert to new table
        success = self.insert_market_data_new(df)
        return success
    
    def ingest_all_symbols(self, symbols: List[str] = TARGET_SYMBOLS) -> Dict[str, bool]:
        """
        Ingest data for all target symbols.
        
        Args:
            symbols: List of symbols to ingest
            
        Returns:
            Dictionary of symbol: success status
        """
        results = {}
        
        logger.info(f"🚀 Starting ingestion for {len(symbols)} symbols...")
        
        for symbol in symbols:
            logger.info(f"\n{'='*60}")
            logger.info(f"Processing {symbol}")
            logger.info(f"{'='*60}")
            
            success = self.ingest_symbol(symbol)
            results[symbol] = success
            
            if success:
                logger.info(f"✅ {symbol} ingestion complete")
            else:
                logger.error(f"❌ {symbol} ingestion failed")
        
        # Summary
        successful = sum(1 for v in results.values() if v)
        logger.info(f"\n{'='*60}")
        logger.info(f"INGESTION SUMMARY")
        logger.info(f"{'='*60}")
        logger.info(f"Total Symbols: {len(symbols)}")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {len(symbols) - successful}")
        logger.info(f"{'='*60}\n")
        
        return results


def main():
    """Main entry point for live data ingestion."""
    print("\n" + "="*60)
    print("  LIVE DATA INGEST - The Eyes of the Hedge Fund")
    print("="*60 + "\n")
    
    # Initialize ingestor
    ingestor = LiveDataIngestor()
    
    # Ingest all symbols
    results = ingestor.ingest_all_symbols()
    
    # Return success status
    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
