import React, { useState } from 'react';
import { OHLCV } from '../lib/indicators';
import { computeIndicators, computeFormulaVector } from '../lib/formulaEngine';

interface FeatureChartProps {
  ohlcv: OHLCV[];
  formula: string;
}

export const FeatureChart: React.FC<FeatureChartProps> = ({ ohlcv, formula }) => {
  // Compute indicators and feature vector
  const indicators = computeIndicators(formula, ohlcv);
  const vector = computeFormulaVector(formula, indicators, ohlcv.length);

  // Simple line chart (replace with your chart lib if needed)
  return (
    <div style={{ width: '100%', height: 240, background: '#18181b', borderRadius: 12, padding: 16 }}>
      <svg width="100%" height="200" viewBox={`0 0 ${ohlcv.length} 200`} style={{ display: 'block' }}>
        {vector.map((v, i, arr) => {
          if (i === 0 || v == null || arr[i - 1] == null) return null;
          // Scale Y to fit chart
          const min = Math.min(...arr.filter(x => x != null) as number[]);
          const max = Math.max(...arr.filter(x => x != null) as number[]);
          const y1 = 200 - ((arr[i - 1]! - min) / (max - min + 1e-9)) * 200;
          const y2 = 200 - ((v - min) / (max - min + 1e-9)) * 200;
          return <line key={i} x1={i - 1} y1={y1} x2={i} y2={y2} stroke="#f59e42" strokeWidth={1.5} />;
        })}
      </svg>
      <div style={{ color: '#f59e42', fontSize: 12, marginTop: 8 }}>
        Formula: <span style={{ fontFamily: 'monospace' }}>{formula}</span>
      </div>
    </div>
  );
};
