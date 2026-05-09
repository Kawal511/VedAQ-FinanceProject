"""
Validators Module
=================
Data validation utilities for the trading system.
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Tuple, Set
from datetime import datetime

from .logger import LoggerMixin
from .exceptions import DataValidationError, InsufficientDataError


class DataValidator(LoggerMixin):
    """
    Validates DataFrames for common data quality issues.
    """
    
    def __init__(self, raise_on_error: bool = True):
        """
        Initialize validator.
        
        Args:
            raise_on_error: If True, raise exceptions on validation failure.
                           If False, log warnings and return validation results.
        """
        self.raise_on_error = raise_on_error
        self.issues: List[str] = []
    
    def validate(self, df: pd.DataFrame, context: str = "data") -> bool:
        """
        Run all validation checks on a DataFrame.
        
        Args:
            df: DataFrame to validate.
            context: Description of the data being validated.
            
        Returns:
            True if all validations pass.
            
        Raises:
            DataValidationError: If validation fails and raise_on_error is True.
        """
        self.issues = []
        
        self._check_empty(df, context)
        self._check_duplicates(df, context)
        self._check_null_values(df, context)
        self._check_infinite_values(df, context)
        
        if self.issues:
            if self.raise_on_error:
                raise DataValidationError(self.issues)
            else:
                for issue in self.issues:
                    self.logger.warning(issue)
                return False
        
        self.logger.info(f"Validation passed for {context}: {len(df)} rows")
        return True
    
    def _check_empty(self, df: pd.DataFrame, context: str) -> None:
        """Check if DataFrame is empty."""
        if df.empty:
            self.issues.append(f"{context} is empty")
    
    def _check_duplicates(self, df: pd.DataFrame, context: str) -> None:
        """Check for duplicate rows."""
        dup_count = df.duplicated().sum()
        if dup_count > 0:
            self.issues.append(f"{context} has {dup_count} duplicate rows")
    
    def _check_null_values(self, df: pd.DataFrame, context: str) -> None:
        """Check for null values in all columns."""
        null_cols = df.columns[df.isnull().any()].tolist()
        if null_cols:
            null_counts = df[null_cols].isnull().sum()
            details = ", ".join([f"{col}:{count}" for col, count in null_counts.items()])
            self.issues.append(f"{context} has null values: {details}")
    
    def _check_infinite_values(self, df: pd.DataFrame, context: str) -> None:
        """Check for infinite values in numeric columns."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            inf_count = np.isinf(df[col]).sum()
            if inf_count > 0:
                self.issues.append(f"{context} column '{col}' has {inf_count} infinite values")


class TimeSeriesValidator(DataValidator):
    """
    Specialized validator for time series data.
    """
    
    def __init__(
        self,
        time_column: str = 'time',
        min_rows: int = 100,
        raise_on_error: bool = True
    ):
        """
        Initialize time series validator.
        
        Args:
            time_column: Name of the timestamp column.
            min_rows: Minimum required rows.
            raise_on_error: If True, raise exceptions on validation failure.
        """
        super().__init__(raise_on_error)
        self.time_column = time_column
        self.min_rows = min_rows
    
    def validate(self, df: pd.DataFrame, context: str = "time series") -> bool:
        """
        Run all time series validations.
        
        Args:
            df: DataFrame to validate.
            context: Description of the data being validated.
            
        Returns:
            True if all validations pass.
        """
        self.issues = []
        
        # Run parent validations
        self._check_empty(df, context)
        
        if not df.empty:
            self._check_minimum_rows(df, context)
            self._check_time_column(df, context)
            self._check_time_order(df, context)
            self._check_time_gaps(df, context)
            self._check_duplicates(df, context)
            self._check_null_values(df, context)
            self._check_infinite_values(df, context)
        
        if self.issues:
            if self.raise_on_error:
                raise DataValidationError(self.issues)
            else:
                for issue in self.issues:
                    self.logger.warning(issue)
                return False
        
        self.logger.info(f"Time series validation passed for {context}: {len(df)} rows")
        return True
    
    def _check_minimum_rows(self, df: pd.DataFrame, context: str) -> None:
        """Check minimum row count."""
        if len(df) < self.min_rows:
            self.issues.append(
                f"{context} has only {len(df)} rows, minimum required: {self.min_rows}"
            )
    
    def _check_time_column(self, df: pd.DataFrame, context: str) -> None:
        """Check that time column exists and is datetime type."""
        if self.time_column not in df.columns:
            self.issues.append(f"{context} missing time column '{self.time_column}'")
            return
        
        if not pd.api.types.is_datetime64_any_dtype(df[self.time_column]):
            self.issues.append(
                f"{context} time column '{self.time_column}' is not datetime type"
            )
    
    def _check_time_order(self, df: pd.DataFrame, context: str) -> None:
        """Check that data is sorted by time."""
        if self.time_column not in df.columns:
            return
        
        if not df[self.time_column].is_monotonic_increasing:
            self.issues.append(f"{context} is not sorted by {self.time_column}")
    
    def _check_time_gaps(self, df: pd.DataFrame, context: str, max_gap_days: int = 5) -> None:
        """Check for unusual gaps in time series."""
        if self.time_column not in df.columns or len(df) < 2:
            return
        
        time_diff = df[self.time_column].diff().dropna()
        max_gap = time_diff.max()
        
        if pd.Timedelta(days=max_gap_days) < max_gap:
            self.issues.append(
                f"{context} has time gap of {max_gap} (max allowed: {max_gap_days} days)"
            )


class FeatureValidator(DataValidator):
    """
    Validates feature DataFrames for ML training.
    """
    
    REQUIRED_COLUMNS = ['time', 'symbol']
    
    def __init__(
        self,
        expected_features: Optional[List[str]] = None,
        max_null_pct: float = 0.05,
        raise_on_error: bool = True
    ):
        """
        Initialize feature validator.
        
        Args:
            expected_features: List of expected feature column names.
            max_null_pct: Maximum allowed null percentage per column.
            raise_on_error: If True, raise exceptions on validation failure.
        """
        super().__init__(raise_on_error)
        self.expected_features = expected_features or []
        self.max_null_pct = max_null_pct
    
    def validate(self, df: pd.DataFrame, context: str = "features") -> bool:
        """
        Run all feature validations.
        
        Args:
            df: DataFrame to validate.
            context: Description of the data being validated.
            
        Returns:
            True if all validations pass.
        """
        self.issues = []
        
        self._check_empty(df, context)
        
        if not df.empty:
            self._check_required_columns(df, context)
            self._check_expected_features(df, context)
            self._check_null_percentage(df, context)
            self._check_infinite_values(df, context)
            self._check_feature_variance(df, context)
        
        if self.issues:
            if self.raise_on_error:
                raise DataValidationError(self.issues)
            else:
                for issue in self.issues:
                    self.logger.warning(issue)
                return False
        
        self.logger.info(f"Feature validation passed for {context}: {len(df)} rows")
        return True
    
    def _check_required_columns(self, df: pd.DataFrame, context: str) -> None:
        """Check that required columns exist."""
        missing = set(self.REQUIRED_COLUMNS) - set(df.columns)
        if missing:
            self.issues.append(f"{context} missing required columns: {missing}")
    
    def _check_expected_features(self, df: pd.DataFrame, context: str) -> None:
        """Check that all expected feature columns exist."""
        if not self.expected_features:
            return
        
        missing = set(self.expected_features) - set(df.columns)
        if missing:
            self.issues.append(f"{context} missing expected features: {missing}")
    
    def _check_null_percentage(self, df: pd.DataFrame, context: str) -> None:
        """Check null percentage per column."""
        null_pct = df.isnull().mean()
        high_null = null_pct[null_pct > self.max_null_pct]
        
        if not high_null.empty:
            details = ", ".join([f"{col}:{pct:.1%}" for col, pct in high_null.items()])
            self.issues.append(
                f"{context} columns exceed {self.max_null_pct:.1%} null threshold: {details}"
            )
    
    def _check_feature_variance(self, df: pd.DataFrame, context: str) -> None:
        """Check for zero-variance features."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        # Exclude time and symbol columns
        feature_cols = [c for c in numeric_cols if c not in ['time', 'symbol']]
        
        for col in feature_cols:
            if df[col].var() == 0:
                self.issues.append(f"{context} feature '{col}' has zero variance")


class OHLCVValidator(DataValidator):
    """
    Validates OHLCV (Open, High, Low, Close, Volume) market data.
    """
    
    REQUIRED_COLUMNS = ['open', 'high', 'low', 'close', 'volume']
    
    def validate(self, df: pd.DataFrame, context: str = "OHLCV data") -> bool:
        """
        Run all OHLCV validations.
        
        Args:
            df: DataFrame to validate.
            context: Description of the data being validated.
            
        Returns:
            True if all validations pass.
        """
        self.issues = []
        
        self._check_empty(df, context)
        
        if not df.empty:
            self._check_ohlcv_columns(df, context)
            self._check_ohlcv_relationships(df, context)
            self._check_positive_values(df, context)
            self._check_null_values(df, context)
        
        if self.issues:
            if self.raise_on_error:
                raise DataValidationError(self.issues)
            else:
                for issue in self.issues:
                    self.logger.warning(issue)
                return False
        
        self.logger.info(f"OHLCV validation passed for {context}: {len(df)} rows")
        return True
    
    def _check_ohlcv_columns(self, df: pd.DataFrame, context: str) -> None:
        """Check that OHLCV columns exist."""
        # Check for columns case-insensitively
        df_lower = [c.lower() for c in df.columns]
        missing = [c for c in self.REQUIRED_COLUMNS if c not in df_lower]
        if missing:
            self.issues.append(f"{context} missing OHLCV columns: {missing}")
    
    def _check_ohlcv_relationships(self, df: pd.DataFrame, context: str) -> None:
        """Check that High >= Low and High >= Open/Close, Low <= Open/Close."""
        # Get column names (handle case variations)
        cols = {c.lower(): c for c in df.columns}
        
        if not all(c in cols for c in ['open', 'high', 'low', 'close']):
            return
        
        o, h, l, c = cols['open'], cols['high'], cols['low'], cols['close']
        
        # High should be >= all other prices
        invalid_high = (df[h] < df[o]) | (df[h] < df[l]) | (df[h] < df[c])
        if invalid_high.any():
            self.issues.append(f"{context} has {invalid_high.sum()} rows with invalid High values")
        
        # Low should be <= all other prices
        invalid_low = (df[l] > df[o]) | (df[l] > df[h]) | (df[l] > df[c])
        if invalid_low.any():
            self.issues.append(f"{context} has {invalid_low.sum()} rows with invalid Low values")
    
    def _check_positive_values(self, df: pd.DataFrame, context: str) -> None:
        """Check that OHLCV values are positive."""
        cols = {c.lower(): c for c in df.columns}
        
        for req_col in self.REQUIRED_COLUMNS:
            if req_col in cols:
                col = cols[req_col]
                if (df[col] < 0).any():
                    count = (df[col] < 0).sum()
                    self.issues.append(f"{context} column '{col}' has {count} negative values")
