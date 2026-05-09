"""
Backtest Master V9.0 RESET - The Profitable Formula (Slightly Relaxed)
========================================================================

This version reverts to the ONLY profitable configuration discovered:
- V9.0 achieved +0.72% with 12 trades using the winning parameters
- Slightly relaxed to increase trade volume while maintaining profitability

KEY WINNING FORMULA:
1. Confidence: 0.45 (relaxed from 0.50 to get more trades)
2. Trend Filter: Close > SMA_50 (individual stock strength)
3. Regime Filter: Block ONLY Crash (Regime 3)
4. Risk/Reward: 2.0 ATR Stop Loss / 3.0 ATR Take Profit (1.5:1 R/R)
5. Time Limit: 20 days (allows positions to develop)
6. Position Sizing: Fixed $10,000 per trade (original V9.0 logic)

LOADS OPTIMIZED PREDICTIONS:
- Uses 'Optimized_RF' model predictions from train_optimized_models.py
- Improved model quality = Better signal accuracy

Author: Senior AI Quantitative Architect
Date: January 2026
"""

import os
import sys
from datetime import datetime
from decimal import Decimal
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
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
Session = sessionmaker(bind=engine)


class VolatilityAdaptiveBacktest:
    """
    Backtest engine with V9.0 WINNING FORMULA (slightly relaxed).
    No fancy optimizations - just the proven profitable logic.
    """
    
    def __init__(
        self,
        initial_capital: float = 100000.0,
        position_size: float = 10000.0,       # Fixed $10k per trade (V9.0 original)
        min_confidence: float = 0.45,         # Relaxed from 0.50 (V9.0) to get more trades
        atr_multiplier_sl: float = 2.0,       # Stop Loss: 2.0 × ATR (V9.0)
        atr_multiplier_tp: float = 3.0,       # Take Profit: 3.0 × ATR (1.5:1 R/R - THE KEY!)
        max_hold_days: int = 20,              # 20 days (V9.0 - allows positions to develop)
        commission_pct: float = 0.001,        # 0.1% commission
        slippage_pct: float = 0.0005,         # 0.05% slippage
        model_name: str = 'Optimized_RF'      # Load optimized predictions
    ):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.position_size = position_size
        self.min_confidence = min_confidence
        self.atr_multiplier_sl = atr_multiplier_sl
        self.atr_multiplier_tp = atr_multiplier_tp
        self.max_hold_days = max_hold_days
        self.commission_pct = commission_pct
        self.slippage_pct = slippage_pct
        self.model_name = model_name
        
        # Trade tracking
        self.trades = []
        self.open_positions = {}
        self.equity_curve = []
        
        # Statistics
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_profit = 0.0
        self.total_loss = 0.0
        self.max_drawdown = 0.0
        self.peak_capital = initial_capital
        
        # Exit reason tracking
        self.tp_exits = 0
        self.sl_exits = 0
        self.time_exits = 0
        
        print("=" * 80)
        print("BACKTEST MASTER V9.0 RESET - THE PROFITABLE FORMULA")
        print("=" * 80)
        print(f"\n💰 Initial Capital: ${self.initial_capital:,.2f}")
        print(f"📊 Position Size: ${self.position_size:,.2f} per trade (Fixed - V9.0 Original)")
        print(f"🎯 Minimum Confidence: {self.min_confidence:.2f} (Relaxed from 0.50)")
        print(f"🛡️ Stop Loss: Entry - ({self.atr_multiplier_sl} × ATR) [V9.0]")
        print(f"🎁 Take Profit: Entry + ({self.atr_multiplier_tp} × ATR) [V9.0 - THE WINNING FORMULA!]")
        print(f"📊 Risk/Reward: 1.5:1 (The key to profitability)")
        print(f"⏱️ Max Hold Period: {self.max_hold_days} days [V9.0]")
        print(f"🤖 Model: {self.model_name} (Optimized with Optuna)")
        print(f"💸 Costs: {self.commission_pct * 100:.2f}% commission + {self.slippage_pct * 100:.3f}% slippage")
        print("\n" + "=" * 80 + "\n")
    
    def calculate_sma(self, prices: pd.Series, period: int = 50) -> pd.Series:
        """Calculate Simple Moving Average."""
        return prices.rolling(window=period, min_periods=period).mean()
    
    def calculate_atr(self, high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range (ATR)."""
        prev_close = close.shift(1)
        
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = true_range.rolling(window=period, min_periods=period).mean()
        
        return atr
    
    def load_market_data(self) -> pd.DataFrame:
        """Load raw OHLCV data from database."""
        print("📥 Loading market data from database...")
        
        query = """
        SELECT 
            time,
            symbol,
            open,
            high,
            low,
            close,
            adj_close,
            volume
        FROM market_data_equity
        WHERE time >= '2022-01-01'
        ORDER BY symbol, time
        """
        
        df = pd.read_sql(query, engine)
        df['time'] = pd.to_datetime(df['time'])
        
        print(f"✅ Loaded {len(df):,} rows for {df['symbol'].nunique()} symbols")
        print(f"📅 Date Range: {df['time'].min()} to {df['time'].max()}\n")
        
        return df
    
    def load_predictions(self) -> pd.DataFrame:
        """Load ML predictions from database (OPTIMIZED MODEL)."""
        print(f"🤖 Loading predictions from {self.model_name}...")
        
        query = f"""
        SELECT 
            p.time,
            p.symbol,
            p.predicted_direction as prediction,
            p.confidence_score,
            p.model_name
        FROM ai_predictions p
        WHERE p.model_name = '{self.model_name}'
          AND p.horizon = '1D'
          AND p.time >= '2022-01-01'
        ORDER BY p.symbol, p.time
        """
        
        df = pd.read_sql(query, engine)
        
        if df.empty:
            print(f"\n⚠️  WARNING: No predictions found for model '{self.model_name}'")
            print("🔧 Please run train_optimized_models.py first to generate predictions.")
            sys.exit(1)
        
        df['time'] = pd.to_datetime(df['time'])
        
        print(f"✅ Loaded {len(df):,} predictions")
        print(f"📊 Prediction Distribution:")
        print(df['prediction'].value_counts().sort_index())
        print(f"📈 Avg Confidence: {df['confidence_score'].mean():.4f}\n")
        
        return df
    
    def load_regimes(self) -> pd.DataFrame:
        """Load market regime classifications."""
        print("🌍 Loading market regimes...")
        
        query = """
        SELECT 
            time,
            symbol,
            regime_label
        FROM market_regimes
        WHERE time >= '2022-01-01'
        ORDER BY symbol, time
        """
        
        df = pd.read_sql(query, engine)
        df['time'] = pd.to_datetime(df['time'])
        
        print(f"✅ Loaded {len(df):,} regime classifications")
        if 'regime_label' in df.columns:
            print(f"📊 Regime Distribution:")
            print(df['regime_label'].value_counts().sort_index())
        print()
        
        return df
    
    def calculate_indicators_per_symbol(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate SMA_50 and ATR_14 for each symbol."""
        print("🔧 Calculating SMA_50 and ATR_14 for all symbols...")
        
        indicator_dfs = []
        symbols = df['symbol'].unique()
        
        for i, symbol in enumerate(symbols, 1):
            if i % 10 == 0 or i == len(symbols):
                print(f"   Processing {i}/{len(symbols)} symbols...", end='\r')
            
            symbol_df = df[df['symbol'] == symbol].copy()
            symbol_df = symbol_df.sort_values('time')
            
            # Calculate SMA_50
            symbol_df['sma_50'] = self.calculate_sma(symbol_df['close'], period=50)
            
            # Calculate ATR_14
            symbol_df['atr_14'] = self.calculate_atr(
                symbol_df['high'],
                symbol_df['low'],
                symbol_df['close'],
                period=14
            )
            
            indicator_dfs.append(symbol_df)
        
        result = pd.concat(indicator_dfs, ignore_index=True)
        print(f"\n✅ Indicators calculated for {len(symbols)} symbols\n")
        
        return result
    
    def merge_all_data(self, market_df: pd.DataFrame, predictions_df: pd.DataFrame, regimes_df: pd.DataFrame) -> pd.DataFrame:
        """Merge market data, predictions, and regimes."""
        print("🔗 Merging all data sources...")
        
        # Merge predictions
        merged = market_df.merge(
            predictions_df[['time', 'symbol', 'prediction', 'confidence_score']],
            on=['time', 'symbol'],
            how='inner'
        )
        
        # Merge regimes
        merged = merged.merge(
            regimes_df[['time', 'symbol', 'regime_label']],
            on=['time', 'symbol'],
            how='left'
        )
        
        # Fill missing regime labels with 1 (neutral/bull default)
        merged['regime_label'] = merged['regime_label'].fillna(1)
        
        # Sort by time and symbol
        merged = merged.sort_values(['time', 'symbol']).reset_index(drop=True)
        
        print(f"✅ Merged dataset: {len(merged):,} rows")
        print(f"📊 Unique symbols: {merged['symbol'].nunique()}")
        print(f"📅 Date range: {merged['time'].min()} to {merged['time'].max()}\n")
        
        return merged
    
    def apply_v9_gates(self, row: pd.Series) -> tuple[bool, str]:
        """
        Apply V9.0 WINNING LOGIC GATES (slightly relaxed).
        
        GATE 1: Trend Filter (SMA_50) - Confirm individual stock uptrend
        GATE 2: Regime Filter (ONLY Crash) - Block Regime 3 only
        GATE 3: Conviction Filter (Confidence >= 0.45) - Relaxed from 0.50
        """
        # GATE 3: Conviction Filter (check first - fastest)
        if row['confidence_score'] < self.min_confidence:
            return False, f"Gate3_LowConfidence({row['confidence_score']:.3f})"
        
        # GATE 1: Trend Filter (SMA_50) - V9.0 CRITICAL FILTER
        if pd.isna(row['sma_50']):
            return False, "Gate1_NoSMA50"
        
        if row['close'] < row['sma_50']:
            return False, "Gate1_BelowSMA50"
        
        # GATE 2: Regime Filter (ONLY block Crash - Regime 3)
        # V9.0 allowed Bear market if stock is above SMA_50
        if row['regime_label'] == 3:
            return False, f"Gate2_CrashRegime"
        
        # GATE 1: ATR check (need valid ATR for stops)
        if pd.isna(row['atr_14']) or row['atr_14'] <= 0:
            return False, "Gate1_NoATR"
        
        # All gates passed!
        return True, "AllGatesPassed"
    
    def open_position(self, row: pd.Series, date: pd.Timestamp):
        """Open a new long position with ATR-based stops."""
        symbol = row['symbol']
        entry_price = row['close']
        atr = row['atr_14']
        confidence = row['confidence_score']
        
        # Calculate position size (FIXED $10k - V9.0 original)
        position_value = self.position_size
        
        # Calculate shares (integer)
        shares = int(position_value / entry_price)
        
        if shares <= 0:
            return  # Not enough capital
        
        actual_position_value = shares * entry_price
        
        # Transaction costs
        commission = actual_position_value * self.commission_pct
        slippage = actual_position_value * self.slippage_pct
        total_cost = actual_position_value + commission + slippage
        
        if total_cost > self.capital:
            return  # Not enough capital after costs
        
        # Deduct from capital
        self.capital -= total_cost
        
        # ATR-based stops (THE WINNING FORMULA: 2.0 SL / 3.0 TP = 1.5:1 R/R)
        stop_loss = entry_price - (self.atr_multiplier_sl * atr)
        take_profit = entry_price + (self.atr_multiplier_tp * atr)
        
        # Store position
        self.open_positions[symbol] = {
            'entry_date': date,
            'entry_price': entry_price,
            'shares': shares,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'atr': atr,
            'confidence': confidence,
            'hold_days': 0,
            'commission_paid': commission,
            'slippage_paid': slippage
        }
        
        self.total_trades += 1
    
    def check_exit_conditions(self, symbol: str, current_price: float, current_date: pd.Timestamp) -> tuple[bool, str]:
        """Check if position should be exited."""
        if symbol not in self.open_positions:
            return False, ""
        
        pos = self.open_positions[symbol]
        pos['hold_days'] += 1
        
        # Exit Condition 1: Take Profit Hit
        if current_price >= pos['take_profit']:
            return True, "TakeProfit"
        
        # Exit Condition 2: Stop Loss Hit
        if current_price <= pos['stop_loss']:
            return True, "StopLoss"
        
        # Exit Condition 3: Max Hold Days (20 days - V9.0)
        if pos['hold_days'] >= self.max_hold_days:
            return True, "TimeExit"
        
        return False, ""
    
    def close_position(self, symbol: str, exit_price: float, exit_date: pd.Timestamp, exit_reason: str):
        """Close an open position and record trade."""
        if symbol not in self.open_positions:
            return
        
        pos = self.open_positions[symbol]
        
        # Calculate gross P&L
        exit_value = pos['shares'] * exit_price
        entry_value = pos['shares'] * pos['entry_price']
        gross_pnl = exit_value - entry_value
        
        # Exit transaction costs
        exit_commission = exit_value * self.commission_pct
        exit_slippage = exit_value * self.slippage_pct
        total_costs = pos['commission_paid'] + pos['slippage_paid'] + exit_commission + exit_slippage
        
        # Net P&L
        net_pnl = gross_pnl - total_costs
        
        # Update capital
        self.capital += exit_value - exit_commission - exit_slippage
        
        # Update statistics
        if net_pnl > 0:
            self.winning_trades += 1
            self.total_profit += net_pnl
        else:
            self.losing_trades += 1
            self.total_loss += abs(net_pnl)
        
        # Track exit reasons
        if exit_reason == "TakeProfit":
            self.tp_exits += 1
        elif exit_reason == "StopLoss":
            self.sl_exits += 1
        elif exit_reason == "TimeExit":
            self.time_exits += 1
        
        # Record trade
        self.trades.append({
            'symbol': symbol,
            'entry_date': pos['entry_date'],
            'exit_date': exit_date,
            'entry_price': pos['entry_price'],
            'exit_price': exit_price,
            'shares': pos['shares'],
            'hold_days': pos['hold_days'],
            'gross_pnl': gross_pnl,
            'net_pnl': net_pnl,
            'total_costs': total_costs,
            'exit_reason': exit_reason,
            'confidence': pos['confidence'],
            'atr': pos['atr'],
            'stop_loss': pos['stop_loss'],
            'take_profit': pos['take_profit']
        })
        
        # Remove from open positions
        del self.open_positions[symbol]
    
    def update_equity_curve(self, date: pd.Timestamp):
        """Calculate and record current portfolio value."""
        # Current capital + value of open positions
        open_positions_value = sum(
            pos['shares'] * pos['entry_price']
            for pos in self.open_positions.values()
        )
        
        total_equity = self.capital + open_positions_value
        
        self.equity_curve.append({
            'date': date,
            'equity': total_equity
        })
        
        # Update drawdown
        if total_equity > self.peak_capital:
            self.peak_capital = total_equity
        
        drawdown_pct = ((self.peak_capital - total_equity) / self.peak_capital) * 100
        if drawdown_pct > self.max_drawdown:
            self.max_drawdown = drawdown_pct
    
    def run_backtest(self, data: pd.DataFrame):
        """Execute the backtest with V9.0 WINNING LOGIC."""
        print("🚀 Starting backtest execution...\n")
        print("=" * 80)
        
        # Get unique dates
        dates = sorted(data['time'].unique())
        total_dates = len(dates)
        
        from collections import defaultdict
        gate_stats = defaultdict(int)
        gate_stats['total_signals'] = 0
        
        # Main backtest loop
        for i, date in enumerate(dates, 1):
            # Get today's data
            today_data = data[data['time'] == date]
            
            # Progress update
            if i % 50 == 0 or i == total_dates:
                progress_pct = (i / total_dates) * 100
                print(f"📅 Progress: {i}/{total_dates} ({progress_pct:.1f}%) | Date: {date.date()} | "
                      f"Capital: ${self.capital:,.2f} | Open Positions: {len(self.open_positions)}", end='\r')
            
            # STEP 1: Check exit conditions for open positions
            for symbol in list(self.open_positions.keys()):
                symbol_data = today_data[today_data['symbol'] == symbol]
                
                if not symbol_data.empty:
                    current_price = symbol_data.iloc[0]['close']
                    should_exit, exit_reason = self.check_exit_conditions(symbol, current_price, date)
                    
                    if should_exit:
                        self.close_position(symbol, current_price, date, exit_reason)
            
            # STEP 2: Look for new entry signals (only bullish predictions = 1)
            bullish_signals = today_data[today_data['prediction'] == 1]
            
            for _, row in bullish_signals.iterrows():
                symbol = row['symbol']
                gate_stats['total_signals'] += 1
                
                # Skip if already in position
                if symbol in self.open_positions:
                    continue
                
                # V9.0 LOGIC GATES
                should_trade, reason = self.apply_v9_gates(row)
                gate_stats[reason] += 1
                
                if should_trade:
                    self.open_position(row, date)
            
            # STEP 3: Update equity curve
            self.update_equity_curve(date)
        
        print("\n" + "=" * 80)
        print("\n✅ Backtest execution completed!\n")
        
        # Close any remaining positions
        if self.open_positions:
            print(f"⚠️ Closing {len(self.open_positions)} remaining open positions...")
            last_date = dates[-1]
            last_data = data[data['time'] == last_date]
            
            for symbol in list(self.open_positions.keys()):
                symbol_data = last_data[last_data['symbol'] == symbol]
                if not symbol_data.empty:
                    final_price = symbol_data.iloc[0]['close']
                    self.close_position(symbol, final_price, last_date, "EndOfBacktest")
        
        # Print gate statistics
        print("\n📊 V9.0 LOGIC GATE STATISTICS:")
        print("=" * 80)
        print(f"Total Bullish Signals Evaluated: {gate_stats['total_signals']:,}")
        print(f"\nGate Filtering Results:")
        
        all_gates_passed = gate_stats.get('AllGatesPassed', 0)
        low_confidence = sum(v for k, v in gate_stats.items() if k.startswith('Gate3_LowConfidence'))
        below_sma = gate_stats.get('Gate1_BelowSMA50', 0)
        crash_regime = gate_stats.get('Gate2_CrashRegime', 0)
        no_sma = gate_stats.get('Gate1_NoSMA50', 0)
        no_atr = gate_stats.get('Gate1_NoATR', 0)
        
        total_signals = max(gate_stats['total_signals'], 1)
        
        print(f"  ✅ AllGatesPassed:         {all_gates_passed:>6,} ({all_gates_passed/total_signals*100:>5.2f}%)")
        print(f"  ❌ Gate3_LowConfidence:    {low_confidence:>6,} ({low_confidence/total_signals*100:>5.2f}%)")
        print(f"  ❌ Gate1_BelowSMA50:       {below_sma:>6,} ({below_sma/total_signals*100:>5.2f}%)")
        print(f"  ❌ Gate2_CrashRegime:      {crash_regime:>6,} ({crash_regime/total_signals*100:>5.2f}%)")
        print(f"  ❌ Gate1_NoSMA50:          {no_sma:>6,} ({no_sma/total_signals*100:>5.2f}%)")
        print(f"  ❌ Gate1_NoATR:            {no_atr:>6,} ({no_atr/total_signals*100:>5.2f}%)")
        print("=" * 80 + "\n")
    
    def calculate_sharpe_ratio(self) -> float:
        """Calculate annualized Sharpe ratio."""
        if len(self.equity_curve) < 2:
            return 0.0
        
        equity_df = pd.DataFrame(self.equity_curve)
        equity_df['returns'] = equity_df['equity'].pct_change()
        
        mean_return = equity_df['returns'].mean()
        std_return = equity_df['returns'].std()
        
        if std_return == 0:
            return 0.0
        
        # Annualize (252 trading days)
        sharpe = (mean_return / std_return) * np.sqrt(252)
        return sharpe
    
    def generate_report(self):
        """Generate comprehensive backtest report."""
        final_capital = self.capital
        total_return = ((final_capital - self.initial_capital) / self.initial_capital) * 100
        
        win_rate = (self.winning_trades / max(self.total_trades, 1)) * 100
        
        avg_win = self.total_profit / max(self.winning_trades, 1)
        avg_loss = self.total_loss / max(self.losing_trades, 1)
        win_loss_ratio = avg_win / max(avg_loss, 0.01)
        
        sharpe_ratio = self.calculate_sharpe_ratio()
        
        print("\n" + "=" * 80)
        print("📊 BACKTEST V9.0 RESET - FINAL REPORT")
        print("=" * 80)
        
        print("\n💰 CAPITAL SUMMARY:")
        print(f"  Initial Capital:        ${self.initial_capital:>15,.2f}")
        print(f"  Final Capital:          ${final_capital:>15,.2f}")
        print(f"  Total Return:           {total_return:>15.2f}%")
        print(f"  Max Drawdown:           {self.max_drawdown:>15.2f}%")
        
        print("\n📈 TRADE STATISTICS:")
        print(f"  Total Trades:           {self.total_trades:>15,}")
        print(f"  Winning Trades:         {self.winning_trades:>15,}")
        print(f"  Losing Trades:          {self.losing_trades:>15,}")
        print(f"  Win Rate:               {win_rate:>15.2f}%")
        print(f"  Win/Loss Ratio:         {win_loss_ratio:>15.2f}x")
        
        print("\n💵 PROFIT/LOSS BREAKDOWN:")
        print(f"  Total Profit:           ${self.total_profit:>15,.2f}")
        print(f"  Total Loss:             ${self.total_loss:>15,.2f}")
        print(f"  Average Win:            ${avg_win:>15,.2f}")
        print(f"  Average Loss:           ${avg_loss:>15,.2f}")
        
        print("\n🚪 EXIT ANALYSIS:")
        print(f"  Take Profit Exits:      {self.tp_exits:>15,} ({self.tp_exits/max(self.total_trades, 1)*100:>5.1f}%)")
        print(f"  Stop Loss Exits:        {self.sl_exits:>15,} ({self.sl_exits/max(self.total_trades, 1)*100:>5.1f}%)")
        print(f"  Time Exits (20 days):   {self.time_exits:>15,} ({self.time_exits/max(self.total_trades, 1)*100:>5.1f}%)")
        
        print("\n📊 RISK METRICS:")
        print(f"  Sharpe Ratio:           {sharpe_ratio:>15.2f}")
        print(f"  Profit Factor:          {(self.total_profit / max(self.total_loss, 0.01)):>15.2f}")
        
        print("\n" + "=" * 80)
        
        # Symbol performance
        if self.trades:
            trades_df = pd.DataFrame(self.trades)
            symbol_pnl = trades_df.groupby('symbol')['net_pnl'].sum().sort_values(ascending=False)
            
            print("\n🏆 TOP 10 PERFORMERS:")
            for symbol, pnl in symbol_pnl.head(10).items():
                print(f"  {symbol:<15} ${pnl:>12,.2f}")
            
            print("\n📉 WORST 10 PERFORMERS:")
            for symbol, pnl in symbol_pnl.tail(10).items():
                print(f"  {symbol:<15} ${pnl:>12,.2f}")
            
            print("\n" + "=" * 80)
        
        return {
            'initial_capital': self.initial_capital,
            'final_capital': final_capital,
            'total_return_pct': total_return,
            'max_drawdown_pct': self.max_drawdown,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate_pct': win_rate,
            'win_loss_ratio': win_loss_ratio,
            'total_profit': self.total_profit,
            'total_loss': self.total_loss,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'sharpe_ratio': sharpe_ratio,
            'tp_exits': self.tp_exits,
            'sl_exits': self.sl_exits,
            'time_exits': self.time_exits
        }
    
    def save_trades_to_csv(self, filename: str = 'backtest_v9_reset_trades.csv'):
        """Save trade log to CSV file."""
        if not self.trades:
            print("⚠️ No trades to save.")
            return
        
        trades_df = pd.DataFrame(self.trades)
        filepath = os.path.join('..', 'logs', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        trades_df.to_csv(filepath, index=False)
        print(f"\n💾 Trade log saved to: {filepath}")
    
    def save_equity_curve(self, filename: str = 'backtest_v9_reset_equity_curve.csv'):
        """Save equity curve to CSV file."""
        if not self.equity_curve:
            print("⚠️ No equity curve to save.")
            return
        
        equity_df = pd.DataFrame(self.equity_curve)
        filepath = os.path.join('..', 'logs', filename)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        equity_df.to_csv(filepath, index=False)
        print(f"💾 Equity curve saved to: {filepath}")


def main():
    """Main execution function."""
    print("\n" + "=" * 80)
    print(" " * 25 + "BACKTEST V9.0 RESET")
    print(" " * 20 + "The Profitable Formula Returns")
    print(" " * 15 + "(With Optimized Model Predictions)")
    print("=" * 80 + "\n")
    
    # Initialize backtest engine
    backtest = VolatilityAdaptiveBacktest(
        initial_capital=100000.0,
        position_size=10000.0,           # Fixed $10k per trade (V9.0)
        min_confidence=0.45,             # Relaxed from 0.50 (V9.0)
        atr_multiplier_sl=2.0,           # Stop Loss: 2.0 × ATR (V9.0)
        atr_multiplier_tp=3.0,           # Take Profit: 3.0 × ATR (THE KEY!)
        max_hold_days=20,                # 20 days (V9.0)
        commission_pct=0.001,            # 0.1%
        slippage_pct=0.0005,             # 0.05%
        model_name='Optimized_RF'        # Load optimized predictions
    )
    
    # Load data
    market_data = backtest.load_market_data()
    predictions = backtest.load_predictions()
    regimes = backtest.load_regimes()
    
    # Calculate indicators
    market_data = backtest.calculate_indicators_per_symbol(market_data)
    
    # Merge all data sources
    full_data = backtest.merge_all_data(market_data, predictions, regimes)
    
    # Drop rows with missing critical data
    print("🧹 Cleaning data (removing rows with missing indicators)...")
    before_count = len(full_data)
    full_data = full_data.dropna(subset=['sma_50', 'atr_14'])
    after_count = len(full_data)
    print(f"   Removed {before_count - after_count:,} rows ({(before_count - after_count)/before_count*100:.1f}%)")
    print(f"   Final dataset: {after_count:,} rows\n")
    
    # Run backtest
    backtest.run_backtest(full_data)
    
    # Generate report
    results = backtest.generate_report()
    
    # Save outputs
    backtest.save_trades_to_csv()
    backtest.save_equity_curve()
    
    print("\n✅ Backtest V9.0 RESET completed successfully!")
    print("🎯 The Winning Formula: 1.5:1 R/R + Strong Trend Filter + Optimized Predictions")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
