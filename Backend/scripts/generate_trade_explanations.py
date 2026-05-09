"""
Trade Explanation Generator - Rule-Based RAG System
====================================================

This script generates natural language explanations for trades in the trade_logs
table by analyzing technical features and applying rule-based logic.

For each BUY trade, it identifies the top 2-3 reasons why the XGBoost model
triggered the trade based on technical indicators.

Author: Senior AI Engineer
Date: January 19, 2026
"""

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from datetime import datetime
import logging
from typing import Dict, List, Tuple
import sys

# ============================================================================
# CONFIGURATION
# ============================================================================

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/quant_db"
LOG_FILE = "logs/trade_explanations.log"

# ============================================================================
# SETUP LOGGING
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, mode='w'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# DATABASE SETUP
# ============================================================================

def create_explanations_table(engine):
    """Create trade_explanations table to store narratives."""
    
    create_table_query = text("""
        CREATE TABLE IF NOT EXISTS trade_explanations (
            id SERIAL PRIMARY KEY,
            trade_id INTEGER,
            time TIMESTAMPTZ NOT NULL,
            symbol TEXT NOT NULL,
            strategy_name TEXT,
            explanation TEXT NOT NULL,
            reasons JSONB,
            feature_values JSONB,
            created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_trade_explanations_symbol 
            ON trade_explanations(symbol);
        CREATE INDEX IF NOT EXISTS idx_trade_explanations_time 
            ON trade_explanations(time DESC);
    """)
    
    with engine.begin() as conn:
        conn.execute(create_table_query)
    
    logger.info("Created/verified trade_explanations table")


# ============================================================================
# DATA LOADING
# ============================================================================

def load_buy_trades(engine) -> pd.DataFrame:
    """
    Load BUY signals from ai_predictions where predicted_direction = 1.
    Since trade_logs is empty, we'll analyze the model's BUY predictions.
    """
    
    # First try trade_logs (if it has data in the future)
    try:
        trade_query = text("""
            SELECT 
                trade_id::text as trade_id,
                time,
                symbol,
                strategy_name,
                action,
                quantity,
                avg_price as price,
                pnl
            FROM trade_logs
            WHERE action = 'BUY'
            ORDER BY time ASC
            LIMIT 100
        """)
        
        df = pd.read_sql(trade_query, engine)
        if not df.empty:
            logger.info(f"Loaded {len(df)} BUY trades from trade_logs")
            return df
    except Exception as e:
        logger.warning(f"trade_logs not available: {e}")
    
    # Fallback: Use ai_predictions for BUY signals (predicted_direction = 1)
    logger.info("Using ai_predictions for BUY signals (predicted_direction = 1)...")
    
    prediction_query = text("""
        SELECT 
            p.time,
            p.symbol,
            p.model_name as strategy_name,
            'BUY' as action,
            p.confidence_score,
            m.close as price,
            NULL::numeric as pnl
        FROM ai_predictions p
        INNER JOIN market_data_equity m 
            ON p.symbol = m.symbol 
            AND p.time = m.time
        WHERE p.model_name = 'XGBoost_V2_5Day'
            AND p.predicted_direction = 1
            AND p.confidence_score >= 0.70
        ORDER BY p.time ASC
        LIMIT 50
    """)
    
    df = pd.read_sql(prediction_query, engine)
    
    if df.empty:
        logger.error("No BUY signals found in ai_predictions!")
        return pd.DataFrame()
    
    # Add synthetic trade_id
    df['trade_id'] = df.apply(lambda x: f"{x['symbol']}_{x['time'].strftime('%Y%m%d')}", axis=1)
    
    logger.info(f"Loaded {len(df)} BUY signals from ai_predictions (confidence >= 0.70)")
    return df


def get_features_for_trade(engine, symbol: str, trade_time) -> Dict:
    """
    Fetch technical features for a specific symbol and time.
    
    Returns dictionary of feature values.
    """
    
    query = text("""
        SELECT 
            rsi_14,
            macd,
            macd_signal,
            bb_upper,
            bb_lower,
            donchian_high,
            donchian_low,
            lin_reg_slope,
            atr_14,
            sma_50,
            sma_200,
            kc_upper,
            kc_lower,
            adx_14,
            cci_20,
            stoch_k,
            obv,
            vwap
        FROM technical_features
        WHERE symbol = :symbol
            AND time = :time
    """)
    
    result = pd.read_sql(query, engine, params={
        'symbol': symbol,
        'time': trade_time
    })
    
    if result.empty:
        return {}
    
    # Convert to dict and handle NaN values
    features = result.iloc[0].to_dict()
    features = {k: (float(v) if pd.notna(v) else None) for k, v in features.items()}
    
    return features


def get_price_for_trade(engine, symbol: str, trade_time) -> Dict:
    """Get OHLC prices for the trade day."""
    
    query = text("""
        SELECT open, high, low, close, volume
        FROM market_data_equity
        WHERE symbol = :symbol
            AND time = :time
    """)
    
    result = pd.read_sql(query, engine, params={
        'symbol': symbol,
        'time': trade_time
    })
    
    if result.empty:
        return {}
    
    prices = result.iloc[0].to_dict()
    return {k: float(v) for k, v in prices.items() if pd.notna(v)}


# ============================================================================
# RULE-BASED EXPLANATION ENGINE
# ============================================================================

def analyze_features(features: Dict, prices: Dict) -> List[Tuple[str, float, str]]:
    """
    Apply rule-based logic to identify trading signals.
    
    Returns list of (reason, strength, detail) tuples.
    Each reason has:
    - reason: Short description
    - strength: Score 0-100 (higher = stronger signal)
    - detail: Detailed explanation with values
    """
    
    reasons = []
    
    # Get close price for volatility calculations
    close_price = prices.get('close', 0)
    
    # ========================================================================
    # 1. RSI Analysis (Momentum)
    # ========================================================================
    rsi = features.get('rsi_14')
    if rsi is not None:
        if rsi < 30:
            strength = (30 - rsi) * 2  # Lower RSI = stronger signal
            reasons.append((
                "Oversold RSI",
                strength,
                f"RSI at {rsi:.1f} (below 30 threshold) indicates oversold conditions"
            ))
        elif rsi < 40:
            strength = (40 - rsi)
            reasons.append((
                "Low RSI",
                strength,
                f"RSI at {rsi:.1f} showing bearish momentum turning"
            ))
    
    # ========================================================================
    # 2. Donchian Channel Breakout
    # ========================================================================
    donchian_high = features.get('donchian_high')
    if donchian_high is not None and close_price > 0:
        if close_price >= donchian_high * 0.995:  # Within 0.5% of breakout
            pct_above = ((close_price - donchian_high) / donchian_high) * 100
            strength = min(100, 50 + pct_above * 20)  # Cap at 100
            reasons.append((
                "Donchian Breakout",
                strength,
                f"Price ${close_price:.2f} breaking above 20-day high ${donchian_high:.2f}"
            ))
    
    # ========================================================================
    # 3. Trend Analysis (Linear Regression Slope)
    # ========================================================================
    lin_reg_slope = features.get('lin_reg_slope')
    if lin_reg_slope is not None:
        if lin_reg_slope > 0.5:
            strength = min(100, lin_reg_slope * 20)
            reasons.append((
                "Strong Uptrend",
                strength,
                f"Linear regression slope {lin_reg_slope:.2f} indicates strong upward momentum"
            ))
        elif lin_reg_slope > 0:
            strength = lin_reg_slope * 40
            reasons.append((
                "Positive Trend",
                strength,
                f"Linear regression slope {lin_reg_slope:.2f} showing positive direction"
            ))
    
    # ========================================================================
    # 4. Volatility Analysis (ATR)
    # ========================================================================
    atr = features.get('atr_14')
    if atr is not None and close_price > 0:
        volatility_pct = (atr / close_price) * 100
        if volatility_pct < 2.0:
            strength = (2.0 - volatility_pct) * 30
            reasons.append((
                "Low Volatility",
                strength,
                f"ATR/Price ratio {volatility_pct:.2f}% indicates stable environment"
            ))
        elif volatility_pct < 3.0:
            strength = (3.0 - volatility_pct) * 15
            reasons.append((
                "Moderate Volatility",
                strength,
                f"ATR/Price ratio {volatility_pct:.2f}% shows controlled volatility"
            ))
    
    # ========================================================================
    # 5. MACD Analysis (Trend Confirmation)
    # ========================================================================
    macd = features.get('macd')
    macd_signal = features.get('macd_signal')
    if macd is not None and macd_signal is not None:
        if macd > macd_signal and macd > 0:
            diff = macd - macd_signal
            strength = min(100, diff * 10)
            reasons.append((
                "Bullish MACD",
                strength,
                f"MACD {macd:.2f} crossed above signal {macd_signal:.2f} in positive territory"
            ))
        elif macd > macd_signal:
            diff = macd - macd_signal
            strength = min(80, diff * 10)
            reasons.append((
                "MACD Crossover",
                strength,
                f"MACD {macd:.2f} crossing above signal {macd_signal:.2f}"
            ))
    
    # ========================================================================
    # 6. Bollinger Bands Position
    # ========================================================================
    bb_lower = features.get('bb_lower')
    bb_upper = features.get('bb_upper')
    if all(v is not None for v in [bb_lower, bb_upper]) and close_price > 0:
        bb_middle = (bb_upper + bb_lower) / 2  # Calculate middle
        bb_range = bb_upper - bb_lower
        if bb_range > 0:
            bb_position = (close_price - bb_lower) / bb_range  # 0 to 1
            if bb_position < 0.2:
                strength = (0.2 - bb_position) * 200
                reasons.append((
                    "Near Lower BB",
                    strength,
                    f"Price ${close_price:.2f} near lower Bollinger Band ${bb_lower:.2f} (oversold)"
                ))
    
    # ========================================================================
    # 7. Moving Average Alignment
    # ========================================================================
    sma_50 = features.get('sma_50')
    sma_200 = features.get('sma_200')
    if all(v is not None for v in [sma_50, sma_200, close_price]) and close_price > 0:
        if close_price > sma_50 > sma_200:
            strength = 70
            reasons.append((
                "Golden Cross Setup",
                strength,
                f"Price ${close_price:.2f} > SMA50 ${sma_50:.2f} > SMA200 ${sma_200:.2f} (bullish alignment)"
            ))
        elif close_price > sma_200:
            strength = 50
            reasons.append((
                "Above SMA200",
                strength,
                f"Price ${close_price:.2f} trading above SMA200 ${sma_200:.2f} (long-term uptrend)"
            ))
    
    # ========================================================================
    # 8. ADX Trend Strength
    # ========================================================================
    adx = features.get('adx_14')
    if adx is not None:
        if adx > 25:
            strength = min(100, adx * 2)
            reasons.append((
                "Strong Trend",
                strength,
                f"ADX {adx:.1f} indicates strong trending market (above 25)"
            ))
    
    # ========================================================================
    # 9. Stochastic Oversold
    # ========================================================================
    stoch_k = features.get('stoch_k')
    if stoch_k is not None:
        if stoch_k < 20:
            strength = (20 - stoch_k) * 3
            reasons.append((
                "Oversold Stochastic",
                strength,
                f"Stochastic %K {stoch_k:.1f} below 20 (oversold reversal signal)"
            ))
    
    # ========================================================================
    # 10. Volume Analysis (OBV)
    # ========================================================================
    obv = features.get('obv')
    if obv is not None and obv > 0:
        # Simplified: positive OBV is bullish
        strength = 40
        reasons.append((
            "Positive Volume",
            strength,
            f"On-Balance Volume {obv:,.0f} showing accumulation"
        ))
    
    return reasons


def select_top_reasons(reasons: List[Tuple[str, float, str]], top_n: int = 2) -> List[Tuple[str, float, str]]:
    """Select top N reasons by strength score."""
    
    if not reasons:
        return []
    
    # Sort by strength (descending)
    sorted_reasons = sorted(reasons, key=lambda x: x[1], reverse=True)
    
    return sorted_reasons[:top_n]


def generate_narrative(symbol: str, top_reasons: List[Tuple[str, float, str]], 
                       confidence: float = None) -> str:
    """
    Generate natural language explanation from top reasons.
    
    Args:
        symbol: Stock symbol
        top_reasons: List of (reason, strength, detail) tuples
        confidence: Model confidence score (optional)
    
    Returns:
        Natural language explanation string
    """
    
    if not top_reasons:
        return f"I bought {symbol} based on model prediction with insufficient feature data."
    
    # Extract reason names and details
    reason_names = [r[0] for r in top_reasons]
    details = [r[2] for r in top_reasons]
    
    # Build narrative
    if len(top_reasons) == 1:
        narrative = f"I bought {symbol} because of {reason_names[0]}. {details[0]}."
    elif len(top_reasons) == 2:
        narrative = (
            f"I bought {symbol} due to {reason_names[0]} combined with {reason_names[1]}. "
            f"{details[0]}. Additionally, {details[1].lower()}."
        )
    else:  # 3 or more
        reasons_list = ", ".join(reason_names[:-1]) + f", and {reason_names[-1]}"
        narrative = (
            f"I bought {symbol} based on multiple signals: {reasons_list}. "
            f"{details[0]}. {details[1]}. {details[2]}."
        )
    
    # Add confidence if available
    if confidence is not None:
        narrative += f" Model confidence: {confidence:.1%}."
    
    return narrative


# ============================================================================
# MAIN PROCESSING
# ============================================================================

def process_trades(engine):
    """Main function to process all trades and generate explanations."""
    
    logger.info("=" * 80)
    logger.info("TRADE EXPLANATION GENERATOR - RULE-BASED RAG")
    logger.info("=" * 80)
    
    # Create explanations table
    create_explanations_table(engine)
    
    # Load BUY trades
    trades_df = load_buy_trades(engine)
    
    if trades_df.empty:
        logger.error("No trades found in trade_logs table!")
        logger.info("Make sure you've run a backtest that saves trades to the database.")
        return
    
    logger.info(f"\nProcessing {len(trades_df)} BUY trades...")
    
    explanations_data = []
    
    for idx, trade in trades_df.iterrows():
        trade_id = trade['trade_id']
        symbol = trade['symbol']
        trade_time = trade['time']
        strategy = trade.get('strategy_name', 'Unknown')
        
        logger.info(f"\n[{idx+1}/{len(trades_df)}] Analyzing {symbol} trade at {trade_time}...")
        
        # Get features for this trade
        features = get_features_for_trade(engine, symbol, trade_time)
        prices = get_price_for_trade(engine, symbol, trade_time)
        
        if not features or not prices:
            logger.warning(f"  No feature data found for {symbol} at {trade_time}")
            explanation = f"I bought {symbol} based on model prediction (feature data unavailable)."
            reasons_json = []
        else:
            # Analyze features
            all_reasons = analyze_features(features, prices)
            logger.info(f"  Found {len(all_reasons)} potential reasons")
            
            # Select top 2 reasons
            top_reasons = select_top_reasons(all_reasons, top_n=2)
            
            # Log top reasons
            for reason, strength, detail in top_reasons:
                logger.info(f"    - {reason} (strength: {strength:.1f}): {detail}")
            
            # Generate narrative
            explanation = generate_narrative(symbol, top_reasons)
            
            # Prepare reasons for JSON storage
            reasons_json = [
                {
                    'reason': r[0],
                    'strength': round(r[1], 2),
                    'detail': r[2]
                } for r in top_reasons
            ]
        
        logger.info(f"  Explanation: {explanation}")
        
        # Prepare data for insertion
        explanations_data.append({
            'trade_id': trade_id,
            'time': trade_time,
            'symbol': symbol,
            'strategy_name': strategy,
            'explanation': explanation,
            'reasons': reasons_json,
            'feature_values': features
        })
    
    # Bulk insert explanations
    if explanations_data:
        logger.info(f"\n{'=' * 80}")
        logger.info(f"Saving {len(explanations_data)} explanations to database...")
        
        # Convert to DataFrame for easier insertion
        explanations_df = pd.DataFrame(explanations_data)
        
        # Insert using pandas to_sql
        try:
            explanations_df.to_sql(
                'trade_explanations',
                engine,
                if_exists='append',
                index=False,
                method='multi'
            )
            logger.info("✓ Successfully saved all explanations!")
        except Exception as e:
            logger.error(f"Error saving explanations: {e}")
            logger.info("Attempting row-by-row insertion...")
            
            # Fallback: insert row by row
            success_count = 0
            for _, row in explanations_df.iterrows():
                try:
                    # Convert lists/dicts to JSON strings for PostgreSQL
                    import json
                    
                    insert_query = text("""
                        INSERT INTO trade_explanations 
                        (trade_id, time, symbol, strategy_name, explanation, reasons, feature_values)
                        VALUES 
                        (:trade_id, :time, :symbol, :strategy_name, :explanation, :reasons::jsonb, :feature_values::jsonb)
                    """)
                    
                    with engine.begin() as conn:
                        conn.execute(insert_query, {
                            'trade_id': int(row['trade_id']),
                            'time': row['time'],
                            'symbol': row['symbol'],
                            'strategy_name': row['strategy_name'],
                            'explanation': row['explanation'],
                            'reasons': json.dumps(row['reasons']),
                            'feature_values': json.dumps(row['feature_values'])
                        })
                    success_count += 1
                except Exception as e2:
                    logger.error(f"Failed to insert explanation for {row['symbol']}: {e2}")
            
            logger.info(f"✓ Saved {success_count}/{len(explanations_df)} explanations")
    
    logger.info(f"\n{'=' * 80}")
    logger.info("SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Total Trades Processed: {len(trades_df)}")
    logger.info(f"Explanations Generated: {len(explanations_data)}")
    logger.info(f"\nSample Explanations:")
    logger.info("-" * 80)
    
    for i, exp in enumerate(explanations_data[:5], 1):
        logger.info(f"\n{i}. {exp['symbol']} ({exp['time'].strftime('%Y-%m-%d')})")
        logger.info(f"   {exp['explanation']}")
    
    logger.info(f"\n{'=' * 80}")
    logger.info("Explanation generation complete!")
    logger.info(f"Full results saved to: {LOG_FILE}")
    logger.info("Database table: trade_explanations")
    logger.info("=" * 80)


def main():
    """Main entry point."""
    engine = create_engine(DATABASE_URL)
    process_trades(engine)


if __name__ == "__main__":
    main()
