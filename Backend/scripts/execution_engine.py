"""
EXECUTION ENGINE - The Hands of the AI Hedge Fund
=================================================
Executes trading decisions via paper trading with full portfolio management.

This script translates AI decisions into actual trades, tracks positions,
calculates P&L, and maintains portfolio state.

Features:
- Paper trading with realistic execution
- Position tracking (open/closed trades)
- P&L calculation and cash management
- Portfolio state queries
- Trade logging and history

Author: Senior Quantitative Architect
Date: January 2026
"""

import os
import sys
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / '.env')

# Third-party imports
try:
    import pandas as pd
    from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, Float, String, TIMESTAMP
    from sqlalchemy.dialects.postgresql import insert
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Install with: pip install pandas sqlalchemy psycopg2-binary")
    sys.exit(1)

# Configuration
DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"
INITIAL_CAPITAL = 100000.0  # $100k starting capital
POSITION_SIZE_PCT = 0.10    # 10% of capital per trade
MAX_POSITIONS = 10          # Maximum concurrent positions

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ExecutionEngine:
    """
    Paper trading execution engine.
    
    This is the 'Hands' of the hedge fund - it executes trades
    based on the Council's decisions.
    """
    
    def __init__(self, db_url: str = DATABASE_URL):
        """Initialize the execution engine."""
        self.db_url = db_url
        self.engine = create_engine(db_url)
        self._ensure_paper_trades_table()
        logger.info("✅ Execution engine initialized")
    
    def _ensure_paper_trades_table(self):
        """Create paper_trades table if it doesn't exist."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS paper_trades (
                        id SERIAL PRIMARY KEY,
                        time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        symbol TEXT NOT NULL,
                        action TEXT NOT NULL,  -- 'BUY', 'SELL', 'HOLD'
                        quantity INTEGER,
                        price FLOAT,
                        status TEXT NOT NULL,  -- 'OPEN', 'CLOSED', 'SKIPPED'
                        pnl FLOAT DEFAULT 0.0,
                        cash_balance FLOAT,
                        decision_confidence FLOAT,
                        decision_reasoning TEXT,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_paper_trades_symbol 
                    ON paper_trades(symbol);
                    
                    CREATE INDEX IF NOT EXISTS idx_paper_trades_status 
                    ON paper_trades(status);
                    
                    CREATE INDEX IF NOT EXISTS idx_paper_trades_time 
                    ON paper_trades(time);
                """))
                conn.commit()
                logger.info("✅ paper_trades table ready")
        except Exception as e:
            logger.error(f"❌ Failed to create paper_trades table: {e}")
            raise
    
    def get_portfolio_state(self) -> Dict:
        """
        Get current portfolio state.
        
        Returns:
            Dictionary with:
            - cash: Current cash balance
            - positions: List of open positions
            - total_value: Cash + position values
            - pnl: Total realized P&L
        """
        try:
            with self.engine.connect() as conn:
                # Get latest cash balance
                result = conn.execute(text("""
                    SELECT cash_balance 
                    FROM paper_trades 
                    WHERE cash_balance IS NOT NULL
                    ORDER BY time DESC 
                    LIMIT 1
                """))
                row = result.fetchone()
                cash = float(row[0]) if row else INITIAL_CAPITAL
                
                # Get open positions
                result = conn.execute(text("""
                    SELECT symbol, quantity, price, time
                    FROM paper_trades
                    WHERE status = 'OPEN'
                    ORDER BY time DESC
                """))
                positions = [
                    {
                        'symbol': row[0],
                        'quantity': row[1],
                        'entry_price': row[2],
                        'entry_time': row[3]
                    }
                    for row in result.fetchall()
                ]
                
                # Calculate position values (using latest prices)
                position_value = 0.0
                for pos in positions:
                    result = conn.execute(text("""
                        SELECT close 
                        FROM market_data_equity 
                        WHERE symbol = :symbol 
                        ORDER BY time DESC 
                        LIMIT 1
                    """), {'symbol': pos['symbol']})
                    row = result.fetchone()
                    if row:
                        current_price = float(row[0])
                        pos['current_price'] = current_price
                        pos['market_value'] = pos['quantity'] * current_price
                        pos['unrealized_pnl'] = (current_price - pos['entry_price']) * pos['quantity']
                        position_value += pos['market_value']
                
                # Calculate total realized P&L
                result = conn.execute(text("""
                    SELECT COALESCE(SUM(pnl), 0.0) as total_pnl
                    FROM paper_trades
                    WHERE status = 'CLOSED'
                """))
                total_pnl = float(result.fetchone()[0])
                
                return {
                    'cash': cash,
                    'positions': positions,
                    'position_value': position_value,
                    'total_value': cash + position_value,
                    'realized_pnl': total_pnl,
                    'unrealized_pnl': sum(p.get('unrealized_pnl', 0) for p in positions),
                    'num_positions': len(positions)
                }
        
        except Exception as e:
            logger.error(f"❌ Failed to get portfolio state: {e}")
            return {
                'cash': INITIAL_CAPITAL,
                'positions': [],
                'position_value': 0.0,
                'total_value': INITIAL_CAPITAL,
                'realized_pnl': 0.0,
                'unrealized_pnl': 0.0,
                'num_positions': 0
            }
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """Get latest price for a symbol."""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("""
                    SELECT close 
                    FROM market_data_equity 
                    WHERE symbol = :symbol 
                    ORDER BY time DESC 
                    LIMIT 1
                """), {'symbol': symbol})
                row = result.fetchone()
                return float(row[0]) if row else None
        except Exception as e:
            logger.error(f"❌ Failed to get price for {symbol}: {e}")
            return None
    
    def execute_buy(
        self, 
        symbol: str, 
        confidence: float, 
        reasoning: str
    ) -> Tuple[bool, str]:
        """
        Execute a BUY order.
        
        Args:
            symbol: Stock symbol
            confidence: Decision confidence (0-1)
            reasoning: Decision reasoning text
            
        Returns:
            (success, message) tuple
        """
        try:
            # Get portfolio state
            portfolio = self.get_portfolio_state()
            
            # Check if already holding position
            for pos in portfolio['positions']:
                if pos['symbol'] == symbol:
                    msg = f"⚠️  Already holding {symbol}, skipping BUY"
                    logger.warning(msg)
                    self._log_trade(symbol, 'HOLD', None, None, 'SKIPPED', 0.0, 
                                  portfolio['cash'], confidence, reasoning)
                    return False, msg
            
            # Check maximum positions limit
            if portfolio['num_positions'] >= MAX_POSITIONS:
                msg = f"⚠️  Maximum positions ({MAX_POSITIONS}) reached, skipping BUY"
                logger.warning(msg)
                self._log_trade(symbol, 'HOLD', None, None, 'SKIPPED', 0.0,
                              portfolio['cash'], confidence, reasoning)
                return False, msg
            
            # Get current price
            price = self.get_latest_price(symbol)
            if price is None:
                msg = f"❌ Could not get price for {symbol}"
                logger.error(msg)
                return False, msg
            
            # Calculate position size
            position_value = portfolio['cash'] * POSITION_SIZE_PCT
            quantity = int(position_value / price)
            
            if quantity == 0:
                msg = f"⚠️  Insufficient cash to buy {symbol} at ${price:.2f}"
                logger.warning(msg)
                return False, msg
            
            total_cost = quantity * price
            
            # Check if enough cash
            if total_cost > portfolio['cash']:
                msg = f"⚠️  Insufficient cash (need ${total_cost:.2f}, have ${portfolio['cash']:.2f})"
                logger.warning(msg)
                return False, msg
            
            # Execute trade
            new_cash = portfolio['cash'] - total_cost
            self._log_trade(symbol, 'BUY', quantity, price, 'OPEN', 0.0,
                          new_cash, confidence, reasoning)
            
            msg = f"✅ BUY {quantity} shares of {symbol} at ${price:.2f} (total: ${total_cost:.2f})"
            logger.info(msg)
            return True, msg
            
        except Exception as e:
            msg = f"❌ Failed to execute BUY for {symbol}: {e}"
            logger.error(msg)
            return False, msg
    
    def execute_sell(
        self, 
        symbol: str, 
        confidence: float, 
        reasoning: str
    ) -> Tuple[bool, str]:
        """
        Execute a SELL order.
        
        Args:
            symbol: Stock symbol
            confidence: Decision confidence (0-1)
            reasoning: Decision reasoning text
            
        Returns:
            (success, message) tuple
        """
        try:
            # Get portfolio state
            portfolio = self.get_portfolio_state()
            
            # Find open position
            position = None
            for pos in portfolio['positions']:
                if pos['symbol'] == symbol:
                    position = pos
                    break
            
            if position is None:
                msg = f"⚠️  No open position for {symbol}, skipping SELL"
                logger.warning(msg)
                self._log_trade(symbol, 'HOLD', None, None, 'SKIPPED', 0.0,
                              portfolio['cash'], confidence, reasoning)
                return False, msg
            
            # Get current price
            price = self.get_latest_price(symbol)
            if price is None:
                msg = f"❌ Could not get price for {symbol}"
                logger.error(msg)
                return False, msg
            
            # Calculate P&L
            quantity = position['quantity']
            entry_price = position['entry_price']
            pnl = (price - entry_price) * quantity
            proceeds = quantity * price
            
            # Execute trade
            new_cash = portfolio['cash'] + proceeds
            
            # Update original trade to CLOSED
            with self.engine.connect() as conn:
                conn.execute(text("""
                    UPDATE paper_trades 
                    SET status = 'CLOSED',
                        pnl = :pnl
                    WHERE symbol = :symbol 
                      AND status = 'OPEN'
                """), {'symbol': symbol, 'pnl': pnl})
                conn.commit()
            
            # Log SELL trade
            self._log_trade(symbol, 'SELL', quantity, price, 'CLOSED', pnl,
                          new_cash, confidence, reasoning)
            
            pnl_pct = (pnl / (entry_price * quantity)) * 100
            msg = f"✅ SELL {quantity} shares of {symbol} at ${price:.2f} (P&L: ${pnl:.2f}, {pnl_pct:+.2f}%)"
            logger.info(msg)
            return True, msg
            
        except Exception as e:
            msg = f"❌ Failed to execute SELL for {symbol}: {e}"
            logger.error(msg)
            return False, msg
    
    def execute_hold(
        self, 
        symbol: str, 
        confidence: float, 
        reasoning: str
    ) -> Tuple[bool, str]:
        """
        Log a HOLD decision (no action).
        
        Args:
            symbol: Stock symbol
            confidence: Decision confidence (0-1)
            reasoning: Decision reasoning text
            
        Returns:
            (success, message) tuple
        """
        try:
            portfolio = self.get_portfolio_state()
            self._log_trade(symbol, 'HOLD', None, None, 'SKIPPED', 0.0,
                          portfolio['cash'], confidence, reasoning)
            
            msg = f"⏸️  HOLD {symbol} (no action taken)"
            logger.info(msg)
            return True, msg
            
        except Exception as e:
            msg = f"❌ Failed to log HOLD for {symbol}: {e}"
            logger.error(msg)
            return False, msg
    
    def _log_trade(
        self, 
        symbol: str, 
        action: str, 
        quantity: Optional[int], 
        price: Optional[float],
        status: str, 
        pnl: float, 
        cash_balance: float,
        confidence: float,
        reasoning: str
    ):
        """Log trade to database."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO paper_trades 
                    (time, symbol, action, quantity, price, status, pnl, 
                     cash_balance, decision_confidence, decision_reasoning)
                    VALUES 
                    (NOW(), :symbol, :action, :quantity, :price, :status, :pnl,
                     :cash_balance, :confidence, :reasoning)
                """), {
                    'symbol': symbol,
                    'action': action,
                    'quantity': quantity,
                    'price': price,
                    'status': status,
                    'pnl': pnl,
                    'cash_balance': cash_balance,
                    'confidence': confidence,
                    'reasoning': reasoning
                })
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Failed to log trade: {e}")
    
    def execute_decision(self, decision: Dict) -> Tuple[bool, str]:
        """
        Execute a trading decision from The Council.
        
        Args:
            decision: Dictionary with:
                - symbol: Stock symbol
                - action: 'BUY', 'SELL', or 'HOLD'
                - confidence: 0.0-1.0
                - reasoning: Text explanation
                
        Returns:
            (success, message) tuple
        """
        symbol = decision.get('symbol')
        action = decision.get('action', 'HOLD').upper()
        confidence = decision.get('confidence', 0.5)
        reasoning = decision.get('reasoning', '')
        
        logger.info(f"\n{'='*60}")
        logger.info(f"EXECUTING DECISION FOR {symbol}")
        logger.info(f"Action: {action} | Confidence: {confidence:.2%}")
        logger.info(f"{'='*60}")
        
        if action == 'BUY':
            return self.execute_buy(symbol, confidence, reasoning)
        elif action == 'SELL':
            return self.execute_sell(symbol, confidence, reasoning)
        else:  # HOLD
            return self.execute_hold(symbol, confidence, reasoning)
    
    def get_trade_history(self, limit: int = 20) -> pd.DataFrame:
        """
        Get recent trade history.
        
        Args:
            limit: Number of recent trades to return
            
        Returns:
            DataFrame with trade history
        """
        try:
            query = f"""
                SELECT 
                    time::date as date,
                    symbol,
                    action,
                    quantity,
                    ROUND(price::numeric, 2) as price,
                    status,
                    ROUND(pnl::numeric, 2) as pnl,
                    ROUND(cash_balance::numeric, 2) as cash,
                    ROUND(decision_confidence::numeric, 2) as confidence
                FROM paper_trades
                ORDER BY time DESC
                LIMIT {limit}
            """
            return pd.read_sql(query, self.engine)
        except Exception as e:
            logger.error(f"❌ Failed to get trade history: {e}")
            return pd.DataFrame()


def main():
    """Main entry point for execution engine testing."""
    print("\n" + "="*60)
    print("  EXECUTION ENGINE - The Hands of the Hedge Fund")
    print("="*60 + "\n")
    
    # Initialize engine
    engine = ExecutionEngine()
    
    # Show portfolio state
    portfolio = engine.get_portfolio_state()
    print(f"\nPortfolio State:")
    print(f"  Cash: ${portfolio['cash']:,.2f}")
    print(f"  Positions: {portfolio['num_positions']}")
    print(f"  Total Value: ${portfolio['total_value']:,.2f}")
    print(f"  Realized P&L: ${portfolio['realized_pnl']:,.2f}")
    print(f"  Unrealized P&L: ${portfolio['unrealized_pnl']:,.2f}")
    
    # Show recent trades
    print(f"\nRecent Trades:")
    trades = engine.get_trade_history(limit=10)
    if not trades.empty:
        print(trades.to_string(index=False))
    else:
        print("  No trades yet")
    
    print()


if __name__ == "__main__":
    main()
