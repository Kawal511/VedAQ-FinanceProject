-- ============================================
-- AI Council Hedge Fund - Local Schema (Standard PostgreSQL)
-- ============================================

-- Master list of tradeable symbols
CREATE TABLE IF NOT EXISTS tickers (
    ticker_id       SERIAL PRIMARY KEY,
    symbol          VARCHAR(10) UNIQUE NOT NULL,
    company_name    VARCHAR(255),
    sector          VARCHAR(100),
    industry        VARCHAR(100),
    market_cap      BIGINT,
    is_active       BOOLEAN DEFAULT TRUE,
    parent_index    VARCHAR(10) DEFAULT 'SP500',
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_tickers_symbol ON tickers(symbol);
CREATE INDEX idx_tickers_active ON tickers(is_active) WHERE is_active = TRUE;

-- OHLCV data
CREATE TABLE IF NOT EXISTS market_data_equity (
    time            TIMESTAMPTZ NOT NULL,
    symbol          VARCHAR(10) NOT NULL,
    timeframe       VARCHAR(10) DEFAULT '1d',
    open            NUMERIC(12, 4),
    high            NUMERIC(12, 4),
    low             NUMERIC(12, 4),
    close           NUMERIC(12, 4),
    adj_close       NUMERIC(12, 4),
    volume          BIGINT,
    turnover        NUMERIC(18, 2),
    vwap            NUMERIC(12, 4),
    sma_5           NUMERIC(12, 4),
    sma_10          NUMERIC(12, 4),
    sma_20          NUMERIC(12, 4),
    sma_50          NUMERIC(12, 4),
    sma_200         NUMERIC(12, 4),
    rsi_14          NUMERIC(6, 2),
    stoch_k         NUMERIC(6, 2),
    stoch_d         NUMERIC(6, 2),
    cci_14          NUMERIC(8, 2),
    atr_14          NUMERIC(12, 4),
    bb_upper        NUMERIC(12, 4),
    bb_middle       NUMERIC(12, 4),
    bb_lower        NUMERIC(12, 4),
    obv             BIGINT,
    return_1d       NUMERIC(8, 6),
    return_5d       NUMERIC(8, 6),
    return_10d      NUMERIC(8, 6),
    PRIMARY KEY (time, symbol, timeframe)
);

CREATE INDEX idx_market_data_symbol ON market_data_equity(symbol, time DESC);
CREATE INDEX idx_market_data_time ON market_data_equity(time DESC);

-- Article sentiment analysis
CREATE TABLE IF NOT EXISTS news_sentiment (
    article_id          SERIAL PRIMARY KEY,
    symbol              VARCHAR(10) NOT NULL,
    headline            TEXT NOT NULL,
    description         TEXT,
    content             TEXT,
    sentiment_score     NUMERIC(5, 4),
    sentiment_label     VARCHAR(20),
    source              VARCHAR(100),
    author              VARCHAR(255),
    url                 TEXT UNIQUE,
    published_at        TIMESTAMPTZ,
    time                TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_news_symbol_time ON news_sentiment(symbol, time DESC);

-- ML model predictions
CREATE TABLE IF NOT EXISTS ai_predictions (
    prediction_id       SERIAL PRIMARY KEY,
    symbol              VARCHAR(10) NOT NULL,
    model_name          VARCHAR(50) NOT NULL,
    predicted_signal    VARCHAR(10) NOT NULL,
    confidence          NUMERIC(5, 4),
    predicted_return    NUMERIC(8, 6),
    feature_importance  JSONB,
    metadata            JSONB,
    time                TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_predictions_symbol_time ON ai_predictions(symbol, time DESC);

-- Execution history and P&L tracking
CREATE TABLE IF NOT EXISTS paper_trades (
    trade_id            SERIAL PRIMARY KEY,
    symbol              VARCHAR(10) NOT NULL,
    action              VARCHAR(10) NOT NULL,
    quantity            INT,
    price               NUMERIC(12, 2),
    total_cost          NUMERIC(12, 2),
    commission          NUMERIC(8, 2) DEFAULT 0.00,
    pnl                 NUMERIC(12, 2),
    portfolio_value     NUMERIC(15, 2),
    cash_balance        NUMERIC(15, 2),
    position_size       NUMERIC(5, 4),
    notes               TEXT,
    time                TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_trades_symbol_time ON paper_trades(symbol, time DESC);

-- Regime classification
CREATE TABLE IF NOT EXISTS market_regimes (
    regime_id           SERIAL PRIMARY KEY,
    time                TIMESTAMPTZ NOT NULL,
    symbol              VARCHAR(10) NOT NULL,
    regime_label        VARCHAR(20) NOT NULL,
    confidence          NUMERIC(5, 4),
    volatility          NUMERIC(8, 6),
    trend_strength      NUMERIC(5, 4),
    metadata            JSONB,
    UNIQUE (time, symbol)
);

CREATE INDEX idx_regimes_symbol_time ON market_regimes(symbol, time DESC);

-- Multi-agent deliberation logs
CREATE TABLE IF NOT EXISTS council_decisions (
    decision_id         SERIAL PRIMARY KEY,
    symbol              VARCHAR(10) NOT NULL,
    final_decision      VARCHAR(10) NOT NULL,
    confidence          NUMERIC(5, 4),
    market_vote         VARCHAR(10),
    sentiment_vote      VARCHAR(10),
    volatility_vote     VARCHAR(10),
    macro_vote          VARCHAR(10),
    regime_vote         VARCHAR(10),
    risk_vote           VARCHAR(10),
    cio_reasoning       TEXT,
    agent_summaries     JSONB,
    execution_approved  BOOLEAN DEFAULT FALSE,
    time                TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_council_symbol_time ON council_decisions(symbol, time DESC);

-- Application logs and errors
CREATE TABLE IF NOT EXISTS system_logs (
    log_id              SERIAL PRIMARY KEY,
    log_level           VARCHAR(20) NOT NULL,
    logger_name         VARCHAR(100),
    message             TEXT NOT NULL,
    exception_trace     TEXT,
    metadata            JSONB,
    time                TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_logs_time ON system_logs(time DESC);

-- Portfolio summary view
CREATE OR REPLACE VIEW portfolio_summary AS
SELECT 
    symbol,
    SUM(CASE WHEN action = 'BUY' THEN quantity ELSE -quantity END) as current_position,
    AVG(CASE WHEN action = 'BUY' THEN price END) as avg_entry_price,
    SUM(pnl) as total_pnl,
    MAX(time) as last_trade_time
FROM paper_trades
WHERE action IN ('BUY', 'SELL')
GROUP BY symbol
HAVING SUM(CASE WHEN action = 'BUY' THEN quantity ELSE -quantity END) > 0;

-- Update timestamp trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to tickers table
CREATE OR REPLACE TRIGGER update_tickers_updated_at
    BEFORE UPDATE ON tickers
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Insert default tickers
INSERT INTO tickers (symbol, company_name, sector, parent_index) VALUES
    ('NVDA', 'NVIDIA Corporation', 'Technology', 'SP500'),
    ('GOOGL', 'Alphabet Inc.', 'Technology', 'SP500'),
    ('META', 'Meta Platforms Inc.', 'Technology', 'SP500'),
    ('AAPL', 'Apple Inc.', 'Technology', 'SP500'),
    ('MSFT', 'Microsoft Corporation', 'Technology', 'SP500')
ON CONFLICT (symbol) DO NOTHING;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO postgres;
