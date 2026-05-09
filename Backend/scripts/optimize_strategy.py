"""
Strategy Parameter Optimization - Grid Search
==============================================

Grid search optimization to find optimal parameters for the dynamic
logic architecture strategy. Tests different combinations of:
- Confidence thresholds
- Trend filter windows (SMA)
- ATR stop-loss multipliers

Optimizes for maximum total return while maintaining acceptable drawdown.

Author: Senior Quantitative Researcher
Date: January 2026
"""

import os
import sys
from datetime import datetime
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from itertools import product
import warnings

# Fix Windows console encoding
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

warnings.filterwarnings('ignore')

# Database Configuration
DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/quant_db"
engine = create_engine(DATABASE_URL)

# ============================================================================
# PARAMETER GRID DEFINITION
# ============================================================================

CONFIDENCE_LEVELS = [0.50, 0.55]  # Reduced for faster testing
TREND_WINDOWS = [50, 100]  # Test SMA 50 and 100
ATR_STOPS = [1.5, 2.0]     # Test 1.5x and 2.0x

# Fixed parameters
INITIAL_CAPITAL = 100000.0
POSITION_SIZE_PCT = 0.05
ATR_TP_MULTIPLIER = 3.0  # Keep 1.5:1 reward/risk ratio
MAX_HOLD_DAYS = 20
COMMISSION_PCT = 0.001
SLIPPAGE_PCT = 0.0005

print("=" * 80)
print("STRATEGY PARAMETER OPTIMIZATION - GRID SEARCH")
print("=" * 80)
print(f"\nParameter Grid:")
print(f"  Confidence Levels: {CONFIDENCE_LEVELS}")
print(f"  Trend Windows (SMA): {TREND_WINDOWS}")
print(f"  ATR Stop Multipliers: {ATR_STOPS}")
print(f"\nTotal Combinations: {len(CONFIDENCE_LEVELS) * len(TREND_WINDOWS) * len(ATR_STOPS)}")
print(f"\nFixed Parameters:")
print(f"  Initial Capital: ${INITIAL_CAPITAL:,.0f}")
print(f"  Position Size: {POSITION_SIZE_PCT * 100:.1f}%")
print(f"  ATR TP Multiplier: {ATR_TP_MULTIPLIER}x")
print(f"  Max Hold Days: {MAX_HOLD_DAYS}")
print("=" * 80 + "\n")


# ============================================================================
# DATA LOADING (ONCE AT START)
# ============================================================================

def load_all_data():
    """Load all required data once at script start for efficiency."""
    print("📥 Loading data from database...")
    
    # Load market data
    print("  Loading market_data_equity...")
    market_query = """
    SELECT 
        time, symbol, open, high, low, close, volume
    FROM market_data_equity
    WHERE time >= '2022-01-01'
    ORDER BY symbol, time
    """
    market_df = pd.read_sql(market_query, engine)
    market_df['time'] = pd.to_datetime(market_df['time'])
    print(f"    ✅ {len(market_df):,} rows loaded")
    
    # Load predictions
    print("  Loading ai_predictions (Meta_Learner)...")
    pred_query = """
    SELECT 
        time, symbol, 
        predicted_direction as prediction,
        confidence_score
    FROM ai_predictions
    WHERE model_name = 'Meta_Learner'
      AND horizon = '1D'
      AND time >= '2022-01-01'
    ORDER BY symbol, time
    """
    pred_df = pd.read_sql(pred_query, engine)
    pred_df['time'] = pd.to_datetime(pred_df['time'])
    print(f"    ✅ {len(pred_df):,} predictions loaded")
    
    # Load regimes
    print("  Loading market_regimes...")
    regime_query = """
    SELECT 
        time, symbol, regime_label
    FROM market_regimes
    WHERE time >= '2022-01-01'
    ORDER BY symbol, time
    """
    regime_df = pd.read_sql(regime_query, engine)
    regime_df['time'] = pd.to_datetime(regime_df['time'])
    print(f"    ✅ {len(regime_df):,} regimes loaded")
    
    print("✅ All data loaded successfully!\n")
    
    return market_df, pred_df, regime_df


# ============================================================================
# INDICATOR CALCULATIONS
# ============================================================================

def calculate_sma(prices, window):
    """Calculate Simple Moving Average."""
    return prices.rolling(window=window, min_periods=window).mean()


def calculate_atr(high, low, close, period=14):
    """Calculate Average True Range."""
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = abs(high - prev_close)
    tr3 = abs(low - prev_close)
    true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return true_range.rolling(window=period, min_periods=period).mean()


def prepare_data_with_indicators(market_df, pred_df, regime_df, sma_window):
    """
    Prepare merged dataset with indicators calculated for given SMA window.
    """
    # Calculate indicators per symbol
    indicator_dfs = []
    
    for symbol in market_df['symbol'].unique():
        symbol_df = market_df[market_df['symbol'] == symbol].copy()
        symbol_df = symbol_df.sort_values('time')
        
        # Calculate SMA
        symbol_df[f'sma_{sma_window}'] = calculate_sma(symbol_df['close'], sma_window)
        
        # Calculate ATR
        symbol_df['atr_14'] = calculate_atr(
            symbol_df['high'],
            symbol_df['low'],
            symbol_df['close'],
            period=14
        )
        
        indicator_dfs.append(symbol_df)
    
    market_with_indicators = pd.concat(indicator_dfs, ignore_index=True)
    
    # Merge with predictions
    merged = market_with_indicators.merge(
        pred_df[['time', 'symbol', 'prediction', 'confidence_score']],
        on=['time', 'symbol'],
        how='inner'
    )
    
    # Merge with regimes
    merged = merged.merge(
        regime_df[['time', 'symbol', 'regime_label']],
        on=['time', 'symbol'],
        how='left'
    )
    
    merged['regime_label'] = merged['regime_label'].fillna(1)
    
    # Drop rows with missing indicators
    merged = merged.dropna(subset=[f'sma_{sma_window}', 'atr_14'])
    
    return merged.sort_values(['time', 'symbol']).reset_index(drop=True)


# ============================================================================
# BACKTEST ENGINE
# ============================================================================

def run_backtest(data, min_confidence, sma_column, atr_stop_mult):
    """
    Run backtest with given parameters.
    
    Returns: dict with performance metrics
    """
    capital = INITIAL_CAPITAL
    open_positions = {}
    trades = []
    equity_curve = []
    peak_capital = INITIAL_CAPITAL
    max_drawdown = 0.0
    
    # Exit counters
    tp_exits = 0
    sl_exits = 0
    time_exits = 0
    
    # Get unique dates
    dates = sorted(data['time'].unique())
    
    for date in dates:
        today_data = data[data['time'] == date]
        
        # Check exit conditions for open positions
        for symbol in list(open_positions.keys()):
            symbol_data = today_data[today_data['symbol'] == symbol]
            
            if not symbol_data.empty:
                current_price = symbol_data.iloc[0]['close']
                pos = open_positions[symbol]
                pos['hold_days'] += 1
                
                # Check exits
                should_exit = False
                exit_reason = ""
                
                if current_price >= pos['take_profit']:
                    should_exit = True
                    exit_reason = "TakeProfit"
                    tp_exits += 1
                elif current_price <= pos['stop_loss']:
                    should_exit = True
                    exit_reason = "StopLoss"
                    sl_exits += 1
                elif pos['hold_days'] >= MAX_HOLD_DAYS:
                    should_exit = True
                    exit_reason = "TimeExit"
                    time_exits += 1
                
                if should_exit:
                    # Calculate P&L
                    exit_value = pos['shares'] * current_price
                    entry_value = pos['shares'] * pos['entry_price']
                    gross_pnl = exit_value - entry_value
                    
                    # Costs
                    exit_commission = exit_value * COMMISSION_PCT
                    exit_slippage = exit_value * SLIPPAGE_PCT
                    total_costs = pos['total_entry_costs'] + exit_commission + exit_slippage
                    
                    net_pnl = gross_pnl - total_costs
                    
                    # Update capital
                    capital += exit_value - exit_commission - exit_slippage
                    
                    # Record trade
                    trades.append({
                        'symbol': symbol,
                        'entry_date': pos['entry_date'],
                        'exit_date': date,
                        'net_pnl': net_pnl,
                        'exit_reason': exit_reason
                    })
                    
                    del open_positions[symbol]
        
        # Look for new entry signals - avoid copy() for speed
        bullish_signals = today_data.loc[
            (today_data['prediction'] == 1) &
            (today_data['confidence_score'] >= min_confidence) &
            (today_data['close'] >= today_data[sma_column]) &
            (~today_data['regime_label'].isin([2, 3])) &
            (today_data['atr_14'].notna()) &
            (today_data['atr_14'] > 0)
        ]
        
        for idx in range(len(bullish_signals)):
            row = bullish_signals.iloc[idx]
            symbol = row['symbol']
            
            # Skip if already in position
            if symbol in open_positions:
                continue
            
            # ALL GATES PASSED - Open position
            entry_price = row['close']
            atr = row['atr_14']
            
            position_value = capital * POSITION_SIZE_PCT
            shares = int(position_value / entry_price)
            
            if shares <= 0:
                continue
            
            actual_position_value = shares * entry_price
            commission = actual_position_value * COMMISSION_PCT
            slippage = actual_position_value * SLIPPAGE_PCT
            total_cost = actual_position_value + commission + slippage
            
            if total_cost > capital:
                continue
            
            capital -= total_cost
            
            # ATR-based stops
            stop_loss = entry_price - (atr_stop_mult * atr)
            take_profit = entry_price + (ATR_TP_MULTIPLIER * atr)
            
            open_positions[symbol] = {
                'entry_date': date,
                'entry_price': entry_price,
                'shares': shares,
                'stop_loss': stop_loss,
                'take_profit': take_profit,
                'hold_days': 0,
                'total_entry_costs': commission + slippage
            }
        
        # Update equity curve
        open_positions_value = sum(
            pos['shares'] * pos['entry_price']
            for pos in open_positions.values()
        )
        total_equity = capital + open_positions_value
        equity_curve.append({'date': date, 'equity': total_equity})
        
        # Update drawdown
        if total_equity > peak_capital:
            peak_capital = total_equity
        drawdown_pct = ((peak_capital - total_equity) / peak_capital) * 100
        if drawdown_pct > max_drawdown:
            max_drawdown = drawdown_pct
    
    # Close remaining positions
    if open_positions:
        last_date = dates[-1]
        last_data = data[data['time'] == last_date]
        
        for symbol in list(open_positions.keys()):
            symbol_data = last_data[last_data['symbol'] == symbol]
            if not symbol_data.empty:
                final_price = symbol_data.iloc[0]['close']
                pos = open_positions[symbol]
                
                exit_value = pos['shares'] * final_price
                entry_value = pos['shares'] * pos['entry_price']
                gross_pnl = exit_value - entry_value
                
                exit_commission = exit_value * COMMISSION_PCT
                exit_slippage = exit_value * SLIPPAGE_PCT
                net_pnl = gross_pnl - (pos['total_entry_costs'] + exit_commission + exit_slippage)
                
                capital += exit_value - exit_commission - exit_slippage
                
                trades.append({
                    'symbol': symbol,
                    'entry_date': pos['entry_date'],
                    'exit_date': last_date,
                    'net_pnl': net_pnl,
                    'exit_reason': 'EndOfBacktest'
                })
    
    # Calculate final metrics
    final_capital = capital
    total_return_pct = ((final_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL) * 100
    
    n_trades = len(trades)
    winning_trades = sum(1 for t in trades if t['net_pnl'] > 0)
    losing_trades = sum(1 for t in trades if t['net_pnl'] <= 0)
    win_rate_pct = (winning_trades / max(n_trades, 1)) * 100
    
    total_profit = sum(t['net_pnl'] for t in trades if t['net_pnl'] > 0)
    total_loss = abs(sum(t['net_pnl'] for t in trades if t['net_pnl'] <= 0))
    profit_factor = total_profit / max(total_loss, 0.01)
    
    # Sharpe ratio
    if len(equity_curve) > 1:
        equity_df = pd.DataFrame(equity_curve)
        equity_df['returns'] = equity_df['equity'].pct_change()
        mean_return = equity_df['returns'].mean()
        std_return = equity_df['returns'].std()
        sharpe = (mean_return / max(std_return, 0.0001)) * np.sqrt(252) if std_return > 0 else 0
    else:
        sharpe = 0
    
    return {
        'total_return_pct': total_return_pct,
        'final_capital': final_capital,
        'total_trades': n_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate_pct': win_rate_pct,
        'max_drawdown_pct': max_drawdown,
        'profit_factor': profit_factor,
        'sharpe_ratio': sharpe,
        'tp_exits': tp_exits,
        'sl_exits': sl_exits,
        'time_exits': time_exits
    }


# ============================================================================
# OPTIMIZATION LOOP
# ============================================================================

def run_optimization(market_df, pred_df, regime_df):
    """Run grid search optimization."""
    print("🚀 Starting Grid Search Optimization...\n")
    print("=" * 80)
    
    # Generate all parameter combinations
    param_combinations = list(product(CONFIDENCE_LEVELS, TREND_WINDOWS, ATR_STOPS))
    total_combos = len(param_combinations)
    
    results = []
    
    for idx, (min_conf, sma_window, atr_stop) in enumerate(param_combinations, 1):
        print(f"📊 Testing Combo {idx}/{total_combos}: "
              f"Conf={min_conf:.2f}, SMA={sma_window}, ATR_Stop={atr_stop:.1f}x", end=" ... ")
        
        try:
            # Prepare data with this SMA window
            data = prepare_data_with_indicators(market_df, pred_df, regime_df, sma_window)
            sma_column = f'sma_{sma_window}'
            
            # Run backtest
            metrics = run_backtest(data, min_conf, sma_column, atr_stop)
            
            # Store results
            result = {
                'combo_id': idx,
                'min_confidence': min_conf,
                'sma_window': sma_window,
                'atr_stop_mult': atr_stop,
                **metrics
            }
            results.append(result)
            
            print(f"✅ Return: {metrics['total_return_pct']:>6.2f}%, "
                  f"Trades: {metrics['total_trades']:>3}, "
                  f"Win Rate: {metrics['win_rate_pct']:>5.1f}%")
        
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
            results.append({
                'combo_id': idx,
                'min_confidence': min_conf,
                'sma_window': sma_window,
                'atr_stop_mult': atr_stop,
                'total_return_pct': -999,
                'error': str(e)
            })
    
    print("=" * 80)
    print("\n✅ Grid Search Complete!\n")
    
    return pd.DataFrame(results)


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function."""
    start_time = datetime.now()
    
    # Load all data once
    market_df, pred_df, regime_df = load_all_data()
    
    # Run optimization
    results_df = run_optimization(market_df, pred_df, regime_df)
    
    # Sort by total return
    results_df = results_df.sort_values('total_return_pct', ascending=False)
    
    # Print top 3 configurations
    print("=" * 80)
    print("🏆 TOP 3 CONFIGURATIONS (by Total Return)")
    print("=" * 80)
    
    for i, (_, row) in enumerate(results_df.head(3).iterrows(), 1):
        print(f"\n#{i} RANK")
        print("-" * 40)
        print(f"  Confidence Threshold: {row['min_confidence']:.2f}")
        print(f"  SMA Window:           {int(row['sma_window'])}")
        print(f"  ATR Stop Multiplier:  {row['atr_stop_mult']:.1f}x")
        print(f"  ATR TP Multiplier:    {ATR_TP_MULTIPLIER:.1f}x")
        print()
        print(f"  Total Return:         {row['total_return_pct']:.2f}%")
        print(f"  Final Capital:        ${row['final_capital']:,.2f}")
        print(f"  Total Trades:         {int(row['total_trades'])}")
        print(f"  Win Rate:             {row['win_rate_pct']:.2f}%")
        print(f"  Max Drawdown:         {row['max_drawdown_pct']:.2f}%")
        print(f"  Profit Factor:        {row['profit_factor']:.2f}")
        print(f"  Sharpe Ratio:         {row['sharpe_ratio']:.2f}")
        print()
        print(f"  Exit Breakdown:")
        print(f"    Take Profit:        {int(row['tp_exits'])} ({row['tp_exits']/max(row['total_trades'], 1)*100:.1f}%)")
        print(f"    Stop Loss:          {int(row['sl_exits'])} ({row['sl_exits']/max(row['total_trades'], 1)*100:.1f}%)")
        print(f"    Time Exits:         {int(row['time_exits'])} ({row['time_exits']/max(row['total_trades'], 1)*100:.1f}%)")
    
    # Save full results to CSV
    output_dir = os.path.join('..', 'results')
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, 'optimization_results.csv')
    results_df.to_csv(output_file, index=False)
    
    print("\n" + "=" * 80)
    print(f"💾 Full results saved to: {output_file}")
    print(f"📊 Total combinations tested: {len(results_df)}")
    
    # Summary statistics
    print("\n📈 OPTIMIZATION SUMMARY:")
    print("-" * 40)
    print(f"  Best Return:          {results_df['total_return_pct'].max():.2f}%")
    print(f"  Worst Return:         {results_df['total_return_pct'].min():.2f}%")
    print(f"  Mean Return:          {results_df['total_return_pct'].mean():.2f}%")
    print(f"  Median Return:        {results_df['total_return_pct'].median():.2f}%")
    print(f"  Std Dev:              {results_df['total_return_pct'].std():.2f}%")
    
    # Execution time
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    print(f"\n⏱️ Total execution time: {duration:.1f} seconds ({duration/60:.1f} minutes)")
    print("=" * 80 + "\n")
    
    print("✅ Optimization complete! Use the top configurations for live trading.\n")


if __name__ == "__main__":
    main()
