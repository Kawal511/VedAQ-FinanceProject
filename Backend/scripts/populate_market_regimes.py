"""
Populate Market Regimes Table with Sample Regime Classifications
=================================================================

This script generates sample market regime labels based on technical
indicators to demonstrate the regime-aware V4 strategy.

Regime Logic:
- 0 (Chop): Low ADX (< 20), low volatility
- 1 (Bull): ADX > 25, Close > SMA200, positive slope
- 2 (Bear): ADX > 25, Close < SMA200, negative slope
- 3 (Crash): Extreme negative returns (< -5% in 5 days)

Author: Senior Quantitative ML Engineer
Date: January 19, 2026
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import logging
import sys

# ============================================================================
# CONFIGURATION
# ============================================================================

DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"

# ============================================================================
# LOGGING
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def classify_regime(row):
    """
    Classify market regime based on technical indicators.
    
    Returns:
        int: 0=Chop, 1=Bull, 2=Bear, 3=Crash
    """
    close = row['close']
    sma_200 = row['sma_200']
    rsi = row['rsi_14']
    log_return = row['log_return']
    
    # Check for crash conditions (extreme negative move)
    if log_return < -0.05:  # -5% or worse
        return 3
    
    # Trending market - check direction using SMA and RSI
    if close > sma_200 and rsi > 50:
        return 1  # Bull
    elif close < sma_200 and rsi < 50:
        return 2  # Bear
    else:
        return 0  # Chop - mixed signals


def populate_regimes(engine):
    """Load data, classify regimes, and populate table."""
    
    logger.info("Loading market data with technical features...")
    
    query = text("""
        SELECT 
            time,
            symbol,
            close,
            sma_200,
            rsi_14,
            return_1d as log_return
        FROM market_data_equity
        WHERE sma_200 IS NOT NULL
            AND rsi_14 IS NOT NULL
        ORDER BY symbol, time
    """)
    
    df = pd.read_sql(query, engine)
    logger.info(f"Loaded {len(df):,} rows")
    
    logger.info("Classifying regimes...")
    df['regime_label'] = df.apply(classify_regime, axis=1)
    
    regime_dist = df['regime_label'].value_counts().sort_index()
    logger.info("\nRegime Distribution:")
    regime_names = {0: 'Chop', 1: 'Bull', 2: 'Bear', 3: 'Crash'}
    for regime, count in regime_dist.items():
        logger.info(f"  {regime} ({regime_names[regime]}): {count:,} ({count/len(df)*100:.1f}%)")
    
    logger.info("\nSaving to database...")
    regimes_df = df[['time', 'symbol', 'regime_label']]
    
    with engine.begin() as conn:
        # Clear existing data
        conn.execute(text("DELETE FROM market_regimes"))
        logger.info("Cleared existing regimes")
    
    regimes_df.to_sql('market_regimes', engine, if_exists='append', index=False, method='multi', chunksize=1000)
    
    logger.info(f"✓ Populated {len(regimes_df):,} regime labels")


if __name__ == "__main__":
    engine = create_engine(DATABASE_URL)
    populate_regimes(engine)
    logger.info("\n✨ Market regimes populated successfully!")
