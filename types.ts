
export enum PageType {
  MARKET_DATA = 'market-data',
  FEATURE_ENGINEERING = 'feature-engineering',
  MODEL_TRAINING = 'model-training',
  STRATEGY_LAB = 'strategy-lab',
  BACKTESTING = 'backtesting',
  LIVE_MONITORING = 'live-monitoring',
  RISK_MANAGEMENT = 'risk-management',
  TRADING_MENTOR = 'trading-mentor',
  ANALYTICS = 'analytics'
}

export interface Stock {
  name: string;
  tv: string;
  yahoo: string;
}

export interface Trade {
  id: string;
  symbol: string;
  type: 'BUY' | 'SELL';
  price: number;
  quantity: number;
  time: string;
  pnl: number;
}

export interface Position {
  symbol: string;
  avgPrice: number;
  quantity: number;
  currentPrice: number;
  unrealizedPnL: number;
  changePercent: number;
}


export interface ModelMetric {
  accuracy: number;
  sharpe: number;
  drawdown: number;
  trainedAt: string;
}


export interface Quote {
  c: number; // Current price
  d: number; // Change
  dp: number; // Percent change
  h: number; // High price of the day
  l: number; // Low price of the day
  o: number; // Open price of the day
  pc: number; // Previous close price
}

export interface SymbolSearchResult {
  displaySymbol: string;
  symbol: string;
  description: string;
  type: string;
}
export interface StockSearchResult {
  symbol: string;
  name: string;
  price: number;
  yahooSymbol: string;
}

export interface PortfolioPosition {
  symbol: string;
  name: string;
  quantity: number;
  avgPrice: number;
  currentPrice: number;
  pnl: number;
  pnlPercent: number;
  yahooSymbol: string;
}

export interface StockPrice {
  symbol: string;
  price: number;
  change: number;
  changePercent: number;

}
