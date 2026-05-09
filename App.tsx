
import React, { useState } from 'react';
import Layout from './components/Layout';
import LandingPage from './pages/LandingPage';
import MarketData from './pages/MarketData';
import ModelTraining from './pages/ModelTraining';
import TradingMentor from './pages/TradingMentor';
import LiveMonitoring from './pages/LiveMonitoring';
import FeatureEngineering from './pages/FeatureEngineering';
import StrategyLab from './pages/StrategyLab';
import Backtesting from './pages/Backtesting';
import RiskManagement from './pages/RiskManagement';
import DeepDiveAnalysis from './pages/DeepDiveAnalysis';
import { PageType } from './types';

const App: React.FC = () => {
  const [showDashboard, setShowDashboard] = useState(false);
  const [currentPage, setCurrentPage] = useState<PageType>(PageType.MARKET_DATA);

  const renderPage = () => {
    switch (currentPage) {
      case PageType.MARKET_DATA:
        return <MarketData />;
      case PageType.MODEL_TRAINING:
        return <ModelTraining />;
      case PageType.TRADING_MENTOR:
        return <TradingMentor />;
      case PageType.LIVE_MONITORING:
        return <LiveMonitoring />;
      case PageType.FEATURE_ENGINEERING:
        return <FeatureEngineering />;
      case PageType.STRATEGY_LAB:
        return <StrategyLab />;
      case PageType.BACKTESTING:
        return <Backtesting />;
      case PageType.RISK_MANAGEMENT:
        return <RiskManagement />;
      case PageType.ANALYTICS:
        return <DeepDiveAnalysis />;
      default:
        return <MarketData />;
    }
  };

  if (!showDashboard) {
    return <LandingPage onStart={() => setShowDashboard(true)} />;
  }

  return (
    <Layout 
      currentPage={currentPage} 
      onPageChange={setCurrentPage}
      onLogoClick={() => setShowDashboard(false)}
    >
      {renderPage()}
    </Layout>
  );
};

export default App;
