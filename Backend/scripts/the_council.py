"""
The Council - Multi-Agent Trading Decision System
==================================================

A LangGraph-powered ensemble of specialized AI agents that collaborate to make
trading decisions. Each agent analyzes different aspects (market data, sentiment,
volatility, regime, risk) and reports to the Chief Investment Officer who makes
the final call.

Architecture:
- Market Data Agent: Price action, volume, trends
- Sentiment Agent: News and social sentiment (placeholder for now)
- Volatility Agent: ATR, RSI, risk metrics
- Macro Agent: Economic indicators (placeholder)
- Regime Agent: Market regime classification (Bull/Bear/Crash)
- Risk Agent: Portfolio exposure and risk management
- Signal Aggregator: Chief Investment Officer synthesizes all reports

Author: Senior AI Quantitative Architect
Date: January 2026
"""

import os
import sys
from typing import TypedDict, Optional
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from project root .env file
PROJECT_ROOT = Path(__file__).parent.parent
ENV_PATH = PROJECT_ROOT / '.env'
load_dotenv(dotenv_path=ENV_PATH)

print(f"Loading .env from: {ENV_PATH}")
print(f".env exists: {ENV_PATH.exists()}")
import pandas as pd
from sqlalchemy import create_engine, text
import warnings

# --- LANGCHAIN & GROQ IMPORTS ---
try:
    from langchain_groq import ChatGroq
    from langchain_core.prompts import ChatPromptTemplate
    from langgraph.graph import StateGraph, END
except ImportError as e:
    print("⚠️  ERROR: Required packages not installed.")
    print("   Run: pip install langchain-groq langgraph")
    sys.exit(1)

warnings.filterwarnings('ignore')

import logging
logger = logging.getLogger(__name__)

# ============================================================
# SHARED RESOURCE PATTERN - Avoid FinBERT Reloading
# ============================================================
SHARED_SENTIMENT_ENGINE = None

def set_shared_sentiment_engine(engine_instance):
    """
    Set a shared SentimentEngine instance to avoid reloading FinBERT.
    
    Call this ONCE from main.py before running analyze_symbol().
    
    Args:
        engine_instance: Initialized SentimentEngine object
    """
    global SHARED_SENTIMENT_ENGINE
    SHARED_SENTIMENT_ENGINE = engine_instance
    logger.info("✅ Shared sentiment engine registered (FinBERT will not reload)")

# --- CONFIGURATION ---
# Database Connection (Your existing setup)
DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"

# Model Configuration
LLM_MODEL = "llama-3.1-8b-instant"  # Groq's fast model for low latency

# Groq API Configuration (loaded from .env file)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    print("ERROR: GROQ_API_KEY not found in .env file")
    print("Please create a .env file with: GROQ_API_KEY=your_key_here")
    sys.exit(1)

print("Groq API key loaded from .env file")


# --- 1. STATE DEFINITION ---
class AgentState(TypedDict):
    """
    The Shared Memory (Blackboard) for The Council.
    Each agent writes their report, and the aggregator synthesizes them.
    """
    symbol: str
    query_date: str
    
    # Agent Reports
    market_report: str
    sentiment_report: str
    volatility_report: str
    macro_report: str
    regime_report: str
    risk_report: str
    
    # Final Output
    final_decision: str
    execution_time: Optional[float]


# --- 2. DATA TOOLS (The Sensors) ---
def get_engine():
    """Create database engine."""
    return create_engine(DATABASE_URL, pool_pre_ping=True)


def fetch_db_data(query: str, description: str = "data") -> str:
    """
    Generic helper to fetch data safely from database.
    Returns formatted string suitable for LLM consumption.
    """
    try:
        engine = get_engine()
        df = pd.read_sql(query, engine)
        
        if df.empty:
            return f"No {description} found in database for this query."
        
        # Format for LLM readability
        return df.to_string(index=False, max_rows=10)
    
    except Exception as e:
        return f"Database Error ({description}): {str(e)[:200]}"


def get_market_summary(symbol: str) -> str:
    """Fetch recent OHLCV data for market analysis."""
    query = f"""
    SELECT 
        time::date as date,
        open,
        high,
        low,
        close,
        volume,
        (close - LAG(close, 1) OVER (ORDER BY time)) / LAG(close, 1) OVER (ORDER BY time) * 100 as pct_change
    FROM market_data_equity
    WHERE symbol = '{symbol}'
    ORDER BY time DESC
    LIMIT 10
    """
    return fetch_db_data(query, "market data")


def get_technical_indicators(symbol: str) -> str:
    """Fetch latest technical indicators (if technical_features table exists)."""
    # Since your project calculates indicators on-the-fly, we'll derive them
    query = f"""
    WITH latest_data AS (
        SELECT 
            time,
            close,
            high,
            low,
            volume,
            LAG(close, 1) OVER (ORDER BY time) as prev_close
        FROM market_data_equity
        WHERE symbol = '{symbol}'
        ORDER BY time DESC
        LIMIT 50
    )
    SELECT 
        time::date as date,
        close,
        volume,
        ROUND((close - prev_close) / prev_close * 100, 2) as daily_return_pct
    FROM latest_data
    WHERE prev_close IS NOT NULL
    ORDER BY time DESC
    LIMIT 5
    """
    return fetch_db_data(query, "technical data")


def get_regime_data(symbol: str) -> str:
    """Fetch market regime classification."""
    query = f"""
    SELECT 
        time::date as date,
        regime_label,
        CASE regime_label
            WHEN 0 THEN 'Recovery'
            WHEN 1 THEN 'Bull Market'
            WHEN 2 THEN 'Bear Market'
            WHEN 3 THEN 'Crash'
            ELSE 'Unknown'
        END as regime_name
    FROM market_regimes
    WHERE symbol = '{symbol}'
    ORDER BY time DESC
    LIMIT 5
    """
    return fetch_db_data(query, "regime data")


def get_ai_predictions(symbol: str, model: str = 'Optimized_RF') -> str:
    """Fetch AI model predictions."""
    query = f"""
    SELECT 
        time::date as date,
        predicted_direction,
        ROUND(confidence_score::numeric, 4) as confidence,
        model_name
    FROM ai_predictions
    WHERE symbol = '{symbol}'
      AND model_name = '{model}'
    ORDER BY time DESC
    LIMIT 5
    """
    return fetch_db_data(query, "AI predictions")


def get_news_sentiment(symbol: str) -> str:
    """
    Fetch latest news sentiment from sentiment_engine.
    Uses shared engine to avoid FinBERT reloading.
    Falls back to simulation if sentiment_engine not available.
    """
    global SHARED_SENTIMENT_ENGINE
    
    try:
        # Use shared engine if available (avoids FinBERT reload)
        if SHARED_SENTIMENT_ENGINE is not None:
            engine = SHARED_SENTIMENT_ENGINE
        else:
            # Fallback: create new instance (first run or standalone use)
            from sentiment_engine import SentimentEngine
            engine = SentimentEngine()
        
        sentiment_data = engine.get_latest_sentiment(symbol)
        
        if sentiment_data['article_count'] == 0:
            return f"No recent news found for {symbol} in last 24 hours."
        
        # Format sentiment data
        output = f"""
News Sentiment Analysis for {symbol}:
- Average Sentiment: {sentiment_data['average_sentiment']:.4f} (-1.0 = Very Negative, +1.0 = Very Positive)
- Articles Analyzed: {sentiment_data['article_count']}

Recent Headlines:
"""
        for i, article in enumerate(sentiment_data['top_headlines'], 1):
            output += f"\n{i}. [{article['sentiment_label'].upper()}] {article['headline']}\n"
            output += f"   Score: {article['sentiment_score']:.3f} | {article['source']} | {article['time']}\n"
        
        return output.strip()
        
    except Exception as e:
        # Fallback to simulated sentiment
        logger.warning(f"Could not load sentiment_engine: {e}. Using simulated data.")
        return f"""
News Sentiment Analysis for {symbol} (SIMULATED):
- Average Sentiment: 0.35 (Moderately Positive)
- Articles Analyzed: 12

Note: Run sentiment_engine.py to get real news sentiment.
"""


def get_portfolio_context() -> str:
    """
    Get portfolio-level context for risk management.
    (Placeholder - implement based on your portfolio tracking)
    """
    # TODO: Query your portfolio table if you have one
    return """
Portfolio Status (Simulated):
- Total Capital: $136,763.97
- Open Positions: 15
- Current Drawdown: 9.54%
- Leverage: 1.0x (no margin)
- Sector Exposure: Tech Heavy (NVDA, GOOGL, META, TSLA, MSFT)
- Risk Budget Used: 45% of 10% max drawdown tolerance
"""


# --- 3. THE COUNCIL MEMBER CLASS ---
class CouncilMember:
    """
    A standardized Agent class to reduce code duplication.
    Each member has a specific role and analyzes data through that lens.
    """
    
    def __init__(self, name: str, role: str, temperature: float = 0.1):
        self.name = name
        self.role = role
        self.llm = ChatGroq(
            model=LLM_MODEL,
            temperature=temperature,
            max_retries=2,
            api_key=GROQ_API_KEY
        )
    
    def analyze(self, symbol: str, context_data: str) -> str:
        """
        The core thinking function.
        Takes context data and produces a focused report.
        """
        template = ChatPromptTemplate.from_messages([
            ("system", f"""You are the {self.name}.
            
Role: {self.role}

Instructions:
- Be concise (max 5 sentences)
- Be data-driven (reference specific numbers)
- Provide actionable insights
- State your confidence level (High/Medium/Low)
- Flag any red flags or opportunities
"""),
            ("human", f"""Asset: {symbol}

Data Context:
{context_data}

Task: Analyze this data from your specialized perspective and provide your assessment.
""")
        ])
        
        try:
            chain = template | self.llm
            response = chain.invoke({})
            return response.content
        except Exception as e:
            return f"[{self.name} Error]: {str(e)[:200]}"


# --- 4. AGENT NODES (The Specialist Logic) ---

def market_agent(state: AgentState):
    """Market Data Agent: Analyzes price action, volume, momentum."""
    print(f"[MARKET] Analyzing {state['symbol']}...")
    
    market_data = get_market_summary(state['symbol'])
    
    agent = CouncilMember(
        "Market Data Analyst",
        "Analyze price trends, volume patterns, support/resistance, and momentum signals."
    )
    
    return {"market_report": agent.analyze(state['symbol'], market_data)}


def sentiment_agent(state: AgentState):
    """Sentiment Agent: News and social sentiment analysis with FinBERT."""
    print("[SENTIMENT] Reading news...")
    
    # Get AI predictions
    ai_signals = get_ai_predictions(state['symbol'])
    
    # Get real news sentiment from sentiment_engine
    news_sentiment = get_news_sentiment(state['symbol'])
    
    context = f"""
AI Model Sentiment (Optimized_RF):
{ai_signals}

Real-Time News Sentiment (FinBERT):
{news_sentiment}

Task: Synthesize AI predictions and news sentiment to determine overall market sentiment.
Note: Positive predicted_direction (+1) suggests bullish model sentiment.
Confidence score indicates conviction strength.
"""
    
    agent = CouncilMember(
        "Sentiment & News Analyst",
        "Assess market sentiment, news flow, and institutional positioning using AI predictions and news analysis."
    )
    
    return {"sentiment_report": agent.analyze(state['symbol'], context)}


def volatility_agent(state: AgentState):
    """Volatility Agent: Measures risk and potential breakouts."""
    print("[VOLATILITY] Measuring risk...")
    
    technical_data = get_technical_indicators(state['symbol'])
    
    context = f"""
Recent Price Volatility:
{technical_data}

Note: Look for daily return patterns, volatility clustering, and potential breakout setups.
"""
    
    agent = CouncilMember(
        "Volatility & Risk Analyst",
        "Assess realized volatility, detect potential breakouts, and estimate option-implied risk."
    )
    
    return {"volatility_report": agent.analyze(state['symbol'], context)}


def macro_agent(state: AgentState):
    """Macro Agent: Assesses macroeconomic impact."""
    print("[MACRO] Checking global context...")
    
    # Placeholder: In production, integrate with economic calendars or macro APIs
    # Current date for context
    today = datetime.now()
    
    context = f"""
Current Date: {today.strftime('%Y-%m-%d')}

Macro Environment (General Context):
- Global equity markets: Mixed sentiment
- Interest rates: Relatively stable in major economies
- Currency: USD strength moderate
- Commodities: Oil stable, Gold steady
- Geopolitical: Monitor ongoing tensions

Asset Class: Equity ({state['symbol']})
Sector: Check if tech/finance/energy sector trends apply

Task: Assess if macro conditions favor risk-on or risk-off positioning.
"""
    
    agent = CouncilMember(
        "Macroeconomic Analyst",
        "Evaluate macro headwinds/tailwinds affecting equity valuations and sector rotation."
    )
    
    return {"macro_report": agent.analyze(state['symbol'], context)}


def regime_agent(state: AgentState):
    """Regime Agent: Classifies current market state."""
    print("[REGIME] Classifying market state...")
    
    regime_data = get_regime_data(state['symbol'])
    
    context = f"""
Market Regime Classification:
{regime_data}

Regime Definitions:
- 0 (Recovery): Bottoming pattern, early uptrend
- 1 (Bull Market): Strong uptrend, higher highs
- 2 (Bear Market): Downtrend, lower lows
- 3 (Crash): Extreme volatility, panic selling

Task: Determine if current regime supports long entries or requires defensive positioning.
"""
    
    agent = CouncilMember(
        "Regime Detection Specialist",
        "Identify market regime (Bull/Bear/Crash) and recommend regime-appropriate strategies."
    )
    
    return {"regime_report": agent.analyze(state['symbol'], context)}


def risk_agent(state: AgentState):
    """Risk Agent: Monitors portfolio exposure and suggests hedging."""
    print("[RISK] Calculating exposure...")
    
    portfolio_status = get_portfolio_context()
    
    context = f"""
{portfolio_status}

Asset in Question: {state['symbol']}

Risk Management Considerations:
- Max drawdown tolerance: 10%
- Current drawdown: 9.54% (near limit!)
- Position sizing rule: 10% per trade
- Sector concentration: Check if adding this asset increases tech exposure
- Correlation: Consider correlation with existing positions

Task: Assess if taking a new position increases portfolio risk beyond acceptable levels.
"""
    
    agent = CouncilMember(
        "Risk & Portfolio Manager",
        "Monitor Value-at-Risk (VaR), suggest position sizing, and recommend hedging strategies."
    )
    
    return {"risk_report": agent.analyze(state['symbol'], context)}


def signal_aggregator(state: AgentState):
    """
    The Chief Investment Officer.
    Synthesizes all agent reports and makes the final trading decision.
    """
    print("[CIO] Synthesizing council reports...")
    
    # Combine all reports into a comprehensive dossier
    dossier = f"""
==================== COUNCIL REPORTS ====================

1. MARKET DATA ANALYSIS:
{state['market_report']}

2. SENTIMENT & NEWS ANALYSIS:
{state['sentiment_report']}

3. VOLATILITY & RISK ANALYSIS:
{state['volatility_report']}

4. MACROECONOMIC ASSESSMENT:
{state['macro_report']}

5. REGIME CLASSIFICATION:
{state['regime_report']}

6. PORTFOLIO RISK MANAGEMENT:
{state['risk_report']}

=========================================================
"""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the Chief Investment Officer of a quantitative hedge fund.

Your role is to synthesize the reports from your specialist team and make a final
trading decision. You must:

1. Resolve conflicts between bullish and bearish signals
2. Weigh each agent's input based on relevance
3. Consider risk-reward asymmetry
4. Provide clear reasoning for your decision
5. State your confidence level

Be decisive but conservative. Capital preservation is paramount.
"""),
        ("human", f"""
Asset: {state['symbol']}
Date: {state['query_date']}

COUNCIL REPORTS:
{dossier}

YOUR TASK:
Review all agent reports above. Resolve any conflicts (e.g., bullish sentiment vs bearish risk).
Make a final execution decision.

OUTPUT FORMAT (strict):
---
DECISION: [BUY / SELL / HOLD]
CONFIDENCE: [0-100%]
REASONING:
- [Key point 1]
- [Key point 2]
- [Key point 3]

RISK NOTE: [1 sentence warning about the primary risk]

POSITION SIZING: [Suggest % of portfolio to allocate, or "PASS" if too risky]
---
""")
    ])
    
    try:
        llm = ChatGroq(
            model=LLM_MODEL,
            temperature=0.1,
            api_key=GROQ_API_KEY
        )
        chain = prompt | llm
        decision = chain.invoke({})
        return {"final_decision": decision.content}
    
    except Exception as e:
        return {"final_decision": f"[CIO Decision Error]: {str(e)}"}


# --- 5. GRAPH CONSTRUCTION ---
def build_council():
    """
    Construct the LangGraph workflow.
    Linear flow ensures all agents report before aggregation.
    """
    workflow = StateGraph(AgentState)
    
    # Add Agent Nodes
    workflow.add_node("market", market_agent)
    workflow.add_node("sentiment", sentiment_agent)
    workflow.add_node("volatility", volatility_agent)
    workflow.add_node("macro", macro_agent)
    workflow.add_node("regime", regime_agent)
    workflow.add_node("risk", risk_agent)
    workflow.add_node("aggregator", signal_aggregator)
    
    # Linear Flow (Robust & Predictable)
    # All specialists report first, then CIO synthesizes
    workflow.set_entry_point("market")
    workflow.add_edge("market", "sentiment")
    workflow.add_edge("sentiment", "volatility")
    workflow.add_edge("volatility", "macro")
    workflow.add_edge("macro", "regime")
    workflow.add_edge("regime", "risk")
    workflow.add_edge("risk", "aggregator")
    workflow.add_edge("aggregator", END)
    
    return workflow.compile()


# --- 6. MAIN EXECUTION ---
def analyze_symbol(symbol: str, verbose: bool = True):
    """
    Main entry point to get The Council's decision on a symbol.
    
    Args:
        symbol: Stock symbol (e.g., 'NVDA', 'RELIANCE.NS')
        verbose: Print progress logs
    
    Returns:
        dict: Complete state with all reports and final decision
    """
    if verbose:
        print(f"\n{'='*60}")
        print(f"CONVENING THE COUNCIL FOR {symbol}")
        print(f"{'='*60}\n")
    
    start_time = datetime.now()
    
    try:
        app = build_council()
        
        result = app.invoke({
            "symbol": symbol,
            "query_date": str(datetime.now().date())
        })
        
        elapsed = (datetime.now() - start_time).total_seconds()
        result['execution_time'] = elapsed
        
        if verbose:
            print(f"\n{'='*60}")
            print(f"FINAL EXECUTION ORDER | {symbol}")
            print(f"{'='*60}")
            print(result["final_decision"])
            print(f"{'='*60}")
            print(f"Execution Time: {elapsed:.2f}s")
            print(f"{'='*60}\n")
        
        return result
    
    except Exception as e:
        print(f"❌ Council Failed: {e}")
        return None


def batch_analyze(symbols: list):
    """
    Analyze multiple symbols sequentially.
    Useful for screening a watchlist.
    """
    results = {}
    
    print(f"\nTHE COUNCIL - BATCH ANALYSIS MODE")
    print(f"Analyzing {len(symbols)} symbols...\n")
    
    for i, symbol in enumerate(symbols, 1):
        print(f"\n[{i}/{len(symbols)}] Processing {symbol}...")
        result = analyze_symbol(symbol, verbose=False)
        
        if result:
            results[symbol] = result
            # Print just the decision
            print(f"✅ {symbol}: {result['final_decision'][:100]}...")
        else:
            print(f"❌ {symbol}: Analysis failed")
    
    return results


# --- 7. CLI INTERFACE ---
if __name__ == "__main__":
    print("""
============================================================
                    THE COUNCIL v1.0
            Multi-Agent Trading Decision System
============================================================
""")
    
    # Check prerequisites
    if not GROQ_API_KEY:
        print("WARNING: GROQ_API_KEY not set. Exiting.")
        sys.exit(1)
    
    # Test database connection
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[OK] Database connection successful")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        sys.exit(1)
    
    # Example Usage
    print("\n📋 Usage Examples:")
    print("  1. Single symbol: analyze_symbol('NVDA')")
    print("  2. Batch mode: batch_analyze(['NVDA', 'GOOGL', 'META'])")
    
    # Single symbol demo
    test_symbol = "NVDA"  # Change this to any symbol in your database
    
    print(f"\n🎯 Running demo for {test_symbol}...\n")
    result = analyze_symbol(test_symbol)
    
    # Uncomment for batch demo:
    # watchlist = ["NVDA", "GOOGL", "META", "RELIANCE.NS", "SBIN.NS"]
    # batch_results = batch_analyze(watchlist)
