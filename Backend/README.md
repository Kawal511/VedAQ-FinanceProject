# 🤖 VEDAQ AI Hedge Fund

> **Production-Ready Multi-Agent AI Trading System**  
> Combining Machine Learning, Natural Language Processing, and Multi-Agent Reasoning for Automated Equity Trading

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15.3-blue.svg)](https://www.postgresql.org/)
[![TimescaleDB](https://img.shields.io/badge/TimescaleDB-2.11.1-orange.svg)](https://www.timescale.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Technology Stack](#-technology-stack)
- [Quick Start](#-quick-start)
- [API Documentation](#-api-documentation)
- [Project Structure](#-project-structure)
- [Core Components](#-core-components)
- [Database Schema](#-database-schema)
- [Performance](#-performance)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 Overview

**VEDAQ (Virtual Equity Decision & Analytics Quantum)** is an advanced AI-powered hedge fund system that combines:

- **Machine Learning Models** - Optimized RandomForest and XGBoost classifiers for signal generation
- **Multi-Agent AI Council** - 6 specialized agents + 1 CIO orchestrated via LangGraph (Groq LLMs)
- **Sentiment Analysis** - Real-time news analysis using FinBERT (GPU-accelerated)
- **Technical Analysis** - 13+ technical indicators calculated on time-series data
- **Paper Trading Engine** - Risk-free execution with portfolio management
- **REST API** - FastAPI server for frontend integration
- **WebSocket Streams** - Real-time AI signals and portfolio updates

The system analyzes market data, news sentiment, technical indicators, and market regimes to make informed trading decisions through collaborative multi-agent deliberation.

---

## ✨ Key Features

### 🧠 **Multi-Agent Decision Making**
- **The Council**: 6 specialized AI agents (Market, Sentiment, Volatility, Macro, Regime, Risk)
- **CIO Agent**: Aggregates agent recommendations for final BUY/SELL/HOLD decision
- **LangGraph Orchestration**: Stateful workflows with Groq (llama-3.1-8b-instant)
- **Consensus-Based**: 70% confidence threshold for trade execution

### 📊 **Machine Learning Pipeline**
- **Optimized RandomForest**: 0.5383 training precision, 0.5153 test precision
- **Feature Engineering**: 15 engineered features (momentum, returns, price ratios)
- **Optuna Hyperparameter Tuning**: Automated model optimization
- **Regime-Aware**: Bull/bear/crash market classification
- **Model Persistence**: Joblib compression for fast loading

### 📰 **Sentiment Analysis**
- **NewsAPI Integration**: Real-time article fetching (500+ articles/day)
- **FinBERT**: State-of-the-art financial sentiment model (ProsusAI/finbert)
- **GPU Acceleration**: CUDA support for fast inference
- **24-Hour Window**: PostgreSQL server-side rolling sentiment scores
- **Shared Resource Pattern**: Single model load, reused across symbols

### 📈 **Technical Analysis**
- **13 Indicators**: SMA (5/10/20/50/200), RSI, Stochastic, Bollinger Bands, ATR, OBV
- **Real-Time Ingestion**: yfinance data pipeline with automatic updates
- **TimescaleDB**: Optimized time-series storage with compression
- **Return Calculations**: 1D, 5D, 10D price returns

### 🎯 **Trading Execution**
- **Paper Trading**: $100,000 starting capital, risk-free environment
- **Position Sizing**: Max 20% per position
- **Portfolio Management**: Real-time P&L tracking
- **Trade History**: Full audit trail in PostgreSQL
- **Rate Limiting**: 5-second pauses between symbols (API compliance)

### 🚀 **Production API**
- **FastAPI Server**: High-performance async REST API
- **CORS Enabled**: Ready for React frontend
- **WebSocket Streams**: Real-time data push
- **Pydantic Models**: Type-safe request/response schemas
- **Background Tasks**: Asynchronous model training
- **Streaming SSE**: Real-time mentor chat responses

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND (React)                         │
│                    REST API + WebSocket Client                   │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           │ HTTP/WS
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API GATEWAY (FastAPI)                       │
│  /api/models  /api/mentor  /api/backtest  /api/risk  /ws/*     │
└──────────────────────┬──────────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   THE        │ │  SENTIMENT   │ │  EXECUTION   │
│   COUNCIL    │ │   ENGINE     │ │   ENGINE     │
│              │ │              │ │              │
│ • 6 Agents   │ │ • NewsAPI    │ │ • Portfolio  │
│ • 1 CIO      │ │ • FinBERT    │ │ • Trades     │
│ • LangGraph  │ │ • GPU        │ │ • P&L        │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       │                │                │
       ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                   MAIN ORCHESTRATOR (main.py)                    │
│   1. Data Ingestion  →  2. Sentiment  →  3. AI Predictions     │
│   4. Council Vote    →  5. Execute Trades                       │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│            POSTGRESQL 15.3 + TIMESCALEDB 2.11.1                 │
│  • market_data_equity  • news_sentiment  • ai_predictions       │
│  • paper_trades  • market_regimes  • council_decisions          │
└─────────────────────────────────────────────────────────────────┘
```

### **Data Flow**

1. **Ingestion** → `live_data_ingest.py` fetches OHLCV from yfinance, calculates indicators
2. **Sentiment** → `sentiment_engine.py` fetches news, analyzes with FinBERT
3. **Feature Engineering** → `main.py` builds 15-feature vectors from database
4. **ML Prediction** → RandomForest generates BUY/SELL/HOLD signal + confidence
5. **Council Deliberation** → 6 agents analyze, CIO makes final decision
6. **Execution** → `execution_engine.py` simulates trade, updates portfolio
7. **API Serving** → `api_server.py` exposes data to frontend via REST/WebSocket

---

## 🛠️ Technology Stack

### **Backend**
- **Python 3.10+** - Core language
- **FastAPI** - Modern async web framework
- **Uvicorn** - ASGI server
- **Pydantic** - Data validation

### **Machine Learning**
- **scikit-learn** - RandomForest classifier
- **XGBoost** - Gradient boosting
- **Optuna** - Hyperparameter optimization
- **Joblib** - Model serialization
- **PyTorch** - FinBERT inference
- **Transformers** - Hugging Face NLP models

### **Multi-Agent AI**
- **LangChain** - LLM orchestration framework
- **LangGraph** - Stateful multi-agent workflows
- **Groq** - Ultra-fast LLM inference (llama-3.1-8b-instant)

### **Data & Storage**
- **PostgreSQL 15.3** - Relational database
- **TimescaleDB 2.11.1** - Time-series extension
- **SQLAlchemy** - ORM and query builder
- **psycopg2** - PostgreSQL adapter
- **Pandas** - Data manipulation
- **NumPy** - Numerical computing

### **Market Data**
- **yfinance** - Yahoo Finance API client
- **NewsAPI** - News article aggregator

### **DevOps**
- **Docker** - Containerization (database only)
- **Docker Compose** - Multi-container orchestration
- **python-dotenv** - Environment management

---

## 🚀 Quick Start

### **Prerequisites**
- Python 3.10 or higher
- Docker Desktop
- 8GB RAM (16GB recommended for ML training)
- NVIDIA GPU (optional, for FinBERT acceleration)

### **1. Clone Repository**
```bash
git clone https://github.com/yourusername/vedaq-ai-hedge-fund.git
cd vedaq-ai-hedge-fund
```

### **2. Environment Setup**
```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Mac/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### **3. Configure Environment Variables**
Copy `.env.example` to `.env` and add your API keys:
```env
# Required API Keys
GROQ_API_KEY=your_groq_api_key_here
NEWS_API_KEY=your_news_api_key_here

# Database (Docker defaults)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=quant_db
DB_USER=postgres
DB_PASSWORD=postgres

# Trading Configuration
INITIAL_CAPITAL=100000
MAX_POSITION_SIZE=0.20
SYMBOLS=NVDA,GOOGL,META,AAPL,MSFT
```

### **4. Start Database**
```bash
docker-compose up -d
```

This starts PostgreSQL with TimescaleDB and automatically initializes the schema.

### **5. Populate Data**
```bash
# Ingest historical market data
python scripts/simple_ingest.py

# Calculate market regimes
python scripts/populate_market_regimes.py

# Train ML models (5-10 minutes)
python scripts/train_optimized_models.py
```

### **6. Run Trading System**
```bash
# Run full pipeline (3-4 minutes)
python main.py
```

### **7. Start API Server**
```bash
# Start API for frontend
python -m uvicorn scripts.api_server:app --host 0.0.0.0 --port 8000
```

**API Documentation:** http://localhost:8000/docs

---

## 📡 API Documentation

### **REST Endpoints**

#### **Health Check**
```http
GET /health
```

#### **Model Management**
```http
GET  /api/models              # List available models
POST /api/models/train        # Start training job
GET  /api/models/train/status/{task_id}  # Check progress
```

#### **Trading Mentor (Streaming)**
```http
POST /api/mentor/chat         # Streaming SSE chat response
Content-Type: application/json
{
  "message": "What's your analysis on NVDA?",
  "context_window": 10,
  "symbol": "NVDA"
}
```

#### **Backtesting**
```http
POST /api/backtest/quick      # Run quick backtest
{
  "fast_ma": 10,
  "slow_ma": 50,
  "confidence_threshold": 0.7,
  "position_size": 0.2
}
```

#### **Risk Management**
```http
GET  /api/risk/regime         # Current market regime
POST /api/risk/stress-test    # Run stress test simulation
```

### **WebSocket Streams**

#### **AI Signals Stream**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/signals');
ws.onmessage = (event) => {
  const signal = JSON.parse(event.data);
  // { symbol, signal, confidence, predicted_return, timestamp }
};
```

#### **Portfolio Updates Stream**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/portfolio');
ws.onmessage = (event) => {
  const portfolio = JSON.parse(event.data);
  // { total_value, cash, positions, daily_pnl, total_pnl, timestamp }
};
```

---

## 📂 Project Structure

```
vedaq-ai-hedge-fund/
├── .env                          # Environment variables (create from .env.example)
├── .env.example                  # Environment template
├── .gitignore                    # Git ignore rules
├── docker-compose.yml            # Database container config
├── schema.sql                    # PostgreSQL database schema
├── requirements.txt              # Python dependencies
├── main.py                       # Main orchestrator (5-step pipeline)
├── start_api.bat                 # Windows API startup script
│
├── scripts/
│   ├── api_server.py             # FastAPI REST + WebSocket server
│   ├── the_council.py            # Multi-agent decision system
│   ├── sentiment_engine.py       # NewsAPI + FinBERT sentiment analysis
│   ├── execution_engine.py       # Paper trading execution
│   ├── live_data_ingest.py       # Real-time market data fetcher
│   ├── train_optimized_models.py # ML model training with Optuna
│   ├── populate_market_regimes.py # Regime classification
│   ├── setup_market_regimes_table.py # Regime table initialization
│   ├── simple_ingest.py          # Bulk historical data ingestion
│   ├── test_patches.py           # System verification tests
│   └── cleanup_project.py        # Project cleanup utility
│
├── scripts/models/               # Trained ML models
│   ├── Optimized_RF/             # RandomForest (production)
│   │   ├── RandomForest_model.pkl
│   │   └── feature_names.txt
│   └── Optimized_XGB/            # XGBoost (experimental)
│
├── logs/                         # Application logs
└── docs/
    ├── README.md                 # This file
    ├── SETUP.md                  # Detailed setup guide
    └── QUICK_START.md            # Quick start for frontend devs
```

---

## 🧩 Core Components

### **1. main.py - Orchestrator**
**Purpose**: Master coordinator for daily trading operations  
**Workflow**:
1. **STEP 1**: Data Ingestion - Fetch latest OHLCV + calculate indicators
2. **STEP 2**: Sentiment Analysis - Analyze news with FinBERT
3. **STEP 3**: AI Predictions - Generate ML signals for all symbols
4. **STEP 4**: Council Deliberation - Multi-agent voting per symbol
5. **STEP 5**: Trade Execution - Execute approved trades, update portfolio

**Runtime**: ~3-4 minutes for 5 symbols  
**Output**: Daily report with portfolio status and P&L

---

### **2. the_council.py - Multi-Agent System**
**Purpose**: Collaborative AI decision-making using LangGraph  
**Agents**:
- **Market Analyst**: Technical analysis, chart patterns, support/resistance
- **Sentiment Analyst**: News sentiment, social media trends
- **Volatility Analyst**: ATR, VIX correlation, risk metrics
- **Macro Analyst**: Economic indicators, sector rotation
- **Regime Analyst**: Bull/bear/crash classification
- **Risk Manager**: Position sizing, portfolio exposure
- **CIO**: Final aggregation and decision

**LLM**: Groq (llama-3.1-8b-instant) with rate limiting  
**Output**: BUY/SELL/HOLD with confidence score and reasoning

---

### **3. sentiment_engine.py - Sentiment Analysis**
**Purpose**: Real-time news sentiment using FinBERT  
**Pipeline**:
1. Fetch articles from NewsAPI (last 24 hours)
2. Deduplicate by URL
3. Batch inference with FinBERT (GPU-accelerated)
4. Store results in `news_sentiment` table
5. Calculate rolling average sentiment score

**Model**: ProsusAI/finbert (438MB)  
**Performance**: ~50 articles/second with GPU  
**Optimization**: Shared resource pattern (single model load)

---

### **4. execution_engine.py - Trading Engine**
**Purpose**: Simulate trade execution with portfolio management  
**Features**:
- Position tracking (current holdings)
- Cash management ($100,000 starting capital)
- P&L calculation (realized + unrealized)
- Max position size enforcement (20%)
- Trade history persistence
- Portfolio summary reports

**Database Tables**:
- `paper_trades` - Trade execution history
- Portfolio state calculated dynamically from trades

---

### **5. live_data_ingest.py - Data Pipeline**
**Purpose**: Fetch and process market data with technical indicators  
**Technical Indicators**:
- **Moving Averages**: SMA 5, 10, 20, 50, 200
- **Oscillators**: RSI (14), Stochastic K/D, CCI
- **Volatility**: ATR (14), Bollinger Bands (20, 2σ)
- **Volume**: OBV (On-Balance Volume)
- **Returns**: 1D, 5D, 10D price changes

**Data Source**: yfinance (Yahoo Finance)  
**Storage**: TimescaleDB with automatic compression  
**Update Frequency**: Called by main.py at start of each run

---

### **6. train_optimized_models.py - ML Training**
**Purpose**: Train and optimize ML models using Optuna  
**Models**:
- **RandomForest**: 100 estimators, max_depth=11, log2 features
- **XGBoost**: learning_rate=0.01, max_depth=6 (experimental)

**Hyperparameter Tuning**:
- Optuna with 50 trials
- Precision as optimization metric
- 5-fold cross-validation

**Feature Engineering** (15 features):
- regime_label (encoded: bear=0, bull=1, crash=2)
- return_1d, return_5d
- sma_5, sma_10, sma_20, sma_50
- rsi_14, atr_14
- momentum_5, momentum_10
- volume_ratio
- price_vs_sma5, price_vs_sma20, price_vs_sma50

**Output**: `scripts/models/Optimized_RF/RandomForest_model.pkl` (1431 KB)

---

### **7. api_server.py - REST API**
**Purpose**: FastAPI server connecting backend to React frontend  
**Features**:
- CORS middleware for cross-origin requests
- Pydantic models for type safety
- Background task management
- WebSocket connection manager
- Streaming SSE for chat mentor
- Auto-generated OpenAPI docs

**Endpoints**: 15+ REST endpoints + 2 WebSocket channels  
**Port**: 8000 (configurable)  
**Docs**: http://localhost:8000/docs

---

### **8. populate_market_regimes.py**
**Purpose**: Calculate and store market regime classifications  
**Algorithm**:
- Volatility analysis (rolling 20-day std dev)
- Trend detection (50-day SMA slope)
- Regime labeling: bull, bear, crash, recovery

**Database Table**: `market_regimes`  
**Usage**: Used as feature in ML models

---

### **9. simple_ingest.py**
**Purpose**: Bulk historical data ingestion for initial setup  
**Data Range**: Configurable (default: last 3 years)  
**Symbols**: NVDA, GOOGL, META, AAPL, MSFT  
**Runtime**: ~2-3 minutes for 5 symbols

---

## 🗄️ Database Schema

### **market_data_equity**
Primary market data with technical indicators
```sql
time         TIMESTAMPTZ  -- Timestamp
symbol       VARCHAR(10)  -- Ticker symbol
close        NUMERIC      -- Closing price
open, high, low, volume   -- OHLCV data
sma_5, sma_10, sma_20, sma_50, sma_200  -- Moving averages
rsi_14       NUMERIC      -- Relative Strength Index
atr_14       NUMERIC      -- Average True Range
bb_upper, bb_middle, bb_lower -- Bollinger Bands
stoch_k, stoch_d -- Stochastic oscillator
obv          BIGINT       -- On-Balance Volume
return_1d, return_5d, return_10d -- Price returns
```

### **news_sentiment**
News articles with FinBERT sentiment scores
```sql
article_id       SERIAL      -- Unique ID
symbol           VARCHAR(10) -- Related ticker
headline         TEXT        -- Article headline
sentiment_score  NUMERIC     -- -1.0 to 1.0
sentiment_label  VARCHAR(20) -- positive/negative/neutral
source, url      TEXT        -- Article source
time             TIMESTAMPTZ -- Analysis timestamp
```

### **ai_predictions**
ML model predictions
```sql
prediction_id    SERIAL      -- Unique ID
symbol           VARCHAR(10) -- Ticker symbol
model_name       VARCHAR(50) -- Model identifier
predicted_signal VARCHAR(10) -- BUY/SELL/HOLD
confidence       NUMERIC     -- 0.0 to 1.0
time             TIMESTAMPTZ -- Prediction timestamp
```

### **paper_trades**
Trade execution history
```sql
trade_id        SERIAL       -- Unique ID
symbol          VARCHAR(10)  -- Ticker symbol
action          VARCHAR(10)  -- BUY/SELL/HOLD
quantity        INT          -- Number of shares
price           NUMERIC      -- Execution price
total_cost      NUMERIC      -- Total trade value
pnl             NUMERIC      -- Profit/loss
portfolio_value NUMERIC      -- Total portfolio value
time            TIMESTAMPTZ  -- Execution timestamp
```

### **market_regimes**
Market regime classifications
```sql
time            TIMESTAMPTZ  -- Timestamp
symbol          VARCHAR(10)  -- Ticker symbol
regime_label    VARCHAR(20)  -- bull/bear/crash/recovery
confidence      NUMERIC      -- Regime confidence
```

### **council_decisions**
Multi-agent deliberation logs
```sql
decision_id     SERIAL       -- Unique ID
symbol          VARCHAR(10)  -- Ticker symbol
final_decision  VARCHAR(10)  -- BUY/SELL/HOLD
confidence      NUMERIC      -- Decision confidence
market_vote, sentiment_vote, volatility_vote, 
macro_vote, regime_vote, risk_vote VARCHAR(10) -- Agent votes
cio_reasoning   TEXT         -- CIO explanation
time            TIMESTAMPTZ  -- Decision timestamp
```

---

## 📊 Performance

### **Model Performance**
- **RandomForest**: 0.5383 training precision, 0.5153 test precision
- **Training Data**: 32,295 rows (2022-2026)
- **Features**: 15 engineered features
- **Inference Time**: <50ms per prediction

### **System Performance**
- **Pipeline Duration**: 3-4 minutes (5 symbols)
- **FinBERT Inference**: 50 articles/second (GPU)
- **API Latency**: <100ms average response time
- **Database Queries**: <10ms for recent data

### **Trading Performance** (Paper Trading)
- **Starting Capital**: $100,000
- **Current Portfolio**: Check with `docker exec timescaledb psql -U postgres -d quant_db -c "SELECT * FROM portfolio_summary;"`
- **Trade History**: All trades logged in `paper_trades` table

### **Rate Limits**
- **NewsAPI**: 500 requests/day (developer tier)
- **Groq**: 30 requests/minute
- **yfinance**: No official limit (respects robots.txt)

---

## 🤝 Contributing

We welcome contributions! Here's how to get started:

### **Development Setup**
1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/vedaq-ai-hedge-fund.git`
3. Create a branch: `git checkout -b feature/amazing-feature`
4. Install dev dependencies: `pip install -r requirements.txt`
5. Make your changes
6. Run tests: `python scripts/test_patches.py`
7. Commit: `git commit -m 'Add amazing feature'`
8. Push: `git push origin feature/amazing-feature`
9. Open a Pull Request

### **Code Style**
- Follow PEP 8
- Use type hints
- Add docstrings for functions/classes
- Keep functions under 50 lines
- Write meaningful commit messages

### **Testing**
```bash
# Run verification tests
python scripts/test_patches.py

# Test API endpoints
python -m pytest tests/  # (create tests/ directory)
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## ⚠️ Disclaimer

**This is a research and educational project for paper trading only.**

- Not financial advice
- Past performance ≠ future results  
- Use at your own risk
- No guarantees on profitability
- Always do your own due diligence

For real trading, consult with licensed financial advisors.

---

## 📧 Contact & Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/vedaq-ai-hedge-fund/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/vedaq-ai-hedge-fund/discussions)
- **Email**: your.email@example.com

---

## 🙏 Acknowledgments

- **Groq** - Ultra-fast LLM inference
- **Hugging Face** - FinBERT model
- **NewsAPI** - News aggregation
- **TimescaleDB** - Time-series database
- **FastAPI** - Modern web framework
- **LangChain/LangGraph** - Multi-agent orchestration

---

## 🚀 Roadmap

- [ ] Real broker integration (Alpaca/Interactive Brokers)
- [ ] Advanced risk management (stop-loss, trailing stops)
- [ ] Portfolio optimization (Markowitz, Kelly Criterion)
- [ ] Additional asset classes (crypto, forex, options)
- [ ] Walk-forward backtesting framework
- [ ] Web dashboard (React frontend)
- [ ] Mobile app (React Native)
- [ ] Email/SMS alerts
- [ ] Model ensemble (XGBoost + Neural Networks)
- [ ] Reinforcement learning agents

---

Made with ❤️ by the VEDAQ Team
