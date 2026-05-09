import { ModelMetric } from '../types';

const API_BASE_URL = 'http://localhost:8000/api';

export const modelService = {
  async listModels(): Promise<any[]> {
    const res = await fetch(`${API_BASE_URL}/models`);
    if (!res.ok) throw new Error('Failed to fetch models');
    return res.json();
  },

  async trainModel(model_type: string, params: Record<string, any> = {}): Promise<any> {
    const res = await fetch(`${API_BASE_URL}/models/train`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model_type, params })
    });
    if (!res.ok) throw new Error('Failed to start training');
    return res.json();
  },

  async getTrainingStatus(task_id: string): Promise<any> {
    const res = await fetch(`${API_BASE_URL}/models/train/status/${task_id}`);
    if (!res.ok) throw new Error('Failed to fetch training status');
    return res.json();
  },

  async getModelMetrics(model_type: string): Promise<any> {
    const res = await fetch(`${API_BASE_URL}/models/${model_type}/metrics`);
    if (!res.ok) throw new Error('Failed to fetch model metrics');
    return res.json();
  }
};
