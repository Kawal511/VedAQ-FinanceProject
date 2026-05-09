
import { SMA as TISMA, EMA as TIEMA, RSI as TIRSI, MACD as TIMACD, ATR as TIATR } from 'technicalindicators';

export interface OHLCV {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number;
}

export type IndicatorType = 'SMA' | 'EMA' | 'RSI' | 'MACD' | 'ATR';

export interface IndicatorConfig {
  id: string;
  type: IndicatorType;
  params: any;
  color: string;
}

// Standalone functions for Formula Engine
export const SMA = (values: number[], period: number) => TISMA.calculate({ period, values });
export const EMA = (values: number[], period: number) => TIEMA.calculate({ period, values });
export const RSI = (values: number[], period: number) => TIRSI.calculate({ period, values });
export const ATR = (ohlcv: OHLCV[], period: number) => {
  const high = ohlcv.map(x => x.high);
  const low = ohlcv.map(x => x.low);
  const close = ohlcv.map(x => x.close);
  return TIATR.calculate({ high, low, close, period });
};

export const isOverlayIndicator = (type: IndicatorType): boolean => {
  return ['SMA', 'EMA'].includes(type);
};

export const calculateIndicatorData = (type: IndicatorType, prices: number[], timestamps: number[], params: any, ohlcv?: OHLCV[]) => {
  switch (type) {
    case 'SMA': {
      const period = params.period || 20;
      const values = TISMA.calculate({ period, values: prices });
      return values.map((val, i) => ({
        time: (timestamps[i + period - 1] / 1000) as any,
        value: val
      }));
    }
    case 'EMA': {
      const period = params.period || 20;
      const values = TIEMA.calculate({ period, values: prices });
      return values.map((val, i) => ({
        time: (timestamps[i + period - 1] / 1000) as any,
        value: val
      }));
    }
    case 'RSI': {
      const period = params.period || 14;
      const values = TIRSI.calculate({ period, values: prices });
      return values.map((val, i) => ({
        time: (timestamps[i + period] / 1000) as any,
        value: val
      }));
    }
    case 'ATR': {
      if (!ohlcv) return [];
      const period = params.period || 14;
      const values = ATR(ohlcv, period);
      return values.map((val, i) => ({
        time: (timestamps[i + period] / 1000) as any,
        value: val
      }));
    }
    case 'MACD': {
      const values = TIMACD.calculate({
        fastPeriod: params.fastPeriod || 12,
        slowPeriod: params.slowPeriod || 26,
        signalPeriod: params.signalPeriod || 9,
        SimpleMAOscillator: false,
        SimpleMASignal: false,
        values: prices
      });

      const startIdx = timestamps.length - values.length;
      return {
        macd: values.map((v: any, i) => ({ time: (timestamps[startIdx + i] / 1000) as any, value: v.MACD || 0 })),
        signal: values.map((v: any, i) => ({ time: (timestamps[startIdx + i] / 1000) as any, value: v.signal || 0 })),
        histogram: values.map((v: any, i) => ({
          time: (timestamps[startIdx + i] / 1000) as any,
          value: v.histogram || 0,
          color: (v.histogram || 0) >= 0 ? 'rgba(16, 185, 129, 0.5)' : 'rgba(239, 68, 68, 0.5)'
        }))
      };
    }
    default:
      return [];
  }
};
