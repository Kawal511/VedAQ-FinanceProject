"""
Feature Engineering Script - Generate 60+ Technical Indicators
Uses pandas_ta library to calculate trend, momentum, volatility, and volume indicators
Saves to 'features' table for model training
"""

import pandas as pd
import numpy as np
import talib as ta
from sqlalchemy import create_engine, text
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'quant_db',
    'user': 'postgres',
    'password': 'postgres'
}

def create_db_engine():
    """Create SQLAlchemy engine"""
    connection_string = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    return create_engine(connection_string)

def load_market_data(engine):
    """Load raw OHLCV data from market_data_equity"""
    logger.info("Loading market data from market_data_equity...")
    
    query = """
    SELECT 
        time,
        symbol,
        open,
        high,
        low,
        close,
        volume
    FROM market_data_equity
    ORDER BY symbol, time
    """
    
    df = pd.read_sql(query, engine)
    logger.info(f"Loaded {len(df):,} rows for {df['symbol'].nunique()} symbols")
    logger.info(f"Date range: {df['time'].min()} to {df['time'].max()}")
    
    return df

def calculate_features_per_symbol(df_symbol):
    """
    Calculate all technical indicators for a single symbol using TA-Lib
    
    Features calculated (60+ indicators):
    - Trend: SMA (50, 200), EMA (9, 21), ADX (14), Aroon
    - Momentum: RSI (14), MACD, Stochastic, ROC
    - Volatility: ATR (14), Bollinger Bands, Keltner Channels
    - Volume: OBV, AD
    - Custom: Log Returns
    """
    
    df = df_symbol.copy()
    df = df.sort_values('time').reset_index(drop=True)
    
    # Ensure numeric columns
    for col in ['open', 'high', 'low', 'close', 'volume']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Convert to numpy arrays for TA-Lib (ensure float64)
    open_prices = df['open'].astype(np.float64).values
    high_prices = df['high'].astype(np.float64).values
    low_prices = df['low'].astype(np.float64).values
    close_prices = df['close'].astype(np.float64).values
    volume = df['volume'].astype(np.float64).values
    
    # ========== TREND INDICATORS ==========
    
    # Simple Moving Averages
    df['sma_10'] = ta.SMA(close_prices, timeperiod=10)
    df['sma_20'] = ta.SMA(close_prices, timeperiod=20)
    df['sma_50'] = ta.SMA(close_prices, timeperiod=50)
    df['sma_200'] = ta.SMA(close_prices, timeperiod=200)
    
    # Exponential Moving Averages
    df['ema_9'] = ta.EMA(close_prices, timeperiod=9)
    df['ema_12'] = ta.EMA(close_prices, timeperiod=12)
    df['ema_21'] = ta.EMA(close_prices, timeperiod=21)
    df['ema_26'] = ta.EMA(close_prices, timeperiod=26)
    df['ema_50'] = ta.EMA(close_prices, timeperiod=50)
    
    # Average Directional Index (Trend Strength)
    df['adx_14'] = ta.ADX(high_prices, low_prices, close_prices, timeperiod=14)
    df['plus_di_14'] = ta.PLUS_DI(high_prices, low_prices, close_prices, timeperiod=14)
    df['minus_di_14'] = ta.MINUS_DI(high_prices, low_prices, close_prices, timeperiod=14)
    
    # Aroon Indicator
    aroon_up, aroon_down = ta.AROON(high_prices, low_prices, timeperiod=25)
    df['aroon_up'] = aroon_up
    df['aroon_down'] = aroon_down
    df['aroon_osc'] = ta.AROONOSC(high_prices, low_prices, timeperiod=25)
    
    # Parabolic SAR
    df['psar'] = ta.SAR(high_prices, low_prices, acceleration=0.02, maximum=0.2)
    
    # DEMA, TEMA, WMA
    df['dema_30'] = ta.DEMA(close_prices, timeperiod=30)
    df['tema_30'] = ta.TEMA(close_prices, timeperiod=30)
    df['wma_30'] = ta.WMA(close_prices, timeperiod=30)
    
    # ========== MOMENTUM INDICATORS ==========
    
    # Relative Strength Index
    df['rsi_7'] = ta.RSI(close_prices, timeperiod=7)
    df['rsi_14'] = ta.RSI(close_prices, timeperiod=14)
    df['rsi_21'] = ta.RSI(close_prices, timeperiod=21)
    
    # MACD (Moving Average Convergence Divergence)
    macd, macd_signal, macd_hist = ta.MACD(close_prices, fastperiod=12, slowperiod=26, signalperiod=9)
    df['macd'] = macd
    df['macd_signal'] = macd_signal
    df['macd_hist'] = macd_hist
    
    # Stochastic Oscillator
    slowk, slowd = ta.STOCH(high_prices, low_prices, close_prices, 
                             fastk_period=14, slowk_period=3, slowd_period=3)
    df['stoch_k'] = slowk
    df['stoch_d'] = slowd
    
    # Fast Stochastic
    fastk, fastd = ta.STOCHF(high_prices, low_prices, close_prices, 
                              fastk_period=5, fastd_period=3)
    df['stochf_k'] = fastk
    df['stochf_d'] = fastd
    
    # Rate of Change
    df['roc_10'] = ta.ROC(close_prices, timeperiod=10)
    df['roc_20'] = ta.ROC(close_prices, timeperiod=20)
    
    # Commodity Channel Index
    df['cci_20'] = ta.CCI(high_prices, low_prices, close_prices, timeperiod=20)
    
    # Williams %R
    df['willr_14'] = ta.WILLR(high_prices, low_prices, close_prices, timeperiod=14)
    
    # Ultimate Oscillator
    df['uo'] = ta.ULTOSC(high_prices, low_prices, close_prices)
    
    # Money Flow Index
    df['mfi_14'] = ta.MFI(high_prices, low_prices, close_prices, volume, timeperiod=14)
    
    # ========== VOLATILITY INDICATORS ==========
    
    # Average True Range
    df['atr_14'] = ta.ATR(high_prices, low_prices, close_prices, timeperiod=14)
    df['atr_20'] = ta.ATR(high_prices, low_prices, close_prices, timeperiod=20)
    
    # Normalized ATR
    df['natr_14'] = ta.NATR(high_prices, low_prices, close_prices, timeperiod=14)
    
    # True Range
    df['trange'] = ta.TRANGE(high_prices, low_prices, close_prices)
    
    # Bollinger Bands
    bb_upper, bb_middle, bb_lower = ta.BBANDS(close_prices, timeperiod=20, nbdevup=2, nbdevdn=2)
    df['bb_upper'] = bb_upper
    df['bb_middle'] = bb_middle
    df['bb_lower'] = bb_lower
    df['bb_width'] = (bb_upper - bb_lower) / bb_middle
    df['bb_percent'] = (close_prices - bb_lower) / (bb_upper - bb_lower)
    
    # ========== VOLUME INDICATORS ==========
    
    # On-Balance Volume
    df['obv'] = ta.OBV(close_prices, volume)
    
    # Accumulation/Distribution
    df['ad'] = ta.AD(high_prices, low_prices, close_prices, volume)
    
    # Chaikin A/D Oscillator
    df['adosc'] = ta.ADOSC(high_prices, low_prices, close_prices, volume, fastperiod=3, slowperiod=10)
    
    # ========== PATTERN RECOGNITION (Selected) ==========
    
    # Candlestick patterns (binary flags)
    df['cdl_doji'] = ta.CDLDOJI(open_prices, high_prices, low_prices, close_prices)
    df['cdl_hammer'] = ta.CDLHAMMER(open_prices, high_prices, low_prices, close_prices)
    df['cdl_engulfing'] = ta.CDLENGULFING(open_prices, high_prices, low_prices, close_prices)
    df['cdl_morning_star'] = ta.CDLMORNINGSTAR(open_prices, high_prices, low_prices, close_prices)
    df['cdl_evening_star'] = ta.CDLEVENINGSTAR(open_prices, high_prices, low_prices, close_prices)
    
    # ========== CUSTOM INDICATORS ==========
    
    # Log Returns
    df['log_return'] = np.log(df['close'] / df['close'].shift(1))
    
    # Price Rate of Change (percentage)
    df['price_change_pct'] = df['close'].pct_change()
    
    # High-Low Range
    df['hl_range'] = (df['high'] - df['low']) / df['close']
    
    # Close-Open Range
    df['co_range'] = (df['close'] - df['open']) / df['open']
    
    # Volume Rate of Change
    df['volume_roc'] = df['volume'].pct_change()
    
    # Price momentum
    df['momentum_5'] = ta.MOM(close_prices, timeperiod=5)
    df['momentum_10'] = ta.MOM(close_prices, timeperiod=10)
    
    return df

def calculate_all_features(df):
    """Calculate features for all symbols"""
    logger.info("Calculating technical indicators for all symbols...")
    
    all_features = []
    symbols = df['symbol'].unique()
    
    for i, symbol in enumerate(symbols, 1):
        logger.info(f"Processing {symbol} ({i}/{len(symbols)})...")
        
        df_symbol = df[df['symbol'] == symbol].copy()
        df_features = calculate_features_per_symbol(df_symbol)
        all_features.append(df_features)
    
    df_final = pd.concat(all_features, ignore_index=True)
    logger.info(f"Calculated features for {len(df_final):,} rows")
    
    return df_final

def drop_initialization_rows(df, n_rows=200):
    """
    Drop first n rows per symbol to remove NaN values from indicator initialization
    """
    logger.info(f"Dropping first {n_rows} rows per symbol to remove NaN initialization values...")
    
    df_clean = df.groupby('symbol').apply(lambda x: x.iloc[n_rows:]).reset_index(drop=True)
    
    rows_before = len(df)
    rows_after = len(df_clean)
    logger.info(f"Removed {rows_before - rows_after:,} rows ({rows_before:,} -> {rows_after:,})")
    
    # Check for remaining NaN values
    nan_counts = df_clean.isnull().sum()
    nan_features = nan_counts[nan_counts > 0]
    if len(nan_features) > 0:
        logger.warning(f"Remaining NaN values in {len(nan_features)} features:")
        for feat, count in nan_features.items():
            logger.warning(f"  {feat}: {count:,} NaNs")
    
    return df_clean

def save_to_database(df, engine, table_name='features', chunksize=1000):
    """Save features to database"""
    logger.info(f"Saving {len(df):,} rows to '{table_name}' table...")
    logger.info(f"Using chunksize={chunksize} for insertion")
    
    # Remove OHLCV columns - they should be in market_data_equity, not technical_features
    columns_to_drop = ['open', 'high', 'low', 'close', 'volume']
    df = df.drop(columns=[col for col in columns_to_drop if col in df.columns], errors='ignore')
    
    logger.info(f"Final columns to save: {len(df.columns)} columns")
    
    # Ensure time column is timezone-aware
    if df['time'].dt.tz is None:
        df['time'] = pd.to_datetime(df['time']).dt.tz_localize('UTC')
    else:
        df['time'] = pd.to_datetime(df['time']).dt.tz_convert('UTC')
    
    # Create or replace table (pandas will create the schema automatically)
    df.to_sql(
        table_name,
        engine,
        if_exists='replace',
        index=False,
        chunksize=chunksize
    )
    
    logger.info(f"Successfully saved to '{table_name}' table")
    
    # Verify row count
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        count = result.scalar()
        logger.info(f"Verified: {count:,} rows in database")

def main():
    """Main execution function"""
    logger.info("=" * 80)
    logger.info("FEATURE ENGINEERING - GENERATE 60+ TECHNICAL INDICATORS")
    logger.info("=" * 80)
    logger.info(f"Start time: {datetime.now()}")
    
    # Create database engine
    engine = create_db_engine()
    
    # Load market data
    df = load_market_data(engine)
    
    # Calculate features
    df_features = calculate_all_features(df)
    
    # Drop initialization rows with NaN values
    df_clean = drop_initialization_rows(df_features, n_rows=200)
    
    # Save to database
    save_to_database(df_clean, engine, table_name='technical_features', chunksize=1000)
    
    logger.info("=" * 80)
    logger.info("FEATURE ENGINEERING COMPLETE!")
    logger.info("=" * 80)
    logger.info(f"End time: {datetime.now()}")
    logger.info(f"Total features saved: {len(df_clean):,} rows")
    logger.info(f"Feature columns: {len(df_clean.columns)}")
    logger.info(f"Symbols processed: {df_clean['symbol'].nunique()}")
    logger.info("\nNext Steps:")
    logger.info("  1. Verify features table in database")
    logger.info("  2. Run retrain_v7_full.py to train V7 model")

if __name__ == "__main__":
    main()
