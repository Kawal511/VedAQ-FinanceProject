"""
Custom Exceptions Module
========================
Standardized exception classes for the trading system.
"""


class TradingSystemError(Exception):
    """Base exception for all trading system errors."""
    pass


# ============================================================================
# Database Exceptions
# ============================================================================

class DatabaseError(TradingSystemError):
    """Base exception for database-related errors."""
    pass


class DatabaseConnectionError(DatabaseError):
    """Failed to connect to the database."""
    pass


# Alias for backwards compatibility
ConnectionError = DatabaseConnectionError


class QueryError(DatabaseError):
    """Error executing a database query."""
    pass


class TableNotFoundError(DatabaseError):
    """Required table does not exist."""
    
    def __init__(self, table_name: str):
        self.table_name = table_name
        super().__init__(f"Table '{table_name}' not found in database")


class InsufficientDataError(DatabaseError):
    """Not enough data available for the requested operation."""
    
    def __init__(self, required: int, available: int, context: str = ""):
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient data: required {required}, available {available}"
            + (f" ({context})" if context else "")
        )


# ============================================================================
# Data Ingestion Exceptions
# ============================================================================

class DataIngestionError(TradingSystemError):
    """Base exception for data ingestion errors."""
    pass


class SymbolNotFoundError(DataIngestionError):
    """Symbol/ticker not found in data source."""
    
    def __init__(self, symbol: str, source: str = "yfinance"):
        self.symbol = symbol
        self.source = source
        super().__init__(f"Symbol '{symbol}' not found in {source}")


class DataFetchError(DataIngestionError):
    """Failed to fetch data from external source."""
    
    def __init__(self, source: str, reason: str = ""):
        self.source = source
        super().__init__(f"Failed to fetch from {source}" + (f": {reason}" if reason else ""))


# ============================================================================
# Feature Engineering Exceptions
# ============================================================================

class FeatureError(TradingSystemError):
    """Base exception for feature engineering errors."""
    pass


class FeatureCalculationError(FeatureError):
    """Failed to calculate a feature."""
    
    def __init__(self, feature_name: str, reason: str = ""):
        self.feature_name = feature_name
        super().__init__(f"Failed to calculate feature '{feature_name}'" + (f": {reason}" if reason else ""))


class InvalidFeatureError(FeatureError):
    """Feature contains invalid values (NaN, Inf, etc.)."""
    
    def __init__(self, feature_name: str, issue: str):
        self.feature_name = feature_name
        self.issue = issue
        super().__init__(f"Invalid feature '{feature_name}': {issue}")


# ============================================================================
# Model Training Exceptions
# ============================================================================

class ModelError(TradingSystemError):
    """Base exception for model-related errors."""
    pass


class TrainingError(ModelError):
    """Error during model training."""
    pass


class ModelNotFoundError(ModelError):
    """Trained model file not found."""
    
    def __init__(self, model_path: str):
        self.model_path = model_path
        super().__init__(f"Model not found: {model_path}")


class PredictionError(ModelError):
    """Error during model prediction."""
    pass


# ============================================================================
# Validation Exceptions
# ============================================================================

class ValidationError(TradingSystemError):
    """Base exception for validation errors."""
    pass


class DataValidationError(ValidationError):
    """Data failed validation checks."""
    
    def __init__(self, issues: list):
        self.issues = issues
        super().__init__(f"Data validation failed: {', '.join(issues)}")


class ConfigValidationError(ValidationError):
    """Configuration validation failed."""
    pass


# ============================================================================
# Configuration Exceptions
# ============================================================================

class ConfigError(TradingSystemError):
    """Base exception for configuration errors."""
    pass


class MissingConfigError(ConfigError):
    """Required configuration is missing."""
    
    def __init__(self, config_key: str):
        self.config_key = config_key
        super().__init__(f"Missing required configuration: {config_key}")


class InvalidConfigError(ConfigError):
    """Configuration value is invalid."""
    
    def __init__(self, config_key: str, value, reason: str = ""):
        self.config_key = config_key
        self.value = value
        super().__init__(
            f"Invalid configuration '{config_key}' = {value}" 
            + (f": {reason}" if reason else "")
        )
