"""
AI HEDGE FUND - Master Orchestrator
===================================
The 'One-Click' automation script that runs the entire daily trading operation.

This is the heart of the AI Hedge Fund. It coordinates all components:
- Data ingestion (The Eyes)
- Sentiment analysis (The Ears)
- AI predictions (The Brain)
- Council deliberation (The Strategy)
- Trade execution (The Hands)

Run this script once per day (preferably before market close) to:
1. Fetch latest market data
2. Analyze news sentiment
3. Generate AI predictions
4. Get Council's decision
5. Execute trades

Author: Senior Quantitative Architect
Date: January 2026
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
import logging

# Add scripts to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / 'scripts'))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(dotenv_path=PROJECT_ROOT / '.env')

# Import our components
try:
    from scripts.live_data_ingest import LiveDataIngestor
    from scripts.sentiment_engine import SentimentEngine
    from scripts.execution_engine import ExecutionEngine
    from scripts.the_council import analyze_symbol
    import pickle
    import pandas as pd
    import numpy as np
    from sqlalchemy import create_engine, text
except ImportError as e:
    print(f"❌ Missing required component: {e}")
    print("Ensure all scripts are in the scripts/ directory")
    sys.exit(1)

# Configuration
DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"
TARGET_SYMBOLS = ['NVDA', 'GOOGL', 'META', 'AAPL', 'MSFT']
MODEL_PATH = PROJECT_ROOT / 'scripts' / 'models' / 'Optimized_RF' / 'RandomForest_model.pkl'

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(PROJECT_ROOT / 'logs' / 'hedge_fund.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AIHedgeFund:
    """
    Master orchestrator for the AI Hedge Fund.
    
    This coordinates all components to execute the daily trading strategy.
    """
    
    def __init__(self):
        """Initialize all components."""
        self.engine = create_engine(DATABASE_URL)
        self.data_ingestor = LiveDataIngestor()
        self.sentiment_engine = SentimentEngine()
        self.execution_engine = ExecutionEngine()
        self.model = None
        self._load_model()
        logger.info("✅ AI Hedge Fund initialized")
    
    def _load_model(self):
        """Load the trained AI model with robust error handling."""
        try:
            if MODEL_PATH.exists():
                # Try pickle first, then joblib
                try:
                    with open(MODEL_PATH, 'rb') as f:
                        self.model = pickle.load(f)
                    logger.info(f"✅ Loaded model from {MODEL_PATH}")
                except Exception as pkl_error:
                    # Try joblib if pickle fails
                    import joblib
                    self.model = joblib.load(MODEL_PATH)
                    logger.info(f"✅ Loaded model from {MODEL_PATH} (via joblib)")
            else:
                logger.warning(f"⚠️  Model not found at {MODEL_PATH}")
                logger.warning("⚠️  Run scripts/train_optimized_models.py to generate model")
                self.model = None
        except Exception as e:
            logger.warning(f"⚠️  Failed to load model: {e}")
            logger.warning("⚠️  Continuing with dummy predictions")
            self.model = None
    
    def step1_ingest_data(self, symbols: List[str]) -> Dict[str, bool]:
        """
        Step 1: Fetch latest market data (The Eyes).
        
        Args:
            symbols: List of symbols to ingest
            
        Returns:
            Dictionary of symbol: success status
        """
        logger.info("\n" + "="*60)
        logger.info("STEP 1: DATA INGESTION")
        logger.info("="*60)
        
        results = self.data_ingestor.ingest_all_symbols(symbols)
        
        successful = sum(1 for v in results.values() if v)
        logger.info(f"✅ Ingested {successful}/{len(symbols)} symbols")
        
        return results
    
    def step2_fetch_sentiment(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        Step 2: Fetch news sentiment (The Ears).
        
        Args:
            symbols: List of symbols to analyze
            
        Returns:
            Dictionary of symbol: sentiment data
        """
        logger.info("\n" + "="*60)
        logger.info("STEP 2: SENTIMENT ANALYSIS")
        logger.info("="*60)
        
        sentiment_data = {}
        
        for symbol in symbols:
            try:
                data = self.sentiment_engine.get_latest_sentiment(symbol)
                sentiment_data[symbol] = data
                
                logger.info(f"{symbol}: Sentiment {data['average_sentiment']:.3f} "
                          f"({data['article_count']} articles)")
            except Exception as e:
                logger.error(f"❌ Failed to get sentiment for {symbol}: {e}")
                sentiment_data[symbol] = {
                    'average_sentiment': 0.0,
                    'article_count': 0
                }
        
        return sentiment_data
    
    def step3_generate_predictions(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        Step 3: Generate AI predictions (The Brain).
        
        Args:
            symbols: List of symbols to predict
            
        Returns:
            Dictionary of symbol: prediction data
        """
        logger.info("\n" + "="*60)
        logger.info("STEP 3: AI PREDICTIONS")
        logger.info("="*60)
        
        if self.model is None:
            logger.warning("⚠️  No model loaded, using dummy predictions")
            return {s: {'direction': 1, 'confidence': 0.5} for s in symbols}
        
        predictions = {}
        
        for symbol in symbols:
            try:
                # Fetch latest features from database
                with self.engine.connect() as conn:
                    query = text("""
                        SELECT 
                            m.close,
                            m.volume,
                            m.sma_5,
                            m.sma_10,
                            m.sma_20,
                            m.sma_50,
                            m.rsi_14,
                            m.atr_14,
                            m.return_1d,
                            LAG(m.close, 5) OVER (PARTITION BY m.symbol ORDER BY m.time) as close_5d_ago,
                            r.regime_label
                        FROM market_data_equity m
                        LEFT JOIN market_regimes r ON m.time = r.time AND m.symbol = r.symbol
                        WHERE m.symbol = :symbol
                        ORDER BY m.time DESC
                        LIMIT 1
                    """)
                    result = conn.execute(query, {'symbol': symbol})
                    row = result.fetchone()
                
                if row is None:
                    logger.warning(f"⚠️  No data for {symbol}, skipping prediction")
                    continue
                
                # Unpack values and convert Decimals to float
                close = float(row[0]) if row[0] is not None else 0
                volume = float(row[1]) if row[1] is not None else 0
                sma_5 = float(row[2]) if row[2] is not None else close
                sma_10 = float(row[3]) if row[3] is not None else close
                sma_20 = float(row[4]) if row[4] is not None else close
                sma_50 = float(row[5]) if row[5] is not None else close
                rsi_14 = float(row[6]) if row[6] is not None else 50
                atr_14 = float(row[7]) if row[7] is not None else 1
                return_1d = float(row[8]) if row[8] is not None else 0
                close_5d_ago = float(row[9]) if row[9] is not None else close
                regime_label = row[10]
                
                # Engineer features (same as training script)
                return_5d = (close - close_5d_ago) / close_5d_ago if close_5d_ago else 0
                momentum_5 = (close - sma_5) / sma_5 if sma_5 else 0
                momentum_10 = (close - sma_10) / sma_10 if sma_10 else 0
                volume_ratio = volume / (volume * 0.8) if volume else 1.0  # Approximate
                price_vs_sma5 = (close - sma_5) / sma_5 if sma_5 else 0
                price_vs_sma20 = (close - sma_20) / sma_20 if sma_20 else 0
                price_vs_sma50 = (close - sma_50) / sma_50 if sma_50 else 0
                
                # Encode regime (0=Bear, 1=Bull, 2=Crash, -1=Unknown)
                regime_map = {'bear': 0, 'bull': 1, 'crash': 2}
                regime_encoded = regime_map.get(regime_label.lower() if regime_label else 'bull', 1)
                
                # Build feature vector (MUST match training order)
                features = np.array([[
                    regime_encoded,
                    return_1d if return_1d is not None else 0,
                    return_5d,
                    sma_5 if sma_5 is not None else close,
                    sma_10 if sma_10 is not None else close,
                    sma_20 if sma_20 is not None else close,
                    sma_50 if sma_50 is not None else close,
                    rsi_14 if rsi_14 is not None else 50,
                    atr_14 if atr_14 is not None else 1,
                    momentum_5,
                    momentum_10,
                    volume_ratio,
                    price_vs_sma5,
                    price_vs_sma20,
                    price_vs_sma50
                ]])
                
                # Generate prediction
                direction = self.model.predict(features)[0]
                probas = self.model.predict_proba(features)[0]
                confidence = probas[direction]
                
                predictions[symbol] = {
                    'direction': int(direction),
                    'confidence': float(confidence),
                    'signal': 'BULLISH' if direction == 1 else 'BEARISH'
                }
                
                logger.info(f"{symbol}: {predictions[symbol]['signal']} "
                          f"(confidence: {confidence:.2%})")
                
                # Save to database
                self._save_prediction(symbol, direction, confidence)
                
            except Exception as e:
                logger.error(f"❌ Failed to predict {symbol}: {e}")
                predictions[symbol] = {'direction': 0, 'confidence': 0.5}
        
        return predictions
    
    def _save_prediction(self, symbol: str, direction: int, confidence: float):
        """Save prediction to database."""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("""
                    INSERT INTO ai_predictions 
                    (time, symbol, predicted_direction, confidence_score, model_name)
                    VALUES 
                    (NOW(), :symbol, :direction, :confidence, 'Optimized_RF_Live')
                    ON CONFLICT DO NOTHING
                """), {
                    'symbol': symbol,
                    'direction': direction,
                    'confidence': confidence
                })
                conn.commit()
        except Exception as e:
            logger.error(f"❌ Failed to save prediction: {e}")
    
    def step4_council_decision(self, symbol: str) -> Dict:
        """
        Step 4: Get Council's decision (The Strategy).
        
        Args:
            symbol: Symbol to analyze
            
        Returns:
            Decision dictionary
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"STEP 4: COUNCIL DELIBERATION - {symbol}")
        logger.info("="*60)
        
        try:
            # Get Council's analysis (with network error handling)
            from requests.exceptions import ChunkedEncodingError, ConnectionError
            from urllib3.exceptions import ProtocolError
            
            try:
                result = analyze_symbol(symbol, verbose=False)
            except (ChunkedEncodingError, ProtocolError, ConnectionError) as net_error:
                logger.error(f"⚠️  Network error during Council analysis: {net_error}")
                raise Exception(f"Network error: {net_error}")
            
            # Parse decision from Council output
            decision_text = result.get('final_decision', '')
            
            # Extract decision type
            if 'BUY' in decision_text.upper():
                action = 'BUY'
            elif 'SELL' in decision_text.upper():
                action = 'SELL'
            else:
                action = 'HOLD'
            
            # Extract confidence (look for percentage)
            import re
            confidence_match = re.search(r'CONFIDENCE:\s*(\d+)%', decision_text)
            confidence = float(confidence_match.group(1)) / 100 if confidence_match else 0.5
            
            # Extract reasoning (lines after REASONING:)
            reasoning_match = re.search(r'REASONING:(.*?)(?:RISK NOTE:|$)', 
                                       decision_text, re.DOTALL)
            reasoning = reasoning_match.group(1).strip() if reasoning_match else decision_text[:200]
            
            decision = {
                'symbol': symbol,
                'action': action,
                'confidence': confidence,
                'reasoning': reasoning
            }
            
            logger.info(f"Decision: {action} | Confidence: {confidence:.0%}")
            
            return decision
            
        except Exception as e:
            logger.error(f"❌ Council decision failed for {symbol}: {e}")
            return {
                'symbol': symbol,
                'action': 'HOLD',
                'confidence': 0.0,
                'reasoning': f'Error: {str(e)}'
            }
    
    def step5_execute_trade(self, decision: Dict) -> Tuple[bool, str]:
        """
        Step 5: Execute the trade (The Hands).
        
        Args:
            decision: Decision from Council
            
        Returns:
            (success, message) tuple
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"STEP 5: TRADE EXECUTION - {decision['symbol']}")
        logger.info("="*60)
        
        return self.execution_engine.execute_decision(decision)
    
    def run_daily_pipeline(self, symbols: List[str] = TARGET_SYMBOLS):
        """
        Run the complete daily trading pipeline.
        
        This is the main entry point for the hedge fund's daily operations.
        
        Args:
            symbols: List of symbols to trade
        """
        start_time = datetime.now()
        
        print("\n" + "="*70)
        print(" "*15 + "AI HEDGE FUND - DAILY OPERATIONS")
        print(" "*20 + f"{start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # Step 1: Ingest Data
        ingest_results = self.step1_ingest_data(symbols)
        successful_symbols = [s for s, success in ingest_results.items() if success]
        
        if not successful_symbols:
            logger.error("❌ No data ingested, aborting pipeline")
            return
        
        # Step 2: Fetch Sentiment
        sentiment_data = self.step2_fetch_sentiment(successful_symbols)
        
        # Step 3: Generate Predictions
        predictions = self.step3_generate_predictions(successful_symbols)
        
        # Register shared sentiment engine (avoid FinBERT reload in Council)
        from scripts.the_council import set_shared_sentiment_engine
        set_shared_sentiment_engine(self.sentiment_engine)
        logger.info("✅ Shared sentiment engine registered with Council")
        
        # Step 4 & 5: Council Decision + Execution (per symbol)
        execution_results = {}
        
        import time
        
        for symbol in successful_symbols:
            try:
                # Get Council decision
                decision = self.step4_council_decision(symbol)
                
                # Execute trade
                success, message = self.step5_execute_trade(decision)
                execution_results[symbol] = {
                    'decision': decision,
                    'success': success,
                    'message': message
                }
                
            except (Exception) as e:
                # Handle any errors (ChunkedEncodingError, ProtocolError, etc.)
                logger.error(f"❌ Error processing {symbol}: {e}")
                execution_results[symbol] = {
                    'decision': {'symbol': symbol, 'action': 'HOLD', 'confidence': 0.0, 'reasoning': f'Error: {e}'},
                    'success': False,
                    'message': f'Error: {str(e)}'
                }
            
            # Rate limiting: Sleep between symbols to avoid API limits
            if symbol != successful_symbols[-1]:  # Don't sleep after last symbol
                logger.info("⏳ Pausing 5s to avoid rate limits...")
                time.sleep(5)
        
        # Generate final report
        self._generate_daily_report(
            start_time,
            ingest_results,
            sentiment_data,
            predictions,
            execution_results
        )
    
    def _generate_daily_report(
        self,
        start_time: datetime,
        ingest_results: Dict,
        sentiment_data: Dict,
        predictions: Dict,
        execution_results: Dict
    ):
        """Generate professional daily report."""
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print("\n" + "="*70)
        print(" "*20 + "DAILY HEDGE FUND REPORT")
        print("="*70)
        
        print(f"\n📅 Date: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Duration: {duration:.1f}s")
        
        # Portfolio Summary
        portfolio = self.execution_engine.get_portfolio_state()
        print(f"\n💼 PORTFOLIO STATUS")
        print(f"{'─'*70}")
        print(f"  Cash Balance:      ${portfolio['cash']:>15,.2f}")
        print(f"  Position Value:    ${portfolio['position_value']:>15,.2f}")
        print(f"  Total Value:       ${portfolio['total_value']:>15,.2f}")
        print(f"  Realized P&L:      ${portfolio['realized_pnl']:>15,.2f}")
        print(f"  Unrealized P&L:    ${portfolio['unrealized_pnl']:>15,.2f}")
        print(f"  Open Positions:    {portfolio['num_positions']:>15}")
        
        # Daily Actions
        print(f"\n📊 TODAY'S ACTIONS")
        print(f"{'─'*70}")
        
        for symbol, result in execution_results.items():
            decision = result['decision']
            action = decision['action']
            confidence = decision['confidence']
            
            # Get sentiment and prediction
            sentiment = sentiment_data.get(symbol, {}).get('average_sentiment', 0.0)
            prediction = predictions.get(symbol, {}).get('signal', 'N/A')
            
            print(f"\n  {symbol}:")
            print(f"    Sentiment:   {sentiment:>6.3f} ({'Bullish' if sentiment > 0 else 'Bearish'})")
            print(f"    AI Signal:   {prediction:>6}")
            print(f"    Decision:    {action:>6} ({confidence:.0%} confidence)")
            print(f"    Result:      {result['message']}")
        
        # Performance Summary
        print(f"\n📈 PERFORMANCE METRICS")
        print(f"{'─'*70}")
        
        total_return = ((portfolio['total_value'] / 100000.0) - 1) * 100
        print(f"  Total Return:      {total_return:>14.2f}%")
        
        trades_today = sum(1 for r in execution_results.values() 
                          if r['decision']['action'] in ['BUY', 'SELL'])
        print(f"  Trades Today:      {trades_today:>15}")
        
        # Open Positions
        if portfolio['positions']:
            print(f"\n📋 OPEN POSITIONS")
            print(f"{'─'*70}")
            for pos in portfolio['positions']:
                pnl_pct = ((pos['current_price'] / pos['entry_price']) - 1) * 100
                print(f"  {pos['symbol']:6} | "
                      f"{pos['quantity']:>4} shares @ ${pos['entry_price']:>7.2f} | "
                      f"Current: ${pos['current_price']:>7.2f} | "
                      f"P&L: ${pos['unrealized_pnl']:>+8.2f} ({pnl_pct:>+6.2f}%)")
        
        print("\n" + "="*70)
        print(" "*20 + "END OF DAILY REPORT")
        print("="*70 + "\n")
        
        logger.info(f"✅ Daily pipeline complete ({duration:.1f}s)")


def main():
    """Main entry point."""
    try:
        # Initialize hedge fund
        hedge_fund = AIHedgeFund()
        
        # Run daily pipeline
        hedge_fund.run_daily_pipeline(TARGET_SYMBOLS)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Fatal error in pipeline: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
