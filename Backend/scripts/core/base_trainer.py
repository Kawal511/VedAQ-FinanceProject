"""
================================================================================
BASE MODEL TRAINER MODULE
================================================================================
Abstract base classes for ML model training with Walk-Forward Validation.

This module provides:
- BaseModelTrainer: Abstract base for all model trainers
- WalkForwardValidator: Walk-forward cross-validation implementation
- ModelRegistry: Model saving/loading utilities
- Common training utilities (metrics, logging, etc.)

Author: Lead Software Architect
Date: January 2026
================================================================================
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any, Callable
from pathlib import Path
import json

import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import (
    accuracy_score, 
    precision_score, 
    recall_score, 
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report
)
from sqlalchemy import text

# Import from core module
import sys
sys.path.insert(0, str(Path(__file__).parent))
from core import (
    Config,
    DatabaseManager,
    setup_logger,
    LoggerMixin,
    FeatureValidator,
    ModelError,
    TrainingError,
    InsufficientDataError
)


# ============================================================================
# CONFIGURATION DATACLASSES
# ============================================================================

@dataclass
class TrainingMetrics:
    """Container for model training metrics."""
    accuracy: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    f1: float = 0.0
    auc_roc: float = 0.0
    confusion_matrix: Optional[np.ndarray] = None
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary (excluding confusion matrix)."""
        return {
            'accuracy': self.accuracy,
            'precision': self.precision,
            'recall': self.recall,
            'f1': self.f1,
            'auc_roc': self.auc_roc
        }
    
    def __str__(self) -> str:
        return (
            f"Accuracy: {self.accuracy:.4f} | "
            f"Precision: {self.precision:.4f} | "
            f"Recall: {self.recall:.4f} | "
            f"F1: {self.f1:.4f} | "
            f"AUC-ROC: {self.auc_roc:.4f}"
        )


@dataclass
class WalkForwardConfig:
    """Configuration for Walk-Forward Validation."""
    train_days: int = 252       # ~1 year of trading days
    test_days: int = 63         # ~3 months of trading days
    min_train_samples: int = 500
    gap_days: int = 0           # Gap between train and test to prevent leakage


@dataclass
class TripleBarrierConfig:
    """Configuration for Triple Barrier labeling."""
    take_profit_pct: float = 0.02    # +2% for profit
    stop_loss_pct: float = 0.01      # -1% for loss
    max_holding_days: int = 5        # Maximum holding period


# ============================================================================
# WALK-FORWARD VALIDATOR
# ============================================================================

class WalkForwardValidator(LoggerMixin):
    """
    Implements Walk-Forward Validation for time series.
    
    Walk-Forward validation respects temporal ordering:
    - Train on past data
    - Test on future data
    - Roll window forward
    
    This prevents look-ahead bias in backtesting.
    """
    
    def __init__(self, config: Optional[WalkForwardConfig] = None):
        """
        Initialize Walk-Forward Validator.
        
        Args:
            config: Walk-forward configuration
        """
        self.config = config or WalkForwardConfig()
    
    def generate_splits(
        self,
        df: pd.DataFrame,
        date_column: str = 'time'
    ) -> List[Tuple[pd.DataFrame, pd.DataFrame, datetime, datetime]]:
        """
        Generate train/test splits for walk-forward validation.
        
        Args:
            df: Full dataset with date column
            date_column: Name of the date column
            
        Returns:
            List of (train_df, test_df, train_end, test_end) tuples
        """
        if date_column not in df.columns:
            raise ValueError(f"Date column '{date_column}' not found")
        
        # Ensure sorted by date
        df = df.sort_values(date_column).reset_index(drop=True)
        
        # Get unique dates
        dates = df[date_column].unique()
        dates = pd.to_datetime(dates)
        dates = np.sort(dates)
        
        n_dates = len(dates)
        window_size = self.config.train_days + self.config.test_days
        
        if n_dates < window_size:
            raise InsufficientDataError(
                required=window_size,
                available=n_dates,
                context="walk-forward validation"
            )
        
        splits = []
        start_idx = 0
        
        while start_idx + window_size <= n_dates:
            train_end_idx = start_idx + self.config.train_days - 1
            test_start_idx = train_end_idx + self.config.gap_days + 1
            test_end_idx = test_start_idx + self.config.test_days - 1
            
            if test_end_idx >= n_dates:
                break
            
            train_start = dates[start_idx]
            train_end = dates[train_end_idx]
            test_start = dates[test_start_idx]
            test_end = dates[test_end_idx]
            
            # Split data
            train_mask = (df[date_column] >= train_start) & (df[date_column] <= train_end)
            test_mask = (df[date_column] >= test_start) & (df[date_column] <= test_end)
            
            train_df = df[train_mask].copy()
            test_df = df[test_mask].copy()
            
            if len(train_df) >= self.config.min_train_samples:
                splits.append((train_df, test_df, train_end, test_end))
                self.logger.info(
                    f"Split {len(splits)}: "
                    f"Train [{train_start.date()} to {train_end.date()}] ({len(train_df)} samples) | "
                    f"Test [{test_start.date()} to {test_end.date()}] ({len(test_df)} samples)"
                )
            
            # Move window forward by test period
            start_idx += self.config.test_days
        
        self.logger.info(f"Generated {len(splits)} walk-forward splits")
        return splits


# ============================================================================
# MODEL REGISTRY
# ============================================================================

class ModelRegistry(LoggerMixin):
    """
    Handles model persistence (save/load) and versioning.
    """
    
    def __init__(self, models_dir: Optional[Path] = None):
        """
        Initialize model registry.
        
        Args:
            models_dir: Directory for model storage
        """
        self.models_dir = models_dir or Path(__file__).parent.parent / 'models'
        self.models_dir.mkdir(exist_ok=True)
    
    def save_model(
        self,
        model: Any,
        model_name: str,
        version: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Path:
        """
        Save a trained model with metadata.
        
        Args:
            model: Trained model object
            model_name: Name for the model
            version: Version string (default: timestamp)
            metadata: Additional metadata to save
            
        Returns:
            Path to saved model
        """
        version = version or datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create model directory
        model_dir = self.models_dir / model_name / version
        model_dir.mkdir(parents=True, exist_ok=True)
        
        # Save model
        model_path = model_dir / 'model.joblib'
        joblib.dump(model, model_path)
        
        # Save metadata
        if metadata:
            metadata_path = model_dir / 'metadata.json'
            with open(metadata_path, 'w') as f:
                # Convert numpy types to Python types
                clean_metadata = self._clean_for_json(metadata)
                json.dump(clean_metadata, f, indent=2, default=str)
        
        self.logger.info(f"Saved model to {model_path}")
        return model_path
    
    def load_model(
        self,
        model_name: str,
        version: Optional[str] = None
    ) -> Tuple[Any, Optional[Dict]]:
        """
        Load a model and its metadata.
        
        Args:
            model_name: Name of the model
            version: Version to load (default: latest)
            
        Returns:
            Tuple of (model, metadata)
        """
        model_dir = self.models_dir / model_name
        
        if not model_dir.exists():
            raise ModelError(f"Model '{model_name}' not found")
        
        if version is None:
            # Get latest version
            versions = sorted(model_dir.iterdir(), reverse=True)
            if not versions:
                raise ModelError(f"No versions found for '{model_name}'")
            version_dir = versions[0]
        else:
            version_dir = model_dir / version
        
        if not version_dir.exists():
            raise ModelError(f"Version '{version}' not found for '{model_name}'")
        
        # Load model
        model_path = version_dir / 'model.joblib'
        model = joblib.load(model_path)
        
        # Load metadata
        metadata = None
        metadata_path = version_dir / 'metadata.json'
        if metadata_path.exists():
            with open(metadata_path) as f:
                metadata = json.load(f)
        
        self.logger.info(f"Loaded model from {model_path}")
        return model, metadata
    
    def list_models(self) -> Dict[str, List[str]]:
        """List all models and their versions."""
        models = {}
        
        for model_dir in self.models_dir.iterdir():
            if model_dir.is_dir():
                versions = [v.name for v in model_dir.iterdir() if v.is_dir()]
                models[model_dir.name] = sorted(versions, reverse=True)
        
        return models
    
    def _clean_for_json(self, obj: Any) -> Any:
        """Convert numpy types to JSON-serializable Python types."""
        if isinstance(obj, dict):
            return {k: self._clean_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._clean_for_json(v) for v in obj]
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (np.int32, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.float32, np.float64)):
            return float(obj)
        elif isinstance(obj, np.bool_):
            return bool(obj)
        return obj


# ============================================================================
# BASE MODEL TRAINER
# ============================================================================

class BaseModelTrainer(ABC, LoggerMixin):
    """
    Abstract base class for all model trainers.
    
    Provides common functionality:
    - Data loading from database
    - Triple Barrier labeling
    - Walk-forward validation
    - Metrics calculation
    - Model saving
    - Prediction storage
    
    Subclasses must implement:
    - model_name: Name of the model
    - create_model(): Create the ML model
    - get_feature_columns(): List of features to use
    """
    
    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        config: Optional[Config] = None,
        wf_config: Optional[WalkForwardConfig] = None,
        tb_config: Optional[TripleBarrierConfig] = None
    ):
        """
        Initialize the trainer.
        
        Args:
            db_manager: Database manager instance
            config: General configuration
            wf_config: Walk-forward validation configuration
            tb_config: Triple barrier configuration
        """
        self.config = config or Config()
        self.db = db_manager or DatabaseManager(self.config.database)
        self.wf_config = wf_config or WalkForwardConfig()
        self.tb_config = tb_config or TripleBarrierConfig()
        
        self.validator = WalkForwardValidator(self.wf_config)
        self.registry = ModelRegistry()
        self.feature_validator = FeatureValidator(raise_on_error=False)
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Unique name for this model."""
        pass
    
    @abstractmethod
    def create_model(self) -> Any:
        """Create and return the ML model instance."""
        pass
    
    @abstractmethod
    def get_feature_columns(self) -> List[str]:
        """Return list of feature column names to use."""
        pass
    
    def load_features(
        self,
        symbols: Optional[List[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Load feature data from database.
        
        Args:
            symbols: List of symbols to load (None = all)
            start_date: Start date filter
            end_date: End date filter
            
        Returns:
            DataFrame with features
        """
        query = """
            SELECT f.*, md.close, md.adj_close
            FROM technical_features f
            JOIN market_data_equity md 
                ON f.time = md.time AND f.symbol = md.symbol
            WHERE 1=1
        """
        params = {}
        
        if symbols:
            query += " AND f.symbol = ANY(:symbols)"
            params['symbols'] = symbols
        
        if start_date:
            query += " AND f.time >= :start_date"
            params['start_date'] = start_date
        
        if end_date:
            query += " AND f.time <= :end_date"
            params['end_date'] = end_date
        
        query += " ORDER BY f.symbol, f.time"
        
        df = self.db.query_df(query, params)
        self.logger.info(f"Loaded {len(df)} feature rows for {df['symbol'].nunique()} symbols")
        
        return df
    
    def apply_triple_barrier(
        self,
        df: pd.DataFrame,
        price_column: str = 'adj_close'
    ) -> pd.DataFrame:
        """
        Apply asymmetric Triple Barrier labeling.
        
        Labels:
        - 1: Price hits take-profit first (+2%)
        - 0: Price hits stop-loss first (-1%) or max holding period expires
        
        Args:
            df: DataFrame with price column
            price_column: Column to use for price
            
        Returns:
            DataFrame with 'target' column added
        """
        df = df.copy()
        df['target'] = 0
        
        prices = df[price_column].values
        n = len(prices)
        
        for i in range(n):
            entry_price = prices[i]
            tp_price = entry_price * (1 + self.tb_config.take_profit_pct)
            sl_price = entry_price * (1 - self.tb_config.stop_loss_pct)
            
            # Look ahead for max_holding_days
            for j in range(1, min(self.tb_config.max_holding_days + 1, n - i)):
                future_price = prices[i + j]
                
                if future_price >= tp_price:
                    df.iloc[i, df.columns.get_loc('target')] = 1
                    break
                elif future_price <= sl_price:
                    df.iloc[i, df.columns.get_loc('target')] = 0
                    break
        
        # Remove last rows where we can't look ahead
        df = df.iloc[:-self.tb_config.max_holding_days].copy()
        
        # Log class distribution
        class_dist = df['target'].value_counts()
        self.logger.info(f"Target distribution: {dict(class_dist)}")
        
        return df
    
    def calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_proba: Optional[np.ndarray] = None
    ) -> TrainingMetrics:
        """
        Calculate classification metrics.
        
        Args:
            y_true: True labels
            y_pred: Predicted labels
            y_proba: Predicted probabilities (for AUC-ROC)
            
        Returns:
            TrainingMetrics object
        """
        metrics = TrainingMetrics(
            accuracy=accuracy_score(y_true, y_pred),
            precision=precision_score(y_true, y_pred, zero_division=0),
            recall=recall_score(y_true, y_pred, zero_division=0),
            f1=f1_score(y_true, y_pred, zero_division=0),
            confusion_matrix=confusion_matrix(y_true, y_pred)
        )
        
        if y_proba is not None and len(np.unique(y_true)) > 1:
            try:
                metrics.auc_roc = roc_auc_score(y_true, y_proba)
            except ValueError:
                pass
        
        return metrics
    
    def store_predictions(
        self,
        predictions_df: pd.DataFrame,
        model_version: str
    ) -> int:
        """
        Store predictions in ai_predictions table using bulk insert.
        
        Args:
            predictions_df: DataFrame with time, symbol, prediction_proba, predicted_class
            model_version: Version string for the model
            
        Returns:
            Number of predictions stored
        """
        if predictions_df.empty:
            return 0
        
        # Prepare dataframe for bulk insert
        df = predictions_df.copy()
        df['model_name'] = self.model_name
        df['horizon'] = '1D'
        
        # Convert predicted_class (0/1) to predicted_direction (-1/1)
        df['predicted_direction'] = df['predicted_class'].apply(lambda x: 1 if x == 1 else -1)
        
        # Calculate confidence_score from prediction_proba
        df['confidence_score'] = df['prediction_proba'].apply(lambda x: min(abs(x - 0.5) * 2, 1.0))
        
        # Add predicted_volatility as None
        df['predicted_volatility'] = None
        
        # Select only needed columns
        insert_df = df[['time', 'symbol', 'model_name', 'horizon', 
                       'predicted_direction', 'confidence_score', 'predicted_volatility']]
        
        # Delete existing predictions for this model to avoid conflicts
        with self.db.transaction() as conn:
            conn.execute(
                text("DELETE FROM ai_predictions WHERE model_name = :model_name AND horizon = '1D'"),
                {"model_name": self.model_name}
            )
        
        # Bulk insert using pandas
        insert_df.to_sql(
            'ai_predictions',
            self.db.engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=1000
        )
        
        self.logger.info(f"Stored {len(insert_df)} predictions for {self.model_name}")
        return len(insert_df)
    
    def train(
        self,
        symbols: Optional[List[str]] = None,
        save_model: bool = True
    ) -> Tuple[Any, TrainingMetrics]:
        """
        Train the model using walk-forward validation.
        
        Args:
            symbols: List of symbols to train on (None = all)
            save_model: Whether to save the trained model
            
        Returns:
            Tuple of (trained_model, overall_metrics)
        """
        self.logger.info(f"Starting training for {self.model_name}")
        
        # Load data
        df = self.load_features(symbols=symbols)
        
        if df.empty:
            raise InsufficientDataError(required=100, available=0, context="training data")
        
        # Apply Triple Barrier labeling
        df = self.apply_triple_barrier(df)
        
        # Get feature columns
        feature_cols = self.get_feature_columns()
        available_cols = [c for c in feature_cols if c in df.columns]
        
        if len(available_cols) < len(feature_cols):
            missing = set(feature_cols) - set(available_cols)
            self.logger.warning(f"Missing features: {missing}")
        
        # Prepare features
        X = df[available_cols].values
        y = df['target'].values
        
        # Handle NaN/Inf
        X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
        
        # Walk-forward validation
        all_y_true = []
        all_y_pred = []
        all_y_proba = []
        all_predictions = []
        
        splits = self.validator.generate_splits(df, 'time')
        
        for i, (train_df, test_df, train_end, test_end) in enumerate(splits):
            self.logger.info(f"Processing split {i+1}/{len(splits)}")
            
            # Prepare train/test data
            X_train = train_df[available_cols].values
            y_train = train_df['target'].values
            X_test = test_df[available_cols].values
            y_test = test_df['target'].values
            
            X_train = np.nan_to_num(X_train, nan=0.0, posinf=0.0, neginf=0.0)
            X_test = np.nan_to_num(X_test, nan=0.0, posinf=0.0, neginf=0.0)
            
            # Create and train model
            model = self.create_model()
            model.fit(X_train, y_train)
            
            # Predict
            y_pred = model.predict(X_test)
            y_proba = (
                model.predict_proba(X_test)[:, 1] 
                if hasattr(model, 'predict_proba') 
                else y_pred.astype(float)
            )
            
            # Store predictions
            pred_df = test_df[['time', 'symbol']].copy()
            pred_df['prediction_proba'] = y_proba
            pred_df['predicted_class'] = y_pred
            all_predictions.append(pred_df)
            
            # Accumulate results
            all_y_true.extend(y_test)
            all_y_pred.extend(y_pred)
            all_y_proba.extend(y_proba)
            
            # Log fold metrics
            fold_metrics = self.calculate_metrics(y_test, y_pred, y_proba)
            self.logger.info(f"  Fold {i+1}: {fold_metrics}")
        
        # Calculate overall metrics
        overall_metrics = self.calculate_metrics(
            np.array(all_y_true),
            np.array(all_y_pred),
            np.array(all_y_proba)
        )
        
        self.logger.info(f"Overall metrics: {overall_metrics}")
        
        # Train final model on all data
        final_model = self.create_model()
        final_model.fit(X, y)
        
        # Save model
        version = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if save_model:
            self.registry.save_model(
                final_model,
                self.model_name,
                version=version,
                metadata={
                    'metrics': overall_metrics.to_dict(),
                    'feature_columns': available_cols,
                    'n_samples': len(X),
                    'n_splits': len(splits),
                    'config': {
                        'train_days': self.wf_config.train_days,
                        'test_days': self.wf_config.test_days,
                        'triple_barrier': {
                            'take_profit': self.tb_config.take_profit_pct,
                            'stop_loss': self.tb_config.stop_loss_pct,
                            'max_holding': self.tb_config.max_holding_days
                        }
                    }
                }
            )
        
        # Store all predictions
        if all_predictions:
            predictions_df = pd.concat(all_predictions, ignore_index=True)
            self.store_predictions(predictions_df, version)
        
        return final_model, overall_metrics


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_standard_feature_columns() -> List[str]:
    """
    Get the standard set of 66 technical analysis feature columns.
    
    Returns:
        List of feature column names
    """
    return [
        # Trend Indicators (15)
        'sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_200',
        'ema_5', 'ema_10', 'ema_20', 'ema_50', 'ema_200',
        'macd', 'macd_signal', 'macd_hist',
        'adx_14', 'adx_20',
        
        # Momentum Indicators (12)
        'rsi_14', 'rsi_21',
        'stoch_k', 'stoch_d',
        'williams_r',
        'cci_14', 'cci_20',
        'roc_10', 'roc_20',
        'momentum_10', 'momentum_20',
        'trix',
        
        # Volatility Indicators (10)
        'atr_14', 'atr_20',
        'bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_pct',
        'keltner_upper', 'keltner_lower',
        'donchian_width',
        
        # Volume Indicators (8)
        'obv', 'obv_ema',
        'vwap',
        'mfi_14',
        'ad_line',
        'cmf_20',
        'volume_sma_20',
        'volume_ratio',
        
        # Price Patterns (6)
        'log_return',
        'lin_reg_slope',
        'lin_reg_intercept',
        'lin_reg_r2',
        'price_channel_high',
        'price_channel_low',
        
        # Additional (15)
        'high_low_range',
        'close_to_high',
        'close_to_low',
        'gap',
        'true_range',
        'ulcer_index',
        'choppiness',
        'aroon_up', 'aroon_down', 'aroon_osc',
        'ppo', 'ppo_signal',
        'kst', 'kst_signal',
        'tsi'
    ]
