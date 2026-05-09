"""
Configuration Module
====================
Centralized configuration management for the trading system.
"""

import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum


class Environment(Enum):
    """Deployment environment types."""
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


@dataclass
class DatabaseConfig:
    """Database connection configuration."""
    host: str = "localhost"
    port: int = 5432
    database: str = "quant_db"
    user: str = "postgres"
    password: str = "postgres"
    pool_size: int = 5
    max_overflow: int = 10
    pool_timeout: int = 30
    pool_recycle: int = 1800
    
    @property
    def url(self) -> str:
        """Generate SQLAlchemy connection URL."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class TradingConfig:
    """Trading strategy configuration."""
    # Triple Barrier Parameters
    take_profit_pct: float = 2.0
    stop_loss_pct: float = 1.0
    time_horizon_days: int = 5
    
    # Position Sizing
    position_size_usd: float = 7500.0
    max_portfolio_heat: float = 0.20  # 20% max exposure
    
    # Model Confidence
    min_confidence: float = 0.60
    
    # Walk-Forward Validation
    train_window_days: int = 252  # 1 year
    test_window_days: int = 63    # 3 months
    
    # Index Blacklist (non-tradeable)
    index_blacklist: List[str] = field(default_factory=lambda: [
        '^VIX', '^INDIAVIX', '^NSEI', '^NSEBANK', '^GSPC'
    ])


@dataclass
class DataIngestionConfig:
    """Data ingestion configuration."""
    period_years: int = 5
    years_lookback: int = 5  # Alias for period_years
    interval: str = "1d"
    timeframe_label: str = "1D"
    batch_size: int = 1000
    retry_attempts: int = 3
    retry_delay_seconds: int = 5


@dataclass
class FeatureConfig:
    """Feature engineering configuration."""
    warmup_period: int = 200  # Rows to drop for indicator initialization
    
    # Feature column groups
    trend_indicators: List[str] = field(default_factory=lambda: [
        'sma_10', 'sma_20', 'sma_50', 'sma_200',
        'ema_9', 'ema_12', 'ema_21', 'ema_26', 'ema_50',
        'adx_14', 'plus_di_14', 'minus_di_14',
        'aroon_up', 'aroon_down', 'aroon_osc',
        'psar', 'dema_30', 'tema_30', 'wma_30'
    ])
    
    momentum_indicators: List[str] = field(default_factory=lambda: [
        'rsi_7', 'rsi_14', 'rsi_21',
        'macd', 'macd_signal', 'macd_hist',
        'stoch_k', 'stoch_d', 'stochf_k', 'stochf_d',
        'roc_10', 'roc_20', 'cci_20', 'willr_14', 'uo', 'mfi_14'
    ])
    
    volatility_indicators: List[str] = field(default_factory=lambda: [
        'atr_14', 'atr_20', 'natr_14', 'trange',
        'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_percent'
    ])
    
    volume_indicators: List[str] = field(default_factory=lambda: [
        'obv', 'ad', 'adosc'
    ])
    
    pattern_indicators: List[str] = field(default_factory=lambda: [
        'cdl_doji', 'cdl_hammer', 'cdl_engulfing', 
        'cdl_morning_star', 'cdl_evening_star'
    ])
    
    custom_indicators: List[str] = field(default_factory=lambda: [
        'log_return', 'price_change_pct', 'hl_range', 'co_range',
        'volume_roc', 'momentum_5', 'momentum_10'
    ])
    
    @property
    def all_features(self) -> List[str]:
        """Get all feature column names."""
        return (
            self.trend_indicators +
            self.momentum_indicators +
            self.volatility_indicators +
            self.volume_indicators +
            self.pattern_indicators +
            self.custom_indicators
        )


@dataclass
class ModelConfig:
    """Machine learning model configuration."""
    # XGBoost V8 Parameters
    xgb_max_depth: int = 6
    xgb_n_estimators: int = 200
    xgb_learning_rate: float = 0.05
    xgb_gamma: float = 1.0
    xgb_min_child_weight: int = 5
    xgb_subsample: float = 0.8
    xgb_colsample_bytree: float = 0.8
    
    # Random Forest Parameters
    rf_n_estimators: int = 100
    rf_max_depth: int = 8
    rf_min_samples_leaf: int = 20
    
    # Neural Network Parameters
    nn_hidden_layers: tuple = (128, 64, 32)
    nn_max_iter: int = 500
    
    random_state: int = 42


class Config:
    """
    Master configuration class that aggregates all config components.
    Supports environment-based configuration.
    """
    
    def __init__(self, environment: Environment = Environment.DEVELOPMENT):
        self.environment = environment
        self.database = DatabaseConfig()
        self.trading = TradingConfig()
        self.ingestion = DataIngestionConfig()
        self.features = FeatureConfig()
        self.model = ModelConfig()
        
        # Override from environment variables if present
        self._load_env_overrides()
    
    def _load_env_overrides(self):
        """Load configuration overrides from environment variables."""
        # Database overrides
        if os.environ.get('DB_HOST'):
            self.database.host = os.environ['DB_HOST']
        if os.environ.get('DB_PORT'):
            self.database.port = int(os.environ['DB_PORT'])
        if os.environ.get('DB_NAME'):
            self.database.database = os.environ['DB_NAME']
        if os.environ.get('DB_USER'):
            self.database.user = os.environ['DB_USER']
        if os.environ.get('DB_PASSWORD'):
            self.database.password = os.environ['DB_PASSWORD']
    
    @classmethod
    def from_environment(cls) -> 'Config':
        """Create config based on ENVIRONMENT variable."""
        env_str = os.environ.get('ENVIRONMENT', 'development').lower()
        try:
            env = Environment(env_str)
        except ValueError:
            env = Environment.DEVELOPMENT
        return cls(environment=env)


# Global default configuration instance
DEFAULT_CONFIG = Config()
