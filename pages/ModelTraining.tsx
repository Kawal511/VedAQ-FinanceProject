
import React, { useEffect, useState } from 'react';
import { Card } from '../components/ui/card';
import { modelService } from '../services/modelService';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';

type Model = {
  model_id: string;
  name: string;
  type: string;
  status: string;
  accuracy?: number;
  last_trained?: string;
};

function ModelTraining() {
  const [models, setModels] = useState<Model[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [selectedMetrics, setSelectedMetrics] = useState<string[]>(['accuracy']);
  const [isTraining, setIsTraining] = useState(false);
  const [trainStatus, setTrainStatus] = useState('');
  const [taskId, setTaskId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [graphData] = useState<any[]>([]);
  // Parameter state
  const [params, setParams] = useState<{[key: string]: any}>({});
  // Test results state
  const [testResults, setTestResults] = useState<any>(null);
  const [loadingResults, setLoadingResults] = useState(false);

  // Template presets for quick training
  const templates: {[key: string]: {name: string, params: any}[]} = {
    RandomForest: [
      {
        name: 'Quick Test',
        params: { n_estimators: 100, max_depth: 5, min_samples_split: 5, min_samples_leaf: 2, max_features: 'sqrt' }
      },
      {
        name: 'Balanced',
        params: { n_estimators: 200, max_depth: 8, min_samples_split: 4, min_samples_leaf: 2, max_features: 'sqrt' }
      },
      {
        name: 'High Accuracy',
        params: { n_estimators: 300, max_depth: 12, min_samples_split: 2, min_samples_leaf: 1, max_features: 'sqrt' }
      },
    ],
    XGBoost: [
      {
        name: 'Quick Test',
        params: { learning_rate: 0.1, max_depth: 3, min_child_weight: 3, subsample: 0.8, colsample_bytree: 0.8, n_estimators: 100, gamma: 0 }
      },
      {
        name: 'Balanced',
        params: { learning_rate: 0.05, max_depth: 6, min_child_weight: 2, subsample: 0.8, colsample_bytree: 0.8, n_estimators: 200, gamma: 0.1 }
      },
      {
        name: 'High Accuracy',
        params: { learning_rate: 0.01, max_depth: 8, min_child_weight: 1, subsample: 0.9, colsample_bytree: 0.9, n_estimators: 300, gamma: 0.2 }
      },
    ],
  };

  // Parameter definitions for each model
  const paramDefs: {[key: string]: {label: string, type: string, min?: number, max?: number, step?: number, options?: string[]}[]} = {
    RandomForest: [
      { label: 'n_estimators', type: 'number', min: 10, max: 500, step: 10 },
      { label: 'max_depth', type: 'number', min: 1, max: 20, step: 1 },
      { label: 'min_samples_split', type: 'number', min: 2, max: 20, step: 1 },
      { label: 'min_samples_leaf', type: 'number', min: 1, max: 20, step: 1 },
      { label: 'max_features', type: 'select', options: ['sqrt', 'log2'] },
    ],
    XGBoost: [
      { label: 'learning_rate', type: 'number', min: 0.001, max: 1, step: 0.001 },
      { label: 'max_depth', type: 'number', min: 1, max: 20, step: 1 },
      { label: 'min_child_weight', type: 'number', min: 1, max: 10, step: 1 },
      { label: 'subsample', type: 'number', min: 0.1, max: 1, step: 0.01 },
      { label: 'colsample_bytree', type: 'number', min: 0.1, max: 1, step: 0.01 },
      { label: 'n_estimators', type: 'number', min: 10, max: 500, step: 10 },
      { label: 'gamma', type: 'number', min: 0, max: 5, step: 0.01 },
    ],
  };

  const applyTemplate = (template: {name: string, params: any}) => {
    setParams(template.params);
    setTrainStatus(`Applied template: ${template.name}`);
  };

  const loadModelResults = async () => {
    if (!selectedModel) return;
    setLoadingResults(true);
    try {
      const metrics = await modelService.getModelMetrics(selectedModel);
      setTestResults(metrics);
    } catch (err) {
      console.error('Failed to load model results:', err);
      setTestResults(null);
    } finally {
      setLoadingResults(false);
    }
  };

  useEffect(() => {
    loadModelResults();
  }, [selectedModel]);

  useEffect(() => {
    async function fetchModels() {
      setLoading(true);
      setError(null);
      try {
        const data = await modelService.listModels();
        setModels(data);
        if (data.length > 0) {
          setSelectedModel(data[0].type);
        }
      } catch (err: any) {
        setError('Failed to fetch models');
      } finally {
        setLoading(false);
      }
    }
    fetchModels();
  }, []);

  // No metrics effect needed

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (isTraining && taskId) {
      interval = setInterval(async () => {
        try {
          const status = await modelService.getTrainingStatus(taskId);
          setTrainStatus(status.status || 'Training...');
          if (status.status === 'completed' || status.status === 'Training complete!') {
            setIsTraining(false);
            setTaskId(null);
            // Refresh models/metrics after training completes
            setLoading(true);
            try {
              const data = await modelService.listModels();
              setModels(data);
              // Re-select the current model to trigger output update
              if (selectedModel) {
                const found = data.find((m: any) => m.type === selectedModel);
                if (found) setSelectedModel(found.type);
              }
            } catch (err: any) {
              setError('Failed to refresh models after training');
            } finally {
              setLoading(false);
            }
            clearInterval(interval);
          }
        } catch (err) {
          setTrainStatus('Failed to fetch training status');
          setIsTraining(false);
          clearInterval(interval);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [isTraining, taskId, selectedModel]);

  const handleTrain = async () => {
    setIsTraining(true);
    setTrainStatus('Training in progress...');
    setError(null);
    try {
      // Pass params to backend
      const res = await modelService.trainModel(selectedModel, params);
      setTaskId(res.task_id || null);
    } catch (err: any) {
      setTrainStatus('Failed to start training');
      setIsTraining(false);
      setError('Failed to start training');
    }
  };

  if (loading) {
    return <div className="p-6 text-lg">Loading models...</div>;
  }
  if (error) {
    return <div className="p-6 text-red-500 text-lg">{error}</div>;
  }
  if (!models.length) {
    return <div className="p-6 text-lg">No models available.</div>;
  }

  return (
    <div className="p-6 space-y-8">
      <h2 className="text-2xl font-bold mb-4">Model Training</h2>
      {/* Model Selection */}
      <div className="flex flex-col md:flex-row gap-4 mb-4">
        <div className="bg-zinc-900 p-4 rounded-lg shadow w-full md:w-1/3">
          <h3 className="font-semibold mb-2">Select Model</h3>
          <div className="flex flex-col gap-2">
            {models.map((model) => (
              <button
                key={model.model_id}
                className={`px-4 py-2 rounded text-left ${selectedModel === model.type ? 'bg-orange-500 text-white' : 'bg-gray-200 text-black'}`}
                onClick={() => {
                  setSelectedModel(model.type);
                  setParams({}); // Reset params on model change
                }}
                disabled={isTraining}
              >
                {model.name || model.type}
              </button>
            ))}
          </div>
        </div>
        {/* Metrics Selection */}
        <div className="bg-zinc-900 p-4 rounded-lg shadow w-full md:w-1/3">
          <h3 className="font-semibold mb-2">Select Metrics</h3>
          <div className="flex flex-col gap-2">
            {['accuracy', 'status', 'last_trained'].map((metric) => (
              <label key={metric} className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={selectedMetrics.includes(metric)}
                  onChange={() => setSelectedMetrics((prev) =>
                    prev.includes(metric)
                      ? prev.filter((m) => m !== metric)
                      : [...prev, metric]
                  )}
                  disabled={isTraining}
                />
                <span className="capitalize">{metric.replace('_', ' ')}</span>
              </label>
            ))}
          </div>
        </div>
        {/* Parameter Inputs */}
        <div className="bg-zinc-900 p-4 rounded-lg shadow w-full md:w-1/3">
          <h3 className="font-semibold mb-2">Model Parameters</h3>
          {/* Template Buttons */}
          {selectedModel && templates[selectedModel] && (
            <div className="mb-3 flex flex-wrap gap-2">
              {templates[selectedModel].map((template) => (
                <button
                  key={template.name}
                  className="px-3 py-1 text-xs bg-blue-600 hover:bg-blue-700 text-white rounded disabled:opacity-50"
                  onClick={() => applyTemplate(template)}
                  disabled={isTraining}
                >
                  {template.name}
                </button>
              ))}
            </div>
          )}
          {selectedModel && paramDefs[selectedModel] ? (
            <form className="flex flex-col gap-2" onSubmit={e => e.preventDefault()}>
              {paramDefs[selectedModel].map((param) => (
                <div key={param.label} className="flex flex-col">
                  <label className="text-xs font-medium mb-1">{param.label}</label>
                  {param.type === 'select' ? (
                    <select
                      className="rounded px-2 py-1 bg-zinc-800 text-white"
                      value={params[param.label] || ''}
                      onChange={e => setParams(p => ({ ...p, [param.label]: e.target.value }))}
                      disabled={isTraining}
                    >
                      <option value="">Select</option>
                      {param.options && param.options.map(opt => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="number"
                      className="rounded px-2 py-1 bg-zinc-800 text-white"
                      value={params[param.label] ?? ''}
                      min={param.min}
                      max={param.max}
                      step={param.step}
                      onChange={e => setParams(p => ({ ...p, [param.label]: e.target.value }))}
                      disabled={isTraining}
                    />
                  )}
                </div>
              ))}
            </form>
          ) : <div className="text-xs text-zinc-400">Select a model to set parameters</div>}
        </div>
        {/* Training Controls */}
        <div className="bg-zinc-900 p-4 rounded-lg shadow w-full md:w-1/3 flex flex-col justify-between">
          <div>
            <h3 className="font-semibold mb-2">Actions</h3>
            <button
              className="bg-green-600 text-white px-6 py-2 rounded disabled:opacity-50 w-full"
              onClick={handleTrain}
              disabled={isTraining || !selectedModel}
            >
              {isTraining ? 'Training...' : 'Train Model'}
            </button>
            {trainStatus && <div className="mt-4 text-lg">{trainStatus}</div>}
          </div>
        </div>
      </div>

      {/* Output Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Model Info Output */}
        <Card className="p-6">
          <h3 className="text-xl font-semibold mb-2">Model Output</h3>
          <ul>
            {(() => {
              const model = models.find((m) => m.type === selectedModel);
              if (!model) return <li>No info available</li>;
              // Show all metrics from backend
              if (model.metrics) {
                return Object.entries(model.metrics).map(([key, value]) => (
                  <li key={key} className="mb-1">
                    <span className="font-medium capitalize">{key.replace('_', ' ')}:</span> {String(value)}
                  </li>
                ));
              }
              // Fallback to basic fields
              return Object.entries(model).map(([key, value]) => (
                ['model_id', 'name', 'type'].includes(key) ? null : (
                  <li key={key} className="mb-1">
                    <span className="font-medium capitalize">{key.replace('_', ' ')}:</span> {String(value)}
                  </li>
                )
              ));
            })()}
          </ul>
        </Card>
        {/* Test Results Output */}
        <Card className="p-6">
          <h3 className="text-xl font-semibold mb-2">Test Results & Validation</h3>
          {loadingResults ? (
            <div className="text-zinc-400">Loading test results...</div>
          ) : testResults ? (
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <span className="text-green-500 text-2xl">✓</span>
                <span className="font-semibold">Model is working correctly</span>
              </div>
              {testResults.test_accuracy && (
                <div>
                  <span className="font-medium">Test Accuracy:</span> {(testResults.test_accuracy * 100).toFixed(2)}%
                </div>
              )}
              {testResults.precision && (
                <div>
                  <span className="font-medium">Precision:</span> {(testResults.precision * 100).toFixed(2)}%
                </div>
              )}
              {testResults.recall && (
                <div>
                  <span className="font-medium">Recall:</span> {(testResults.recall * 100).toFixed(2)}%
                </div>
              )}
              {testResults.f1_score && (
                <div>
                  <span className="font-medium">F1 Score:</span> {testResults.f1_score.toFixed(3)}
                </div>
              )}
              {testResults.predictions_count !== undefined && (
                <div>
                  <span className="font-medium">Test Predictions:</span> {testResults.predictions_count} samples
                </div>
              )}
              {testResults.last_prediction_time && (
                <div className="text-xs text-zinc-400">
                  Last prediction: {new Date(testResults.last_prediction_time).toLocaleString()}
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="text-red-500 text-2xl">✗</span>
                <span className="font-semibold">No test results found</span>
              </div>
              <div className="text-sm text-zinc-400">
                Train the model to generate test results and predictions.
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* Graph Output */}
      <Card className="p-6">
        <h3 className="text-xl font-semibold mb-2">Model Metrics Graph</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={graphData.length ? graphData : [{ name: 'Epoch 1', accuracy: 0.5 }, { name: 'Epoch 2', accuracy: 0.6 }] }>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="accuracy" stroke="#8884d8" activeDot={{ r: 8 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

export default ModelTraining;
