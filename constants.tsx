
import React from 'react';
import { 
  BarChart3, 
  Beaker, 
  Cpu, 
  FlaskConical, 
  History, 
  Activity, 
  ShieldAlert, 
  BrainCircuit, 
  PieChart
} from 'lucide-react';
import { PageType, Stock } from './types';

export const NAVIGATION_ITEMS = [
  { id: PageType.MARKET_DATA, label: 'Data Explorer', icon: <BarChart3 className="w-5 h-5" /> },
  { id: PageType.FEATURE_ENGINEERING, label: 'Indicator Lab', icon: <Beaker className="w-5 h-5" /> },
  { id: PageType.MODEL_TRAINING, label: 'ML Dashboard', icon: <Cpu className="w-5 h-5" /> },
  { id: PageType.STRATEGY_LAB, label: 'Strategy Builder', icon: <FlaskConical className="w-5 h-5" /> },
  { id: PageType.BACKTESTING, label: 'Simulation Center', icon: <History className="w-5 h-5" /> },
  { id: PageType.LIVE_MONITORING, label: 'Real-time Portfolio', icon: <Activity className="w-5 h-5" /> },
  { id: PageType.RISK_MANAGEMENT, label: 'Risk Control Center', icon: <ShieldAlert className="w-5 h-5" /> },
  { id: PageType.TRADING_MENTOR, label: 'AI Trading Mentor', icon: <BrainCircuit className="w-5 h-5" /> },
  { id: PageType.ANALYTICS, label: 'Deep Dive Analysis', icon: <PieChart className="w-5 h-5" /> },
];

export const STOCKS: Stock[] = [
  { name: "Reliance", tv: "NSE:RELIANCE", yahoo: "RELIANCE.NS" },
  { name: "TCS", tv: "NSE:TCS", yahoo: "TCS.NS" },
  { name: "HDFC Bank", tv: "NSE:HDFCBANK", yahoo: "HDFCBANK.NS" },
  { name: "Infosys", tv: "NSE:INFY", yahoo: "INFY.NS" },
];

export const SYMBOLS = STOCKS.map(s => s.name);
