# VEDAQ API Interface Documentation

This document serves as the technical contract between the **React Frontend** and the **Python/Model Backend**. Use these endpoints to connect your RAG models, XGBoost predictors, and quantitative engines.

## 🚀 Core Engine (FastAPI)
**Base URL:** `http://localhost:8000`

---

### 1. Market Data & Data Explorer
Endpoints for high-frequency price data and liquidity metrics.

*   **OHLCV History**
    *   `GET /api/ohlcv?symbol={TICKER}&interval={1m|5m|1h|1d}&period={1mo|1y}`
    *   **Returns:** JSON array for candlestick rendering.
*   **Real-time Quote**
    *   `GET /api/quote?symbol={TICKER}`
    *   **Returns:** Current bid, ask, last price, and daily change.
*   **Symbol Search**
    *   `GET /api/search?q={QUERY}`
    *   **Returns:** Yahoo Finance autocomplete results.

---

### 2. Model Training Page (ML Dashboard)
Connect your **XGBoost**, **LSTM**, or **Random Forest** models here.

*   **Model Inventory**
    *   `GET /api/models`
    *   **Returns:** Metadata for all available models (accuracy, sharpe, last trained).
*   **Training Trigger**
    *   `POST /api/train`
    *   **Body:** `{ "model_type": "xgboost", "features": ["RSI", "MACD"], "params": { "depth": 6, "eta": 0.3 } }`
    *   **Returns:** `task_id` for progress tracking.
*   **Training Progress**
    *   `GET /api/train/status/{task_id}`
    *   **Returns:** Floating point `0.0` to `1.0` and current `loss`.
*   **Performance Metrics**
    *   `GET /api/models/{id}/results`
    *   **Returns:** Confusion matrix data and feature importance vectors for the UI charts.

---

### 3. Trading Mentor (RAG & LLM Analysis)
Connect your **RAG (Retrieval-Augmented Generation)** models for AI-driven mentorship.

*   **Mentor Chat (RAG)**
    *   `POST /api/mentor/chat`
    *   **Body:** `{ "message": "Why did my strategy fail in March 2020?", "context_window": true }`
    *   **RAG Flow:** 
        1. Query Vector DB (Pinecone/Chroma) for trading principles.
        2. Retrieve news for the specified timestamp.
        3. Prompt LLM with retrieved context.
    *   **Returns:** Streaming text response (SSE).
*   **Context Retrieval**
    *   `GET /api/mentor/context?query={STRICT_TOPIC}`
    *   **Returns:** List of retrieved documents/news snippets used by the RAG engine.

---

### 4. Backtesting & Strategy Lab
Connect your **Backtrader** or **VectorBT** engines.

*   **Quick Backtest (MVP)**
    *   `POST /api/backtest/quick`
    *   **Body:** `{ "strategy_id": "SMA_CROSS", "params": { "fast": 10, "slow": 50 } }`
    *   **Returns:** Instant performance snapshot (CAGR, MDD) for the "Strategy Builder" view.
*   **Full Simulation Center**
    *   `POST /api/backtest/run`
    *   **Body:** Detailed strategy object with transaction cost models.
*   **Backtest Results**
    *   `GET /api/backtest/results/{id}`
    *   **Returns:** `equity_curve`, `drawdown_shading`, and `trade_log` for the dashboard visualization.

---

### 5. Risk Management Page
Endpoints for heavy quantitative computation including **GAN-based Synthetic Scenarios** and **Market Regime Detection**.

*   **Regime Classification**
    *   `GET /api/risk/regime`
    *   **Returns:** Current market regime label (e.g., "Trending Up", "High Vol", "Ranging") using Hidden Markov Models (HMM).
*   **Stress Test (GANs)**
    *   `POST /api/risk/stress-test`
    *   **Logic:** Uses a Generative Adversarial Network (GAN) to generate 1,000 "black swan" scenarios based on current volatility.
    *   **Returns:** Probability distribution of portfolio outcomes in synthetic extreme markets.
*   **VaR Calculation**
    *   `GET /api/risk/var?confidence=0.95`
    *   **Returns:** Value at Risk and Expected Shortfall (CVaR).
*   **Correlation Matrix**
    *   `GET /api/risk/correlation`
    *   **Returns:** Symmetric matrix of asset correlations for the interactive heatmap.

---

### 6. Live Monitoring (Real-time Signals)
WebSocket streams for low-latency updates and ML-powered decision support.

*   **Portfolio Stream:** `ws://localhost:8000/ws/portfolio` (Live P&L flashing).
*   **Signal Feed:** `ws://localhost:8000/ws/signals`
    *   **Payload Specification:**
        ```json
        {
          "timestamp": "ISO-8601",
          "ticker": "BTC-USD",
          "signal": "BUY",
          "confidence": 0.89,
          "regime": "Trending Up",
          "ml_engine": "XGBoost-V2"
        }
        ```

---

## 🛠 Integration Steps
1.  **Define Model Class:** Implement your model in `backend/models/`.
2.  **Expose in FastAPI:** Add the `@app.post` or `@app.get` route in your main Python API file.
3.  **Data Mapping:** Ensure the JSON output matches the React component's expected interface (see `types.ts`).
