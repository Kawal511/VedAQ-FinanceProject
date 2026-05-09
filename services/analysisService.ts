/**
 * Analysis Service - Fetches deep dive analysis metrics from backend
 */

const API_BASE = 'http://localhost:8000';

export interface DeepDiveMetrics {
  rolling_sharpe: Array<{ time: number; sharpe: number }>;
  drawdown_data: Array<{ date: string; drawdown: number }>;
  monthly_returns: Array<{ month: string; return: number; trades: number }>;
  regime_performance: Array<{ name: string; return: number; trades: number; win_rate: number; fill: string }>;
  feature_importance: Array<{ name: string; score: number }>;
  model_accuracy: Array<{ window: number; accuracy: number }>;
  prediction_calibration: {
    long_signal_precision: number;
    short_signal_precision: number;
    signal_overlap_ratio: number;
  };
  error_analysis: {
    false_positives: number;
    false_negatives: number;
    true_positives: number;
    true_negatives: number;
    total: number;
    fp_rate: number;
    fn_rate: number;
  };
  walk_forward_metrics: {
    training_windows: number;
    avg_oos_sharpe: number;
    consistency_score: number;
  };
  monte_carlo_results: {
    simulations_run: number;
    var_95_1d: number;
    expected_shortfall: number;
  };
}

export async function getDeepDiveAnalysis(): Promise<DeepDiveMetrics> {
  try {
    console.log('🌐 Making API request to:', `${API_BASE}/api/analysis/deep-dive`);
    const response = await fetch(`${API_BASE}/api/analysis/deep-dive`);
    console.log('📡 Response status:', response.status, response.statusText);
    
    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }
    
    const data = await response.json();
    console.log('✅ Parsed JSON data successfully');
    return data;
  } catch (error) {
    console.error('❌ Failed to fetch deep dive analysis:', error);
    throw error;
  }
}
