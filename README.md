<div align="center">

# 🚀 VEDAQ AI Finance Agent

**Precision Quantitative Research • High-Performance Execution • AI-Powered Trading**

[![React](https://img.shields.io/badge/React-19.2.3-61DAFB?style=for-the-badge&logo=react)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?style=for-the-badge&logo=typescript)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-6.4-646CFF?style=for-the-badge&logo=vite)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-4.1-06B6D4?style=for-the-badge&logo=tailwindcss)](https://tailwindcss.com/)
[![Gemini AI](https://img.shields.io/badge/Gemini-AI-4285F4?style=for-the-badge&logo=google)](https://ai.google.dev/)

</div>

---

## 📖 Overview

**VEDAQ** is a quantitative finance platform with a React UI and a Python FastAPI backend. The UI covers market data, model training, backtesting, risk analytics, and an AI trading mentor. The backend provides REST and WebSocket APIs, runs model training and backtests, and can connect to a PostgreSQL/TimescaleDB instance (with mock data fallbacks when the database is not configured).

> *"Where Deep Research Meets Precision Execution."*

---

## ✨ Features

### 📊 **Data Explorer**
Real-time market data visualization with TradingView integration for NSE/BSE stocks.

### 🧪 **Indicator Lab** 
Build and test custom technical indicators with advanced feature engineering tools.

### 🤖 **ML Dashboard**
Train, evaluate, and deploy machine learning models for price prediction and alpha generation.

### 🧬 **Strategy Builder**
Create sophisticated trading strategies with visual strategy composition tools.

### ⏱️ **Simulation Center**
Comprehensive backtesting engine to validate strategies against historical data.

### 📈 **Real-time Portfolio**
Live portfolio monitoring with P&L tracking and position management.

### 🛡️ **Risk Control Center**
Institutional-grade risk management with exposure limits and drawdown controls.

### 🧠 **AI Trading Mentor**
Gemini AI-powered trading assistant for strategy insights and market analysis.

### 📉 **Deep Dive Analysis**
Advanced analytics for performance attribution and alpha discovery.

---

## 🛠️ Tech Stack

| Category | Technologies |
|----------|-------------|
| **Frontend** | React 19, TypeScript, Tailwind CSS 4 |
| **Build Tool** | Vite 6.4 |
| **Backend API** | FastAPI, Uvicorn |
| **Data** | PostgreSQL / TimescaleDB (optional) |
| **ML** | scikit-learn, XGBoost |
| **AI Mentor** | Backend RAG (optional), Gemini fallback |
| **Charts** | Recharts, TradingView |
| **Animation** | Framer Motion |
| **UI Components** | Radix UI, Lucide Icons |

---

## Architecture

```mermaid
flowchart LR
   User((User))

   subgraph Frontend
      UI[React UI (pages/*)]
      Services[services/*]
   end

   subgraph Backend
      API[FastAPI API (Backend/scripts/api_server.py)]
      ModelTrain[Model training + metrics]
      Backtest[Backtest engine]
      Risk[Risk + analysis endpoints]
      Mentor[RAG mentor]
      Council[Council analysis]
   end

   subgraph Data
      DB[(PostgreSQL / TimescaleDB)]
      Models[(Model artifacts)]
      KB[(trading_knowledge.json)]
   end

   subgraph Batch
      Orchestrator[Daily orchestrator (Backend/main.py)]
      Ingest[Live data ingest]
      Sentiment[Sentiment engine]
      Execution[Paper execution]
   end

   User --> UI --> Services
   Services -->|REST + WebSocket| API
   Services -.->|Mentor fallback| Gemini[Gemini API]

   API --> ModelTrain --> Models
   API --> Backtest --> DB
   API --> Risk --> DB
   API --> Mentor --> KB
   API --> Council --> DB

   Orchestrator --> Ingest --> DB
   Orchestrator --> Sentiment --> DB
   Orchestrator --> Execution --> DB
   Orchestrator --> Council
```

---

## How It Works

1. **Frontend navigation**: `App.tsx` renders pages and calls APIs through `services/*`.
2. **Model training**: the UI triggers `/api/models/train`, which runs `Backend/scripts/train_optimized_models.py` and writes metrics to `Backend/scripts/models/*/metrics.json`.
3. **Backtesting**: `/api/backtest/quick` runs the backtest engine and returns performance metrics to the UI.
4. **Trading mentor**: `/api/mentor/chat` uses the backend RAG system when enabled; if it is unavailable the frontend falls back to Gemini (or local mock responses).
5. **Risk + analytics**: `/api/risk/*` and `/api/analysis/deep-dive` read from the database when available, otherwise they return mock data for development.
6. **Batch workflow**: `Backend/main.py` orchestrates ingestion, sentiment, predictions, council analysis, and paper execution for daily runs.

---

## 🚀 Getting Started

### Prerequisites

- **Node.js** (v18 or higher recommended)
- **npm** or **yarn**
- **Python 3.10+** (for the backend)
- **Gemini API Key** from [Google AI Studio](https://aistudio.google.com/apikey) (optional)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Kawal511/VedAQ-FinanceProject.git
   cd VedAQ-FinanceProject
   ```

2. **Frontend (React)**
   ```bash
   npm install
   ```

   Create a `.env.local` file in the root directory (optional):
   ```env
   VITE_GEMINI_API_KEY=your_gemini_api_key_here
   ```

   Start the UI:
   ```bash
   npm run dev
   ```

   Navigate to [http://localhost:3000](http://localhost:3000)

3. **Backend (FastAPI)**
   ```bash
   cd Backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   # Optional: set GROQ_API_KEY and NEWS_API_KEY in .env
   cd scripts
   python api_server.py
   ```

   API runs on [http://localhost:8000](http://localhost:8000) and docs are at [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 📁 Project Structure

```
VedAQ-FinanceProject/
├── Backend/                # FastAPI backend + trading engine
│   ├── scripts/            # API server, backtests, training, ingestion
│   ├── data/               # Local data and cache
│   ├── requirements.txt    # Backend dependencies
│   └── main.py             # Daily orchestrator
├── api/                    # Vite dev server API helpers
├── components/             # Reusable UI components
│   ├── ui/                 # Core UI primitives
│   ├── Layout.tsx          # Main layout wrapper
│   └── FeaturesSection.tsx # Landing page features
├── pages/                  # Application pages
│   ├── LandingPage.tsx     # Hero landing page
│   ├── MarketData.tsx      # Data Explorer
│   ├── FeatureEngineering.tsx
│   ├── ModelTraining.tsx   # ML Dashboard
│   ├── StrategyLab.tsx     # Strategy Builder
│   ├── Backtesting.tsx     # Simulation Center
│   ├── LiveMonitoring.tsx  # Real-time Portfolio
│   ├── RiskManagement.tsx  # Risk Control
│   ├── TradingMentor.tsx   # AI Mentor
│   └── DeepDiveAnalysis.tsx
├── lib/                    # Utility functions
├── services/               # Frontend API clients
├── src/
│   └── index.css           # Global styles
├── App.tsx                 # Main application component
├── index.tsx               # Application entry point
├── types.ts                # TypeScript type definitions
├── constants.tsx           # Navigation and stock constants
└── vite.config.ts          # Vite configuration
```

---

## 🧩 Supported Stocks

| Stock | TradingView Symbol | Yahoo Finance |
|-------|-------------------|---------------|
| Reliance | NSE:RELIANCE | RELIANCE.NS |
| TCS | NSE:TCS | TCS.NS |
| HDFC Bank | NSE:HDFCBANK | HDFCBANK.NS |
| Infosys | NSE:INFY | INFY.NS |

---

## 📜 Available Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server on port 3000 |
| `npm run build` | Build for production |
| `npm run preview` | Preview production build |

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">

**Built with ❤️ by VEDAQ Labs**

[Website](https://vedaq.ai) • [Documentation](https://docs.vedaq.ai) • [Support](mailto:support@vedaq.ai)

</div>
