# 🚀 VEDAQ Quick Start

> **Get up and running in 5 minutes** - For Frontend Developers & New Contributors

---

## Prerequisites

- Python 3.10+ installed
- Docker Desktop installed and running
- Git (to clone the repo)
- 5GB free disk space

---

## Setup Steps

### 1️⃣ Clone & Navigate
```bash
git clone https://github.com/yourusername/vedaq-ai-hedge-fund.git
cd vedaq-ai-hedge-fund
```

### 2️⃣ Configure Environment
Copy the example environment file:

**Windows:**
```powershell
Copy-Item .env.example .env
```

**Mac/Linux:**
```bash
cp .env.example .env
```

Edit `.env` and add your API keys:
```env
GROQ_API_KEY=your_groq_api_key_here
NEWS_API_KEY=your_news_api_key_here

# Database (don't change)
DB_HOST=localhost
DB_PORT=5432
DB_NAME=quant_db
DB_USER=postgres
DB_PASSWORD=postgres

# Trading Config
INITIAL_CAPITAL=100000
MAX_POSITION_SIZE=0.20
SYMBOLS=NVDA,GOOGL,META,AAPL,MSFT
```

### 3️⃣ Start Database
```bash
docker-compose up -d
```

**This starts PostgreSQL + TimescaleDB** (~30 seconds, 200MB download)

Verify it's running:
```bash
docker ps
```
You should see `timescaledb` container.

### 4️⃣ Install Python Dependencies

**Create virtual environment:**
```bash
python -m venv .venv
```

**Activate:**
```bash
# Windows
.venv\Scripts\activate

# Mac/Linux
source .venv/bin/activate
```

**Install packages** (takes 10-15 minutes):
```bash
pip install -r requirements.txt
```

### 5️⃣ Populate Initial Data
```bash
# Fetch market data
python scripts/simple_ingest.py

# Calculate market regimes
python scripts/populate_market_regimes.py

# Train ML models (5-10 minutes)
python scripts/train_optimized_models.py
```

---

## Running the System

### Option A: Trading Pipeline (Full System)
```bash
python main.py
```

**This runs the complete 5-step pipeline:**
1. Data Ingestion
2. Sentiment Analysis
3. AI Predictions
4. Council Deliberation
5. Trade Execution

**Duration:** ~3-4 minutes  
**Output:** Daily report with trades and portfolio status

---

### Option B: API Server (For Frontend)
```bash
python -m uvicorn scripts.api_server:app --host 0.0.0.0 --port 8000
```

**API Endpoints Available:**
- Health: `GET http://localhost:8000/health`
- Models: `GET http://localhost:8000/api/models`
- Chat: `POST http://localhost:8000/api/mentor/chat`
- Backtest: `POST http://localhost:8000/api/backtest/quick`
- Signals: `ws://localhost:8000/ws/signals`
- Portfolio: `ws://localhost:8000/ws/portfolio`

**API Documentation:** http://localhost:8000/docs (Swagger UI)

---

## Frontend Development

### Database Connection
Your React app can connect directly to the database:

```javascript
// PostgreSQL connection
const pool = new Pool({
  host: 'localhost',
  port: 5432,
  database: 'quant_db',
  user: 'postgres',
  password: 'postgres'
});

// Example query
const trades = await pool.query(
  'SELECT * FROM paper_trades ORDER BY time DESC LIMIT 10'
);
```

### Key Tables
- `market_data_equity` - Price data + technical indicators
- `news_sentiment` - News articles with FinBERT scores
- `ai_predictions` - ML model signals
- `paper_trades` - Trade execution history
- `portfolio_summary` (view) - Current positions

### REST API
```javascript
// Fetch models
fetch('http://localhost:8000/api/models')
  .then(res => res.json())
  .then(models => console.log(models));

// WebSocket for real-time signals
const ws = new WebSocket('ws://localhost:8000/ws/signals');
ws.onmessage = (event) => {
  const signal = JSON.parse(event.data);
  console.log('New signal:', signal);
};
```

---

## Daily Usage

Once setup is complete, daily usage is simple:

```bash
# 1. Start database
docker-compose up -d

# 2. Activate Python environment
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux

# 3. Run trading pipeline
python main.py

# OR start API server
python -m uvicorn scripts.api_server:app --host 0.0.0.0 --port 8000
```

---

## Troubleshooting

### Database won't start?
```bash
# Check logs
docker logs timescaledb

# Restart
docker-compose down
docker-compose up -d
```

### Port 5432 already in use?
Another PostgreSQL is running. Either:
1. Stop it: `sudo service postgresql stop` (Linux)
2. Or change port in `docker-compose.yml`:
```yaml
ports:
  - "5433:5432"  # Use 5433 instead
```

### Python packages failing?
- Ensure Python 3.10+: `python --version`
- Try upgrading pip: `pip install --upgrade pip`
- Check disk space: Need 5GB free

### API server shutting down?
- Check if port 8000 is free
- Look for errors in terminal output
- Verify `.env` file exists and is valid

---

## Next Steps

1. **Read the full README.md** for architecture details
2. **Check SETUP.md** for advanced configuration
3. **Explore API docs** at http://localhost:8000/docs
4. **Query the database** to see your data:
```bash
docker exec timescaledb psql -U postgres -d quant_db
```

5. **Run verification tests:**
```bash
python scripts/test_patches.py
```

---

## Need Help?

- **Documentation**: See README.md and SETUP.md
- **Issues**: https://github.com/yourusername/vedaq-ai-hedge-fund/issues
- **API Docs**: http://localhost:8000/docs (when server running)
- **Database Schema**: See `schema.sql`

---

**You're all set! Happy coding! 🚀**
