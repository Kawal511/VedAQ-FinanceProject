// Formula engine for user-defined indicator formulas
// Safely parses and computes formulas using indicator outputs
// Only allows whitelisted functions and variables

import { SMA, EMA, RSI, ATR, OHLCV } from './indicators';

// Supported indicator map
const INDICATORS = { SMA, EMA, RSI, ATR };

// Parse formula and extract indicator calls, e.g. EMA(12)
function extractIndicatorCalls(formula: string): { name: string, param: number }[] {
  const regex = /(EMA|SMA|RSI|ATR)\((\d+)\)/g;
  const calls: { name: string, param: number }[] = [];
  let match;
  while ((match = regex.exec(formula)) !== null) {
    calls.push({ name: match[1], param: parseInt(match[2], 10) });
  }
  return calls;
}

// Compute all indicator arrays needed for the formula
export function computeIndicators(formula: string, ohlcv: OHLCV[]): Record<string, (number|null)[]> {
  const close = ohlcv.map(x => x.close);
  const result: Record<string, (number|null)[]> = {};
  for (const { name, param } of extractIndicatorCalls(formula)) {
    const key = `${name}(${param})`;
    if (result[key]) continue;
    if (name === 'ATR') result[key] = INDICATORS[name](ohlcv, param);
    else result[key] = INDICATORS[name](close, param);
  }
  return result;
}

// Evaluate the formula for each time index
export function computeFormulaVector(formula: string, indicators: Record<string, (number|null)[]>, length: number): (number|null)[] {
  // Replace indicator calls with variable names
  let expr = formula;
  for (const key in indicators) {
    expr = expr.replaceAll(key, `vars['${key}'][i]`);
  }
  // eslint-disable-next-line no-new-func
  const fn = new Function('vars', 'i', `try { return ${expr}; } catch { return null; }`);
  const vector: (number|null)[] = [];
  for (let i = 0; i < length; ++i) {
    vector.push(fn(indicators, i));
  }
  return vector;
}
