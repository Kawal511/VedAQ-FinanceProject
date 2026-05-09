"""
Core Module - Shared Components for Quantitative Trading System
================================================================

This module provides the foundational classes and utilities used across
all scripts in the trading system.

Components:
- DatabaseManager: Connection pooling and query execution
- Config: Centralized configuration management
- Logger: Standardized logging setup
- Validators: Data validation utilities
- Exceptions: Custom exception hierarchy
- BaseModelTrainer: Abstract base for ML training

Author: Lead Software Architect
Date: January 2026
"""

from .config import (
    Config, 
    DatabaseConfig, 
    TradingConfig, 
    DataIngestionConfig,
    FeatureConfig, 
    ModelConfig
)
from .database import DatabaseManager
from .logger import setup_logger, get_run_logger, LoggerMixin
from .validators import (
    DataValidator,
    TimeSeriesValidator,
    FeatureValidator,
    OHLCVValidator
)
from .exceptions import (
    TradingSystemError,
    DatabaseError,
    ConnectionError,
    QueryError,
    TableNotFoundError,
    InsufficientDataError,
    DataIngestionError,
    SymbolNotFoundError,
    DataFetchError,
    FeatureError,
    FeatureCalculationError,
    InvalidFeatureError,
    ModelError,
    TrainingError,
    ModelNotFoundError,
    PredictionError,
    ValidationError,
    DataValidationError,
    ConfigValidationError,
    ConfigError,
    MissingConfigError,
    InvalidConfigError
)
from .base_trainer import (
    BaseModelTrainer,
    WalkForwardValidator,
    WalkForwardConfig,
    TripleBarrierConfig,
    TrainingMetrics,
    ModelRegistry,
    get_standard_feature_columns
)

__all__ = [
    # Config
    'Config',
    'DatabaseConfig', 
    'TradingConfig',
    'DataIngestionConfig',
    'FeatureConfig',
    'ModelConfig',
    # Database
    'DatabaseManager',
    # Logging
    'setup_logger',
    'get_run_logger',
    'LoggerMixin',
    # Validators
    'DataValidator',
    'TimeSeriesValidator',
    'FeatureValidator',
    'OHLCVValidator',
    # Exceptions
    'TradingSystemError',
    'DatabaseError',
    'ConnectionError',
    'QueryError',
    'TableNotFoundError',
    'InsufficientDataError',
    'DataIngestionError',
    'SymbolNotFoundError',
    'DataFetchError',
    'FeatureError',
    'FeatureCalculationError',
    'InvalidFeatureError',
    'ModelError',
    'TrainingError',
    'ModelNotFoundError',
    'PredictionError',
    'ValidationError',
    'DataValidationError',
    'ConfigValidationError',
    'ConfigError',
    'MissingConfigError',
    'InvalidConfigError',
    # Training
    'BaseModelTrainer',
    'WalkForwardValidator',
    'WalkForwardConfig',
    'TripleBarrierConfig',
    'TrainingMetrics',
    'ModelRegistry',
    'get_standard_feature_columns',
]

__version__ = '2.0.0'
