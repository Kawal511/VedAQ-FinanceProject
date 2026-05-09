// services/riskService.ts
// Service for Risk Control Center API integration

export interface StressTestRequest {
  scenario: string;
  severity: number;
}

export interface StressTestResponse {
  scenario: string;
  portfolio_impact: number;
  probability: number;
  var_95: number;
  cvar_95: number;
  distribution: number[];
}

export interface MarketRegime {
  regime: string;
  confidence: number;
  volatility: number;
  timestamp: string;
}

export interface PortfolioMetrics {
  var_95: number;
  cvar_95: number;
  beta: number;
  margin_usage: number;
  total_exposure: number;
  cash_reserves: number;
  leverage_ratio: number;
  sharpe_ratio?: number;
}

export interface PositionExposure {
  symbol: string;
  exposure_pct: number;
  value: number;
  sector: string;
  beta: number;
}

export interface SectorExposure {
  sector: string;
  exposure_pct: number;
  total_value: number;
  position_count: number;
}

export interface RiskLimit {
  name: string;
  current: number;
  limit: number;
  utilization: number; // 0-1
  status: 'normal' | 'warning' | 'breach';
}

export interface BreachEvent {
  id: string;
  timestamp: string;
  limit_name: string;
  current_value: number;
  limit_value: number;
  action_taken: string;
  resolved: boolean;
}

export interface CorrelationMatrix {
  symbols: string[];
  matrix: number[][]; // 2D correlation matrix
}

const API_BASE_URL = 'http://localhost:8000/api';

export const riskService = {
  // Market regime analysis
  async getMarketRegime(symbol?: string): Promise<MarketRegime> {
    const url = symbol 
      ? `${API_BASE_URL}/risk/regime?symbol=${encodeURIComponent(symbol)}`
      : `${API_BASE_URL}/risk/regime`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch market regime');
    return res.json();
  },

  // Stress testing
  async runStressTest(request: StressTestRequest): Promise<StressTestResponse> {
    const res = await fetch(`${API_BASE_URL}/risk/stress-test`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request)
    });
    if (!res.ok) throw new Error('Failed to run stress test');
    return res.json();
  },

  // Portfolio risk metrics
  async getPortfolioMetrics(): Promise<PortfolioMetrics> {
    const res = await fetch(`${API_BASE_URL}/risk/portfolio/metrics`);
    if (!res.ok) throw new Error('Failed to fetch portfolio metrics');
    return res.json();
  },

  // Position exposure analysis
  async getPositionExposure(): Promise<PositionExposure[]> {
    const res = await fetch(`${API_BASE_URL}/risk/exposure/positions`);
    if (!res.ok) throw new Error('Failed to fetch position exposure');
    return res.json();
  },

  // Sector exposure analysis
  async getSectorExposure(): Promise<SectorExposure[]> {
    const res = await fetch(`${API_BASE_URL}/risk/exposure/sectors`);
    if (!res.ok) throw new Error('Failed to fetch sector exposure');
    return res.json();
  },

  // Risk limits and configuration
  async getRiskLimits(): Promise<RiskLimit[]> {
    const res = await fetch(`${API_BASE_URL}/risk/limits`);
    if (!res.ok) throw new Error('Failed to fetch risk limits');
    return res.json();
  },

  async updateRiskLimit(limitName: string, newValue: number): Promise<void> {
    const res = await fetch(`${API_BASE_URL}/risk/limits/${encodeURIComponent(limitName)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ value: newValue })
    });
    if (!res.ok) throw new Error('Failed to update risk limit');
  },

  // Breach history
  async getBreachHistory(limit?: number): Promise<BreachEvent[]> {
    const url = limit 
      ? `${API_BASE_URL}/risk/breaches?limit=${limit}`
      : `${API_BASE_URL}/risk/breaches`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch breach history');
    return res.json();
  },

  // Correlation matrix
  async getCorrelationMatrix(symbols?: string[]): Promise<CorrelationMatrix> {
    const url = symbols && symbols.length > 0
      ? `${API_BASE_URL}/risk/correlation?symbols=${symbols.join(',')}`
      : `${API_BASE_URL}/risk/correlation`;
    const res = await fetch(url);
    if (!res.ok) throw new Error('Failed to fetch correlation matrix');
    return res.json();
  },

  // Council risk assessment for a symbol
  async getCouncilRiskAssessment(symbol: string): Promise<any> {
    const res = await fetch(`${API_BASE_URL}/council/analyze?symbol=${encodeURIComponent(symbol)}`);
    if (!res.ok) throw new Error('Failed to fetch council risk assessment');
    return res.json();
  }
};
