"""
================================================================================
DATA INGESTION MODULE
================================================================================
Unified data ingestion for historical market data from Yahoo Finance.

This module consolidates:
- ingest_equity_data.py (original ticker ingestion)
- ingest_missing_tickers.py (additional tickers)

Features:
- OOP design with DataIngester class
- Automatic ticker registry management
- Incremental updates (skip existing data)
- Robust error handling and validation

Author: Lead Software Architect
Date: January 2026
================================================================================
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from pathlib import Path

import pandas as pd
import numpy as np
import yfinance as yf
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

# Import from core module
import sys
sys.path.insert(0, str(Path(__file__).parent))
from core import (
    Config,
    DatabaseManager,
    setup_logger,
    LoggerMixin,
    OHLCVValidator,
    DataIngestionError,
    SymbolNotFoundError,
    DataFetchError
)


# ============================================================================
# TICKER REGISTRY - All supported tickers in one place
# ============================================================================

@dataclass
class TickerMetadata:
    """Metadata for a single ticker."""
    symbol: str
    company_name: str
    instrument_type: str  # 'EQUITY', 'INDEX'
    region: str           # 'IN', 'US'
    exchange: str         # 'NSE', 'NASDAQ', etc.
    currency: str         # 'INR', 'USD'
    sector: Optional[str] = None
    lot_size: int = 1
    is_active: bool = True
    parent_index: Optional[str] = None


class TickerRegistry:
    """
    Central registry of all supported tickers.
    Combines all ticker definitions from legacy scripts.
    """
    
    # Indian Indices
    INDIAN_INDICES: List[TickerMetadata] = [
        TickerMetadata("^NSEI", "NIFTY 50", "INDEX", "IN", "NSE", "INR"),
        TickerMetadata("^NSEBANK", "NIFTY Bank", "INDEX", "IN", "NSE", "INR"),
        TickerMetadata("^INDIAVIX", "India VIX", "INDEX", "IN", "NSE", "INR"),
    ]
    
    # US Indices
    US_INDICES: List[TickerMetadata] = [
        TickerMetadata("^GSPC", "S&P 500", "INDEX", "US", "SNP", "USD"),
        TickerMetadata("^IXIC", "NASDAQ Composite", "INDEX", "US", "NASDAQ", "USD"),
        TickerMetadata("^VIX", "CBOE Volatility Index", "INDEX", "US", "CBOE", "USD"),
    ]
    
    # Indian Equities
    INDIAN_EQUITIES: List[TickerMetadata] = [
        TickerMetadata("RELIANCE.NS", "Reliance Industries", "EQUITY", "IN", "NSE", "INR", "Energy", parent_index="^NSEI"),
        TickerMetadata("TCS.NS", "Tata Consultancy Services", "EQUITY", "IN", "NSE", "INR", "Technology", parent_index="^NSEI"),
        TickerMetadata("INFY.NS", "Infosys", "EQUITY", "IN", "NSE", "INR", "Technology", parent_index="^NSEI"),
        TickerMetadata("HDFCBANK.NS", "HDFC Bank", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("ICICIBANK.NS", "ICICI Bank", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("ITC.NS", "ITC Limited", "EQUITY", "IN", "NSE", "INR", "Consumer Goods", parent_index="^NSEI"),
        TickerMetadata("SBIN.NS", "State Bank of India", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("KOTAKBANK.NS", "Kotak Mahindra Bank", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("LT.NS", "Larsen & Toubro", "EQUITY", "IN", "NSE", "INR", "Industrials", parent_index="^NSEI"),
        TickerMetadata("AXISBANK.NS", "Axis Bank", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("HINDUNILVR.NS", "Hindustan Unilever", "EQUITY", "IN", "NSE", "INR", "Consumer Goods", parent_index="^NSEI"),
        TickerMetadata("BHARTIARTL.NS", "Bharti Airtel", "EQUITY", "IN", "NSE", "INR", "Telecommunications", parent_index="^NSEI"),
        TickerMetadata("BAJFINANCE.NS", "Bajaj Finance", "EQUITY", "IN", "NSE", "INR", "Financial Services", parent_index="^NSEI"),
        TickerMetadata("MARUTI.NS", "Maruti Suzuki", "EQUITY", "IN", "NSE", "INR", "Automobile", parent_index="^NSEI"),
        TickerMetadata("TATAMOTORS.NS", "Tata Motors", "EQUITY", "IN", "NSE", "INR", "Automobile", parent_index="^NSEI"),
    ]
    
    # US Equities
    US_EQUITIES: List[TickerMetadata] = [
        TickerMetadata("AAPL", "Apple Inc.", "EQUITY", "US", "NASDAQ", "USD", "Technology", parent_index="^GSPC"),
        TickerMetadata("MSFT", "Microsoft Corp", "EQUITY", "US", "NASDAQ", "USD", "Technology", parent_index="^GSPC"),
        TickerMetadata("GOOGL", "Alphabet Inc.", "EQUITY", "US", "NASDAQ", "USD", "Technology", parent_index="^GSPC"),
        TickerMetadata("AMZN", "Amazon.com", "EQUITY", "US", "NASDAQ", "USD", "Consumer Discretionary", parent_index="^GSPC"),
        TickerMetadata("NVDA", "NVIDIA Corp", "EQUITY", "US", "NASDAQ", "USD", "Technology", parent_index="^GSPC"),
        TickerMetadata("META", "Meta Platforms", "EQUITY", "US", "NASDAQ", "USD", "Technology", parent_index="^GSPC"),
        TickerMetadata("TSLA", "Tesla Inc.", "EQUITY", "US", "NASDAQ", "USD", "Automobile", parent_index="^GSPC"),
        TickerMetadata("BRK-B", "Berkshire Hathaway B", "EQUITY", "US", "NYSE", "USD", "Financial Services", parent_index="^GSPC"),
        TickerMetadata("JPM", "JPMorgan Chase", "EQUITY", "US", "NYSE", "USD", "Financial Services", parent_index="^GSPC"),
        TickerMetadata("V", "Visa Inc.", "EQUITY", "US", "NYSE", "USD", "Financial Services", parent_index="^GSPC"),
        TickerMetadata("JNJ", "Johnson & Johnson", "EQUITY", "US", "NYSE", "USD", "Healthcare", parent_index="^GSPC"),
        TickerMetadata("WMT", "Walmart Inc.", "EQUITY", "US", "NYSE", "USD", "Consumer Staples", parent_index="^GSPC"),
        TickerMetadata("MA", "Mastercard Inc.", "EQUITY", "US", "NYSE", "USD", "Financial Services", parent_index="^GSPC"),
        TickerMetadata("PG", "Procter & Gamble", "EQUITY", "US", "NYSE", "USD", "Consumer Staples", parent_index="^GSPC"),
        TickerMetadata("UNH", "UnitedHealth Group", "EQUITY", "US", "NYSE", "USD", "Healthcare", parent_index="^GSPC"),
        TickerMetadata("HD", "Home Depot", "EQUITY", "US", "NYSE", "USD", "Consumer Discretionary", parent_index="^GSPC"),
    ]
    
    @classmethod
    def get_all_tickers(cls) -> List[TickerMetadata]:
        """Get all registered tickers."""
        return (
            cls.INDIAN_INDICES + 
            cls.US_INDICES + 
            cls.INDIAN_EQUITIES + 
            cls.US_EQUITIES
        )
    
    @classmethod
    def get_by_region(cls, region: str) -> List[TickerMetadata]:
        """Get tickers filtered by region ('IN' or 'US')."""
        return [t for t in cls.get_all_tickers() if t.region == region]
    
    @classmethod
    def get_by_type(cls, instrument_type: str) -> List[TickerMetadata]:
        """Get tickers filtered by type ('EQUITY' or 'INDEX')."""
        return [t for t in cls.get_all_tickers() if t.instrument_type == instrument_type]
    
    @classmethod
    def get_symbols(cls) -> List[str]:
        """Get list of all ticker symbols."""
        return [t.symbol for t in cls.get_all_tickers()]


# ============================================================================
# DATA FETCHER - Abstract base for data sources
# ============================================================================

class DataFetcher(ABC, LoggerMixin):
    """Abstract base class for market data fetchers."""
    
    @abstractmethod
    def fetch(self, symbol: str, start_date: datetime, end_date: datetime) -> Optional[pd.DataFrame]:
        """Fetch OHLCV data for a symbol."""
        pass


class YFinanceFetcher(DataFetcher):
    """Yahoo Finance data fetcher implementation."""
    
    def __init__(self, interval: str = "1d"):
        """
        Initialize Yahoo Finance fetcher.
        
        Args:
            interval: Data interval ('1d', '1h', etc.)
        """
        self.interval = interval
    
    def fetch(
        self, 
        symbol: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical OHLCV data from Yahoo Finance.
        
        CRITICAL: auto_adjust=False preserves both Close and Adj Close.
        
        Args:
            symbol: Ticker symbol
            start_date: Start of date range
            end_date: End of date range
            
        Returns:
            DataFrame with OHLCV data or None if fetch fails
        """
        try:
            self.logger.info(f"Fetching {symbol} from {start_date.date()} to {end_date.date()}")
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                interval=self.interval,
                auto_adjust=False,  # Keep raw Close AND Adj Close
                actions=False,       # Exclude dividends/splits
                repair=True,         # Attempt to repair bad data
            )
            
            if df.empty:
                self.logger.warning(f"No data returned for {symbol}")
                return None
            
            self.logger.info(f"Retrieved {len(df)} rows for {symbol}")
            return df
            
        except Exception as e:
            self.logger.error(f"Failed to fetch {symbol}: {e}")
            return None


# ============================================================================
# DATA TRANSFORMER - Clean and prepare data for database
# ============================================================================

class DataTransformer(LoggerMixin):
    """Transform raw market data to database schema format."""
    
    # Column mapping from yfinance to database schema
    COLUMN_MAP = {
        'Open': 'open',
        'High': 'high',
        'Low': 'low',
        'Close': 'close',
        'Adj Close': 'adj_close',
        'Volume': 'volume'
    }
    
    def __init__(self, timeframe: str = "1D"):
        """
        Initialize transformer.
        
        Args:
            timeframe: Timeframe label for database ('1D', '1H', etc.)
        """
        self.timeframe = timeframe
        self.validator = OHLCVValidator(raise_on_error=False)
    
    def transform(
        self, 
        df: pd.DataFrame, 
        symbol: str
    ) -> Optional[pd.DataFrame]:
        """
        Transform yfinance DataFrame to database schema.
        
        Transformations:
        1. Rename columns to snake_case
        2. Convert timezone to UTC
        3. Add symbol, timeframe columns
        4. Calculate turnover and VWAP
        5. Validate data integrity
        
        Args:
            df: Raw DataFrame from data source
            symbol: Ticker symbol
            
        Returns:
            Transformed DataFrame or None if validation fails
        """
        if df is None or df.empty:
            return None
        
        try:
            df = df.copy()
            
            # Reset index (datetime -> column)
            df = df.reset_index()
            df = df.rename(columns={'Date': 'time', 'Datetime': 'time', 'index': 'time'})
            
            # Rename columns
            df = df.rename(columns=self.COLUMN_MAP)
            
            # Ensure time is UTC
            if df['time'].dt.tz is not None:
                df['time'] = df['time'].dt.tz_convert('UTC').dt.tz_localize(None)
            
            # Add metadata columns
            df['symbol'] = symbol
            df['timeframe'] = self.timeframe
            
            # Calculate derived fields
            df['turnover'] = df['close'] * df['volume']
            df['vwap'] = np.where(
                df['volume'] > 0,
                df['turnover'] / df['volume'],
                df['close']
            )
            
            # Select final columns
            columns = [
                'time', 'symbol', 'timeframe',
                'open', 'high', 'low', 'close', 'adj_close',
                'volume', 'turnover', 'vwap'
            ]
            
            # Handle missing adj_close
            if 'adj_close' not in df.columns:
                df['adj_close'] = df['close']
            
            df = df[columns]
            
            # Validate
            if not self.validator.validate(df, f"{symbol} OHLCV"):
                self.logger.warning(f"Validation warnings for {symbol}")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Transform failed for {symbol}: {e}")
            return None


# ============================================================================
# DATA INGESTER - Main orchestration class
# ============================================================================

class DataIngester(LoggerMixin):
    """
    Main data ingestion orchestrator.
    
    Handles:
    - Ticker registry synchronization
    - Historical data fetching
    - Incremental updates (skip existing data)
    - Database insertion with conflict handling
    """
    
    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        fetcher: Optional[DataFetcher] = None,
        transformer: Optional[DataTransformer] = None,
        config: Optional[Config] = None
    ):
        """
        Initialize data ingester.
        
        Args:
            db_manager: Database manager instance (creates default if None)
            fetcher: Data fetcher instance (creates YFinanceFetcher if None)
            transformer: Data transformer instance (creates default if None)
            config: Configuration instance (creates default if None)
        """
        self.config = config or Config()
        self.db = db_manager or DatabaseManager(self.config.database)
        self.fetcher = fetcher or YFinanceFetcher(
            interval=self.config.ingestion.interval
        )
        self.transformer = transformer or DataTransformer(
            timeframe=self.config.ingestion.timeframe_label
        )
        
        # Track statistics
        self.stats = {
            'tickers_processed': 0,
            'rows_inserted': 0,
            'errors': 0,
            'skipped': 0
        }
    
    def sync_ticker_registry(self) -> int:
        """
        Synchronize ticker registry with database.
        
        Inserts any missing tickers from TickerRegistry into the tickers table.
        
        Returns:
            Number of new tickers added
        """
        self.logger.info("Synchronizing ticker registry...")
        added = 0
        
        with self.db.transaction() as conn:
            for ticker in TickerRegistry.get_all_tickers():
                # Check if exists
                result = conn.execute(
                    text("SELECT 1 FROM tickers WHERE symbol = :symbol"),
                    {"symbol": ticker.symbol}
                )
                
                if result.fetchone() is None:
                    # Insert new ticker
                    conn.execute(
                        text("""
                            INSERT INTO tickers (
                                symbol, company_name, instrument_type, 
                                region, exchange, currency, sector,
                                lot_size, is_active, parent_index
                            ) VALUES (
                                :symbol, :company_name, :instrument_type,
                                :region, :exchange, :currency, :sector,
                                :lot_size, :is_active, :parent_index
                            )
                        """),
                        {
                            "symbol": ticker.symbol,
                            "company_name": ticker.company_name,
                            "instrument_type": ticker.instrument_type,
                            "region": ticker.region,
                            "exchange": ticker.exchange,
                            "currency": ticker.currency,
                            "sector": ticker.sector,
                            "lot_size": ticker.lot_size,
                            "is_active": ticker.is_active,
                            "parent_index": ticker.parent_index
                        }
                    )
                    added += 1
                    self.logger.info(f"  Added ticker: {ticker.symbol}")
        
        self.logger.info(f"Ticker sync complete: {added} new tickers added")
        return added
    
    def get_last_date_for_symbol(self, symbol: str) -> Optional[datetime]:
        """
        Get the most recent data date for a symbol.
        
        Args:
            symbol: Ticker symbol
            
        Returns:
            Most recent date or None if no data exists
        """
        query = """
            SELECT MAX(time) as last_date 
            FROM market_data_equity 
            WHERE symbol = :symbol
        """
        df = self.db.query_df(query, {"symbol": symbol})
        
        if df.empty or pd.isna(df.iloc[0]['last_date']):
            return None
        
        return pd.to_datetime(df.iloc[0]['last_date'])
    
    def ingest_symbol(
        self,
        symbol: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        force_full: bool = False
    ) -> int:
        """
        Ingest data for a single symbol.
        
        Args:
            symbol: Ticker symbol
            start_date: Start date (default: years_lookback from config)
            end_date: End date (default: today)
            force_full: If True, ignore existing data and fetch full history
            
        Returns:
            Number of rows inserted
        """
        self.logger.info(f"Processing {symbol}...")
        
        # Determine date range
        end_date = end_date or datetime.now()
        
        if not force_full:
            last_date = self.get_last_date_for_symbol(symbol)
            if last_date:
                # Incremental update: start from last date + 1 day
                start_date = last_date + timedelta(days=1)
                if start_date >= end_date:
                    self.logger.info(f"  {symbol} already up to date")
                    self.stats['skipped'] += 1
                    return 0
                self.logger.info(f"  Incremental update from {start_date.date()}")
        
        if start_date is None:
            start_date = end_date - timedelta(
                days=self.config.ingestion.years_lookback * 365
            )
        
        # Fetch data
        raw_df = self.fetcher.fetch(symbol, start_date, end_date)
        if raw_df is None or raw_df.empty:
            self.logger.warning(f"  No data fetched for {symbol}")
            self.stats['errors'] += 1
            return 0
        
        # Transform data
        df = self.transformer.transform(raw_df, symbol)
        if df is None or df.empty:
            self.logger.warning(f"  Transform failed for {symbol}")
            self.stats['errors'] += 1
            return 0
        
        # Insert into database with conflict handling
        rows_inserted = self._insert_data(df)
        
        self.stats['tickers_processed'] += 1
        self.stats['rows_inserted'] += rows_inserted
        
        return rows_inserted
    
    def _insert_data(self, df: pd.DataFrame) -> int:
        """
        Insert data into database with ON CONFLICT handling.
        
        Args:
            df: Transformed DataFrame
            
        Returns:
            Number of rows inserted
        """
        if df.empty:
            return 0
        
        rows_inserted = 0
        
        with self.db.transaction() as conn:
            for _, row in df.iterrows():
                try:
                    conn.execute(
                        text("""
                            INSERT INTO market_data_equity (
                                time, symbol, timeframe,
                                open, high, low, close, adj_close,
                                volume, turnover, vwap
                            ) VALUES (
                                :time, :symbol, :timeframe,
                                :open, :high, :low, :close, :adj_close,
                                :volume, :turnover, :vwap
                            )
                            ON CONFLICT (time, symbol, timeframe) DO UPDATE SET
                                open = EXCLUDED.open,
                                high = EXCLUDED.high,
                                low = EXCLUDED.low,
                                close = EXCLUDED.close,
                                adj_close = EXCLUDED.adj_close,
                                volume = EXCLUDED.volume,
                                turnover = EXCLUDED.turnover,
                                vwap = EXCLUDED.vwap
                        """),
                        row.to_dict()
                    )
                    rows_inserted += 1
                except SQLAlchemyError as e:
                    self.logger.error(f"  Insert error: {e}")
        
        return rows_inserted
    
    def ingest_all(
        self,
        symbols: Optional[List[str]] = None,
        force_full: bool = False
    ) -> Dict[str, int]:
        """
        Ingest data for multiple symbols.
        
        Args:
            symbols: List of symbols to ingest (default: all from registry)
            force_full: If True, fetch full history for all symbols
            
        Returns:
            Dictionary with ingestion statistics
        """
        symbols = symbols or TickerRegistry.get_symbols()
        
        self.logger.info(f"Starting ingestion for {len(symbols)} symbols...")
        self.logger.info(f"Force full refresh: {force_full}")
        
        # Sync ticker registry first
        self.sync_ticker_registry()
        
        # Process each symbol
        for symbol in symbols:
            try:
                self.ingest_symbol(symbol, force_full=force_full)
            except Exception as e:
                self.logger.error(f"Error processing {symbol}: {e}")
                self.stats['errors'] += 1
        
        # Log summary
        self.logger.info("=" * 60)
        self.logger.info("INGESTION COMPLETE")
        self.logger.info(f"  Tickers processed: {self.stats['tickers_processed']}")
        self.logger.info(f"  Rows inserted: {self.stats['rows_inserted']}")
        self.logger.info(f"  Skipped (up to date): {self.stats['skipped']}")
        self.logger.info(f"  Errors: {self.stats['errors']}")
        self.logger.info("=" * 60)
        
        return self.stats


# ============================================================================
# CLI ENTRY POINT
# ============================================================================

def main():
    """Main entry point for data ingestion."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Ingest market data from Yahoo Finance"
    )
    parser.add_argument(
        "--symbols", "-s",
        nargs="+",
        help="Specific symbols to ingest (default: all)"
    )
    parser.add_argument(
        "--force", "-f",
        action="store_true",
        help="Force full historical refresh"
    )
    parser.add_argument(
        "--region", "-r",
        choices=["IN", "US"],
        help="Filter by region"
    )
    parser.add_argument(
        "--type", "-t",
        choices=["EQUITY", "INDEX"],
        help="Filter by instrument type"
    )
    
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logger("data_ingestion", log_file="data_ingestion.log")
    
    # Determine symbols to ingest
    if args.symbols:
        symbols = args.symbols
    elif args.region:
        symbols = [t.symbol for t in TickerRegistry.get_by_region(args.region)]
    elif args.type:
        symbols = [t.symbol for t in TickerRegistry.get_by_type(args.type)]
    else:
        symbols = None  # All symbols
    
    # Run ingestion
    ingester = DataIngester()
    stats = ingester.ingest_all(symbols=symbols, force_full=args.force)
    
    return 0 if stats['errors'] == 0 else 1


if __name__ == "__main__":
    exit(main())
