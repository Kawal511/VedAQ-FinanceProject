"""
V8 Asymmetric Backtest Engine
Simpler model + 2:1 Reward/Risk ratio + Index blacklist
Goal: Profitable trading with proper risk/reward balance
"""

import pandas as pd
import numpy as np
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

# V8 ASYMMETRIC CONFIGURATION
INITIAL_CAPITAL = 100000
BASE_BET_SIZE = 10000
CONFIDENCE_THRESHOLD = 0.60  # Lowered from 0.65 (simpler trees less confident)
MAX_VOLATILITY = 0.03  # 3% - Hard risk filter
VOLATILITY_SCALAR = 0.015  # Risk sizing parameter

# ASYMMETRIC EXITS - 2:1 Reward/Risk
TP_PERCENT = 2.0  # +2% Take Profit
SL_PERCENT = 1.0  # -1% Stop Loss
TIME_HORIZON_DAYS = 5

FEE_PERCENT = 0.1  # Transaction fees

# INDEX BLACKLIST - Not tradeable assets
BLACKLIST = ['^VIX', '^INDIAVIX', '^NSEI', '^NSEBANK']

def create_db_engine():
    """Create SQLAlchemy engine"""
    connection_string = f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    return create_engine(connection_string)

def load_predictions_with_regimes_and_risk(engine):
    """
    Load V8 predictions and join with market regimes and GARCH volatility
    """
    logger.info("=" * 80)
    logger.info("LOADING V8 PREDICTIONS WITH REGIMES AND RISK")
    logger.info("=" * 80)
    
    # Check if tables exist
    with engine.connect() as conn:
        # Check market_risk
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'market_risk'
            )
        """))
        risk_table_exists = result.scalar()
        
        # Check market_regimes structure
        regime_col_result = conn.execute(text("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'market_regimes'
        """))
        regime_table_cols = [row[0] for row in regime_col_result]
    
    # Determine which regime column exists
    if 'regime' in regime_table_cols:
        regime_column = 'regime'
    elif 'hmm_regime' in regime_table_cols:
        regime_column = 'hmm_regime'
    else:
        logger.warning("No regime column found - using default regime 1 (Bull)")
        regime_column = None
    
    # Build query based on available tables
    if risk_table_exists and regime_column:
        logger.info(f"Using market_risk (GARCH) and market_regimes ({regime_column})")
        query = f"""
        SELECT 
            p.time,
            p.symbol,
            p.predicted_direction as prediction,
            p.confidence_score as confidence,
            COALESCE(r.{regime_column}, 1) as regime,
            COALESCE(risk.predicted_volatility, 0.02) as predicted_volatility
        FROM ai_predictions p
        LEFT JOIN market_regimes r 
            ON p.symbol = r.symbol 
            AND p.time = r.time
        LEFT JOIN market_risk risk
            ON p.symbol = risk.symbol
            AND p.time = risk.time
        WHERE p.model_name = 'Meta_Learner'
        ORDER BY p.time, p.symbol
        """
    elif regime_column:
        logger.warning("market_risk table NOT found - using default 2% volatility")
        query = f"""
        SELECT 
            p.time,
            p.symbol,
            p.predicted_direction as prediction,
            p.confidence_score as confidence,
            COALESCE(r.{regime_column}, 1) as regime,
            0.02 as predicted_volatility
        FROM ai_predictions p
        LEFT JOIN market_regimes r 
            ON p.symbol = r.symbol 
            AND p.time = r.time
        WHERE p.model_name = 'Meta_Learner'
        ORDER BY p.time, p.symbol
        """
    else:
        logger.warning("Using defaults: 2% vol, regime 1")
        query = """
        SELECT 
            p.time,
            p.symbol,
            p.predicted_direction as prediction,
            p.confidence_score as confidence,
            1 as regime,
            0.02 as predicted_volatility
        FROM ai_predictions p
        WHERE p.model_name = 'Meta_Learner'
        ORDER BY p.time, p.symbol
        """
    
    df = pd.read_sql(query, engine)
    
    logger.info(f"Loaded {len(df):,} predictions")
    logger.info(f"Symbols: {df['symbol'].nunique()}")
    if len(df) > 0:
        logger.info(f"Date range: {df['time'].min()} to {df['time'].max()}")
        
        regime_counts = df['regime'].value_counts().sort_index()
        logger.info("\nRegime Distribution:")
        for regime, count in regime_counts.items():
            logger.info(f"  Regime {regime}: {count:,} ({count/len(df)*100:.2f}%)")
    
    return df

def load_market_data(engine):
    """
    Load historical price data for backtesting
    """
    logger.info("Loading historical market data...")
    
    query = """
    SELECT 
        time,
        symbol,
        open,
        high,
        low,
        close
    FROM market_data_equity
    WHERE time >= '2025-01-01'
    ORDER BY time, symbol
    """
    
    df = pd.read_sql(query, engine)
    df['time'] = pd.to_datetime(df['time'])
    
    logger.info(f"Loaded {len(df):,} price bars")
    
    return df

def apply_blacklist(predictions_df, blacklist):
    """
    Remove non-tradeable assets (indices) from predictions
    """
    logger.info("=" * 80)
    logger.info("APPLYING INDEX BLACKLIST")
    logger.info("=" * 80)
    
    before_count = len(predictions_df)
    
    # Count how many of each blacklisted symbol
    for symbol in blacklist:
        count = len(predictions_df[predictions_df['symbol'] == symbol])
        if count > 0:
            logger.info(f"Removing {symbol}: {count:,} predictions (not a tradeable asset)")
    
    # Filter out blacklisted symbols
    df = predictions_df[~predictions_df['symbol'].isin(blacklist)].copy()
    
    removed_count = before_count - len(df)
    logger.info(f"\nBlacklist Results:")
    logger.info(f"  Before: {before_count:,} predictions")
    logger.info(f"  After:  {len(df):,} predictions")
    logger.info(f"  Removed: {removed_count:,} non-tradeable indices")
    
    return df

def apply_entry_rules(predictions_df):
    """
    Apply V8 entry rules: regime + confidence filtering
    """
    logger.info("=" * 80)
    logger.info("APPLYING V8 ENTRY RULES")
    logger.info("=" * 80)
    
    df = predictions_df.copy()
    
    total_signals = len(df)
    
    # Filter 1: Remove Regime 0 (Chop) - HARD BLOCK
    chop_blocked = len(df[df['regime'] == 0])
    df = df[df['regime'] != 0]
    logger.info(f"Regime 0 (Chop) BLOCKED: {chop_blocked:,} signals removed")
    
    # Filter 2: Keep only Regime 1 (Bull)
    bear_blocked = len(df[df['regime'].isin([2, 3])])
    df = df[df['regime'] == 1]
    logger.info(f"Regime 2/3 (Bear) BLOCKED: {bear_blocked:,} signals removed")
    
    # Filter 3: Confidence threshold (0.60 - lowered for simpler model)
    low_confidence = len(df[df['confidence'] <= CONFIDENCE_THRESHOLD])
    df = df[df['confidence'] > CONFIDENCE_THRESHOLD]
    logger.info(f"Low Confidence (<={CONFIDENCE_THRESHOLD}) FILTERED: {low_confidence:,} signals removed")
    
    logger.info(f"\nEntry Filter Results:")
    logger.info(f"  Total Signals: {total_signals:,}")
    logger.info(f"  After Filters: {len(df):,}")
    logger.info(f"  Pass Rate: {len(df)/total_signals*100:.2f}%")
    
    return df

def apply_garch_shield(filtered_df):
    """
    Apply GARCH 'Shield' risk management
    """
    logger.info("=" * 80)
    logger.info("APPLYING GARCH RISK MANAGEMENT")
    logger.info("=" * 80)
    
    df = filtered_df.copy()
    
    before_count = len(df)
    
    # Risk Filter: Skip high volatility trades
    high_vol_blocked = len(df[df['predicted_volatility'] > MAX_VOLATILITY])
    df = df[df['predicted_volatility'] <= MAX_VOLATILITY]
    logger.info(f"High Volatility (>{MAX_VOLATILITY:.1%}) BLOCKED: {high_vol_blocked:,} trades")
    
    # Position Sizing: Inverse volatility weighting
    df['position_scalar'] = VOLATILITY_SCALAR / df['predicted_volatility']
    df['position_scalar'] = df['position_scalar'].clip(upper=1.0)  # Max 1.0x
    df['position_size'] = BASE_BET_SIZE * df['position_scalar']
    
    logger.info(f"\nRisk Sizing Statistics:")
    logger.info(f"  Mean Position Size: ${df['position_size'].mean():,.2f}")
    logger.info(f"  Trades Approved: {len(df):,}")
    
    return df

def simulate_asymmetric_exit(trade_entry, price_data, tp_pct=2.0, sl_pct=1.0, horizon_days=5):
    """
    Simulate asymmetric triple barrier exit (2:1 reward/risk)
    
    Returns:
    - exit_price: Price at which trade exits
    - exit_reason: 'TP', 'SL', or 'TIME'
    - holding_days: Number of days held
    """
    entry_time = trade_entry['time']
    entry_symbol = trade_entry['symbol']
    
    # Get entry price (use next bar's open)
    entry_bar = price_data[
        (price_data['time'] > entry_time) & 
        (price_data['symbol'] == entry_symbol)
    ].head(1)
    
    if len(entry_bar) == 0:
        return None, None, None
    
    entry_price = entry_bar.iloc[0]['open']
    
    # Calculate ASYMMETRIC barrier levels
    tp_price = entry_price * (1 + tp_pct / 100)  # +2%
    sl_price = entry_price * (1 - sl_pct / 100)  # -1%
    
    # Get future price bars (up to horizon)
    future_bars = price_data[
        (price_data['time'] > entry_time) & 
        (price_data['symbol'] == entry_symbol)
    ].head(horizon_days)
    
    if len(future_bars) == 0:
        return None, None, None
    
    # Check each bar for TP or SL hit
    for i, (idx, bar) in enumerate(future_bars.iterrows(), 1):
        # Check if TP hit (2%)
        if bar['high'] >= tp_price:
            return tp_price, 'TP', i
        
        # Check if SL hit (1%)
        if bar['low'] <= sl_price:
            return sl_price, 'SL', i
    
    # Time exit - use last bar's close
    exit_price = future_bars.iloc[-1]['close']
    return exit_price, 'TIME', len(future_bars)

def execute_backtest(trade_signals, price_data):
    """
    Execute backtest with asymmetric exits and fees
    """
    logger.info("=" * 80)
    logger.info("EXECUTING V8 ASYMMETRIC BACKTEST")
    logger.info("=" * 80)
    logger.info(f"Asymmetric Exits: +{TP_PERCENT}% TP / -{SL_PERCENT}% SL (2:1 Ratio)")
    
    capital = INITIAL_CAPITAL
    trades = []
    equity_curve = [INITIAL_CAPITAL]
    
    logger.info(f"\nInitial Capital: ${INITIAL_CAPITAL:,.2f}")
    logger.info(f"Total Signals: {len(trade_signals):,}")
    logger.info("\nProcessing trades...")
    
    for idx, trade_signal in trade_signals.iterrows():
        # Simulate asymmetric exit
        exit_price, exit_reason, holding_days = simulate_asymmetric_exit(
            trade_signal, price_data, tp_pct=TP_PERCENT, sl_pct=SL_PERCENT, horizon_days=TIME_HORIZON_DAYS
        )
        
        if exit_price is None:
            continue
        
        # Get entry price
        entry_bar = price_data[
            (price_data['time'] > trade_signal['time']) & 
            (price_data['symbol'] == trade_signal['symbol'])
        ].head(1)
        
        if len(entry_bar) == 0:
            continue
        
        entry_price = entry_bar.iloc[0]['open']
        position_size = trade_signal['position_size']
        
        # Calculate P&L
        price_return = (exit_price - entry_price) / entry_price
        entry_fee = position_size * (FEE_PERCENT / 100)
        exit_fee = position_size * (FEE_PERCENT / 100)
        gross_pnl = position_size * price_return
        net_pnl = gross_pnl - entry_fee - exit_fee
        
        # Update capital
        capital += net_pnl
        equity_curve.append(capital)
        
        # Record trade
        trades.append({
            'time': trade_signal['time'],
            'symbol': trade_signal['symbol'],
            'regime': trade_signal['regime'],
            'confidence': trade_signal['confidence'],
            'predicted_volatility': trade_signal['predicted_volatility'],
            'position_size': position_size,
            'entry_price': entry_price,
            'exit_price': exit_price,
            'exit_reason': exit_reason,
            'holding_days': holding_days,
            'price_return': price_return,
            'gross_pnl': gross_pnl,
            'fees': entry_fee + exit_fee,
            'net_pnl': net_pnl
        })
    
    trades_df = pd.DataFrame(trades)
    
    logger.info(f"Trades Executed: {len(trades_df):,}")
    
    return trades_df, equity_curve

def analyze_backtest_results(trades_df, equity_curve):
    """
    Comprehensive backtest analysis with focus on risk/reward ratio
    """
    logger.info("=" * 80)
    logger.info("V8 ASYMMETRIC BACKTEST RESULTS")
    logger.info("=" * 80)
    
    # Overall Performance
    final_capital = equity_curve[-1]
    total_return = (final_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    logger.info(f"\n{'='*80}")
    logger.info("OVERALL PERFORMANCE")
    logger.info(f"{'='*80}")
    logger.info(f"Initial Capital:     ${INITIAL_CAPITAL:,.2f}")
    logger.info(f"Final Capital:       ${final_capital:,.2f}")
    logger.info(f"Total Return:        {total_return:+.2f}%")
    logger.info(f"Total P&L:           ${final_capital - INITIAL_CAPITAL:+,.2f}")
    
    # Trade Statistics
    total_trades = len(trades_df)
    winners = trades_df[trades_df['net_pnl'] > 0]
    losers = trades_df[trades_df['net_pnl'] <= 0]
    
    win_rate = len(winners) / total_trades * 100 if total_trades > 0 else 0
    avg_win = winners['net_pnl'].mean() if len(winners) > 0 else 0
    avg_loss = losers['net_pnl'].mean() if len(losers) > 0 else 0
    
    logger.info(f"\n{'='*80}")
    logger.info("TRADE STATISTICS")
    logger.info(f"{'='*80}")
    logger.info(f"Total Trades:        {total_trades:,}")
    logger.info(f"Winning Trades:      {len(winners):,}")
    logger.info(f"Losing Trades:       {len(losers):,}")
    logger.info(f"Win Rate:            {win_rate:.2f}%")
    logger.info(f"Average Win:         ${avg_win:+,.2f}")
    logger.info(f"Average Loss:        ${avg_loss:+,.2f}")
    
    # THE GOLDEN METRIC: Win/Loss Ratio
    if avg_loss != 0:
        win_loss_ratio = abs(avg_win / avg_loss)
        logger.info(f"\n{'='*80}")
        logger.info("THE GOLDEN METRIC - RISK/REWARD BALANCE")
        logger.info(f"{'='*80}")
        logger.info(f"Win/Loss Ratio:      {win_loss_ratio:.2f}x")
        
        if win_loss_ratio >= 1.5:
            logger.info(f"✓✓✓ EXCELLENT: Avg Win is {win_loss_ratio:.2f}x larger than Avg Loss!")
            logger.info("    Asymmetric exits (2:1) working as designed!")
        elif win_loss_ratio >= 1.0:
            logger.info(f"✓ Good: Wins slightly larger than losses ({win_loss_ratio:.2f}x)")
        else:
            logger.info(f"✗ Poor: Losses still larger than wins ({1/win_loss_ratio:.2f}x)")
    
    # Risk-adjusted metrics
    if len(equity_curve) > 1:
        equity_series = pd.Series(equity_curve)
        returns = equity_series.pct_change().dropna()
        
        # Max Drawdown
        cummax = equity_series.cummax()
        drawdown = (equity_series - cummax) / cummax
        max_drawdown = drawdown.min() * 100
        
        # Sharpe Ratio
        if returns.std() > 0:
            sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)
        else:
            sharpe_ratio = 0
        
        logger.info(f"\n{'='*80}")
        logger.info("RISK METRICS")
        logger.info(f"{'='*80}")
        logger.info(f"Max Drawdown:        {max_drawdown:.2f}%")
        logger.info(f"Sharpe Ratio:        {sharpe_ratio:.2f}")
    
    # Exit Reason Analysis
    exit_counts = trades_df['exit_reason'].value_counts()
    logger.info(f"\n{'='*80}")
    logger.info("EXIT ANALYSIS (Asymmetric 2:1)")
    logger.info(f"{'='*80}")
    for reason, count in exit_counts.items():
        pct = count / total_trades * 100
        logger.info(f"{reason:10s}: {count:5,} ({pct:5.2f}%)")
    
    # Symbol Performance (Top 5 / Bottom 5)
    logger.info(f"\n{'='*80}")
    logger.info("SYMBOL PERFORMANCE (Top 5 / Bottom 5)")
    logger.info(f"{'='*80}")
    symbol_pnl = trades_df.groupby('symbol')['net_pnl'].sum().sort_values(ascending=False)
    
    logger.info("\nTop 5 Profitable:")
    for symbol, pnl in symbol_pnl.head(5).items():
        trade_count = len(trades_df[trades_df['symbol'] == symbol])
        logger.info(f"  {symbol:20s}: ${pnl:+10,.2f} ({trade_count:3,} trades)")
    
    logger.info("\nBottom 5 Loss-Makers:")
    for symbol, pnl in symbol_pnl.tail(5).items():
        trade_count = len(trades_df[trades_df['symbol'] == symbol])
        logger.info(f"  {symbol:20s}: ${pnl:+10,.2f} ({trade_count:3,} trades)")
    
    return {
        'total_return': total_return,
        'win_rate': win_rate,
        'max_drawdown': max_drawdown if len(equity_curve) > 1 else 0,
        'sharpe_ratio': sharpe_ratio if len(equity_curve) > 1 else 0,
        'total_trades': total_trades,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'win_loss_ratio': win_loss_ratio if avg_loss != 0 else 0
    }

def compare_with_v7(metrics):
    """
    Compare V8 results with V7
    """
    logger.info(f"\n{'='*80}")
    logger.info("V8 ASYMMETRIC VS V7 SNIPER COMPARISON")
    logger.info(f"{'='*80}")
    
    # V7 results
    v7_return = -3.89
    v7_win_rate = 55.43
    v7_trades = 2533
    v7_avg_win = 95.09
    v7_avg_loss = -121.71
    v7_win_loss_ratio = 0.78
    
    logger.info(f"\n{'Metric':<25s} {'V7 (Symmetric)':<20s} {'V8 (Asymmetric)':<20s} {'Change':<20s}")
    logger.info(f"{'-'*85}")
    logger.info(f"{'Total Return':<25s} {v7_return:>19.2f}% {metrics['total_return']:>19.2f}% {metrics['total_return']-v7_return:>+19.2f}%")
    logger.info(f"{'Win Rate':<25s} {v7_win_rate:>19.2f}% {metrics['win_rate']:>19.2f}% {metrics['win_rate']-v7_win_rate:>+19.2f}%")
    logger.info(f"{'Total Trades':<25s} {v7_trades:>19,} {metrics['total_trades']:>19,} {metrics['total_trades']-v7_trades:>+19,}")
    logger.info(f"{'Avg Win':<25s} ${v7_avg_win:>18,.2f} ${metrics['avg_win']:>18,.2f} ${metrics['avg_win']-v7_avg_win:>+18,.2f}")
    logger.info(f"{'Avg Loss':<25s} ${v7_avg_loss:>18,.2f} ${metrics['avg_loss']:>18,.2f} ${metrics['avg_loss']-v7_avg_loss:>+18,.2f}")
    logger.info(f"{'Win/Loss Ratio':<25s} {v7_win_loss_ratio:>19.2f}x {metrics['win_loss_ratio']:>19.2f}x {metrics['win_loss_ratio']-v7_win_loss_ratio:>+19.2f}x")
    
    logger.info(f"\n{'='*80}")
    logger.info("KEY INSIGHTS")
    logger.info(f"{'='*80}")
    
    if metrics['total_return'] > 0:
        logger.info(f"✓✓✓ V8 ACHIEVED PROFITABILITY: {metrics['total_return']:+.2f}%")
    elif metrics['total_return'] > v7_return:
        improvement = metrics['total_return'] - v7_return
        logger.info(f"✓ V8 improved over V7 by {improvement:+.2f}%")
    
    if metrics['win_loss_ratio'] > v7_win_loss_ratio:
        logger.info(f"✓ Risk/Reward improved: {metrics['win_loss_ratio']:.2f}x vs V7's {v7_win_loss_ratio:.2f}x")
    
    if metrics['win_loss_ratio'] >= 1.5:
        logger.info(f"✓✓✓ GOLDEN METRIC ACHIEVED: Win/Loss Ratio {metrics['win_loss_ratio']:.2f}x >= 1.5x")

def main():
    """Main execution function"""
    logger.info("=" * 80)
    logger.info("V8 ASYMMETRIC BACKTEST ENGINE")
    logger.info("=" * 80)
    logger.info(f"Start time: {datetime.now()}")
    logger.info(f"\nConfiguration:")
    logger.info(f"  Initial Capital:        ${INITIAL_CAPITAL:,.2f}")
    logger.info(f"  Confidence Threshold:   {CONFIDENCE_THRESHOLD:.2f}")
    logger.info(f"  Take Profit:            +{TP_PERCENT}% (2:1 Asymmetric)")
    logger.info(f"  Stop Loss:              -{SL_PERCENT}%")
    logger.info(f"  Index Blacklist:        {BLACKLIST}")
    
    # Create database engine
    engine = create_db_engine()
    
    # Load data
    predictions_df = load_predictions_with_regimes_and_risk(engine)
    price_data = load_market_data(engine)
    
    # Apply blacklist (remove indices)
    predictions_df = apply_blacklist(predictions_df, BLACKLIST)
    
    # Apply filters
    filtered_signals = apply_entry_rules(predictions_df)
    trade_signals = apply_garch_shield(filtered_signals)
    
    # Execute backtest
    trades_df, equity_curve = execute_backtest(trade_signals, price_data)
    
    # Analyze results
    metrics = analyze_backtest_results(trades_df, equity_curve)
    
    # Compare with V7
    compare_with_v7(metrics)
    
    logger.info(f"\n{'='*80}")
    logger.info("V8 ASYMMETRIC BACKTEST COMPLETE!")
    logger.info(f"{'='*80}")
    logger.info(f"End time: {datetime.now()}")

if __name__ == "__main__":
    main()
