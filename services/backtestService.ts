/**
 * Backtest Service - API calls for strategy testing
 */

const API_BASE = 'http://localhost:8000';

export interface BacktestRequest {
  fast_ma: number;
  slow_ma: number;
  confidence_threshold: number;
  position_size: number;
}

export interface BacktestResults {
  cagr: number;
  max_drawdown: number;
  sharpe_ratio: number;
  total_trades: number;
  win_rate: number;
  start_date: string;
  end_date: string;
}

export async function runQuickBacktest(params: BacktestRequest): Promise<BacktestResults> {
  try {
    const response = await fetch(`${API_BASE}/api/backtest/quick`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(params)
    });
    
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    
    const data = await response.json();
    return data;
  } catch (error) {
    console.error('Failed to run backtest:', error);
    throw error;
  }
}

export async function getModelInfo() {
  try {
    const response = await fetch(`${API_BASE}/api/models/info`);
    
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to get model info:', error);
    throw error;
  }
}

export async function getModelPredictions(symbol: string, limit: number = 100) {
  try {
    const response = await fetch(`${API_BASE}/api/models/predictions?symbol=${symbol}&limit=${limit}`);
    
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to get predictions:', error);
    throw error;
  }
}

export async function validateStrategy(config: any) {
  try {
    const response = await fetch(`${API_BASE}/api/strategy/validate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(config)
    });
    
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to validate strategy:', error);
    throw error;
  }
}
