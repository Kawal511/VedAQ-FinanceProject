"""
Hyperparameter Optimization with Optuna - Train Optimized Models
==================================================================

This script uses Optuna to find optimal hyperparameters for:
1. RandomForest Classifier
2. XGBoost Classifier

Key Features:
- Walk-Forward Validation (TimeSeriesSplit) to prevent look-ahead bias
- Optimizes for Precision (bullish signal quality)
- Saves best models and generates predictions
- Inserts predictions into ai_predictions table

Author: Senior AI Quantitative Architect
Date: January 2026
"""

import os
import sys
import warnings
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sklearn.model_selection import TimeSeriesSplit
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, accuracy_score, classification_report
import xgboost as xgb
import optuna
from optuna.samplers import TPESampler

warnings.filterwarnings('ignore')

# Database Configuration
DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

# Model Save Paths
OPTIMIZED_RF_DIR = os.path.join(os.path.dirname(__file__), 'models', 'Optimized_RF')
OPTIMIZED_XGB_DIR = os.path.join(os.path.dirname(__file__), 'models', 'Optimized_XGB')

os.makedirs(OPTIMIZED_RF_DIR, exist_ok=True)
os.makedirs(OPTIMIZED_XGB_DIR, exist_ok=True)


class ModelOptimizer:
    """
    Optimize ML models using Optuna with walk-forward validation.
    """
    
    def __init__(self, n_trials: int = 30, n_splits: int = 5):
        self.n_trials = n_trials
        self.n_splits = n_splits
        self.X_train = None
        self.y_train = None
        self.X_test = None
        self.y_test = None
        self.train_data = None
        self.test_data = None
        
    def load_and_prepare_data(self):
        """Load technical features and prepare train/test splits."""
        print("\n" + "=" * 80)
        print("📥 LOADING DATA FROM DATABASE")
        print("=" * 80)
        
        # Load market data with features
        query = """
        SELECT 
            m.time,
            m.symbol,
            m.close,
            m.volume,
            r.regime_label,
            -- Price features
            LAG(m.close, 1) OVER (PARTITION BY m.symbol ORDER BY m.time) as prev_close,
            LAG(m.close, 5) OVER (PARTITION BY m.symbol ORDER BY m.time) as close_5d_ago,
            LAG(m.close, 10) OVER (PARTITION BY m.symbol ORDER BY m.time) as close_10d_ago,
            -- Volume features
            AVG(m.volume) OVER (PARTITION BY m.symbol ORDER BY m.time ROWS BETWEEN 20 PRECEDING AND CURRENT ROW) as volume_sma_20,
            -- Returns
            (m.close - LAG(m.close, 1) OVER (PARTITION BY m.symbol ORDER BY m.time)) / 
                NULLIF(LAG(m.close, 1) OVER (PARTITION BY m.symbol ORDER BY m.time), 0) as return_1d,
            (m.close - LAG(m.close, 5) OVER (PARTITION BY m.symbol ORDER BY m.time)) / 
                NULLIF(LAG(m.close, 5) OVER (PARTITION BY m.symbol ORDER BY m.time), 0) as return_5d,
            -- Target: Next day return (for classification)
            LEAD(m.close, 1) OVER (PARTITION BY m.symbol ORDER BY m.time) as next_close
        FROM market_data_equity m
        LEFT JOIN market_regimes r ON m.time = r.time AND m.symbol = r.symbol
        WHERE m.time >= '2022-01-01'
        ORDER BY m.symbol, m.time
        """
        
        print("🔄 Executing SQL query...")
        df = pd.read_sql(query, engine)
        df['time'] = pd.to_datetime(df['time'])
        
        print(f"✅ Loaded {len(df):,} rows for {df['symbol'].nunique()} symbols")
        print(f"📅 Date Range: {df['time'].min().date()} to {df['time'].max().date()}")
        
        # Calculate target (bullish if next day closes higher)
        df['target'] = (df['next_close'] > df['close']).astype(int)
        
        # Drop rows with missing values
        df = df.dropna()
        
        print(f"🧹 After cleaning: {len(df):,} rows")
        print(f"📊 Target Distribution:")
        print(df['target'].value_counts().sort_index())
        
        # Feature engineering
        print("\n🔧 Engineering additional features...")
        
        # Calculate technical indicators per symbol
        grouped_dfs = []
        for symbol in df['symbol'].unique():
            symbol_df = df[df['symbol'] == symbol].copy()
            symbol_df = symbol_df.sort_values('time')
            
            # SMA features
            symbol_df['sma_5'] = symbol_df['close'].rolling(5).mean()
            symbol_df['sma_10'] = symbol_df['close'].rolling(10).mean()
            symbol_df['sma_20'] = symbol_df['close'].rolling(20).mean()
            symbol_df['sma_50'] = symbol_df['close'].rolling(50).mean()
            
            # RSI
            delta = symbol_df['close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = -delta.where(delta < 0, 0).rolling(14).mean()
            rs = gain / loss.replace(0, np.nan)
            symbol_df['rsi_14'] = 100 - (100 / (1 + rs))
            
            # ATR
            high = symbol_df['close'] * 1.02  # Approximate
            low = symbol_df['close'] * 0.98
            prev_close = symbol_df['close'].shift(1)
            tr1 = high - low
            tr2 = abs(high - prev_close)
            tr3 = abs(low - prev_close)
            true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            symbol_df['atr_14'] = true_range.rolling(14).mean()
            
            # Momentum features
            symbol_df['momentum_5'] = symbol_df['close'] - symbol_df['close'].shift(5)
            symbol_df['momentum_10'] = symbol_df['close'] - symbol_df['close'].shift(10)
            
            # Volume features
            symbol_df['volume_ratio'] = symbol_df['volume'] / symbol_df['volume_sma_20']
            
            # Price relative to SMAs
            symbol_df['price_vs_sma5'] = (symbol_df['close'] - symbol_df['sma_5']) / symbol_df['sma_5']
            symbol_df['price_vs_sma20'] = (symbol_df['close'] - symbol_df['sma_20']) / symbol_df['sma_20']
            symbol_df['price_vs_sma50'] = (symbol_df['close'] - symbol_df['sma_50']) / symbol_df['sma_50']
            
            grouped_dfs.append(symbol_df)
        
        df = pd.concat(grouped_dfs, ignore_index=True)
        df = df.sort_values(['time', 'symbol']).reset_index(drop=True)
        
        # Drop rows with NaN from indicator calculations
        df = df.dropna()
        
        print(f"✅ Final dataset: {len(df):,} rows after feature engineering")
        
        # Select features for training
        feature_cols = [
            'regime_label',
            'return_1d', 'return_5d',
            'sma_5', 'sma_10', 'sma_20', 'sma_50',
            'rsi_14', 'atr_14',
            'momentum_5', 'momentum_10',
            'volume_ratio',
            'price_vs_sma5', 'price_vs_sma20', 'price_vs_sma50'
        ]
        
        # Time-based split (80% train, 20% test)
        split_date = df['time'].quantile(0.8)
        train_df = df[df['time'] < split_date].copy()
        test_df = df[df['time'] >= split_date].copy()
        
        print(f"\n📊 TRAIN/TEST SPLIT:")
        print(f"  Train: {len(train_df):,} rows ({train_df['time'].min().date()} to {train_df['time'].max().date()})")
        print(f"  Test:  {len(test_df):,} rows ({test_df['time'].min().date()} to {test_df['time'].max().date()})")
        
        self.train_data = train_df
        self.test_data = test_df
        
        self.X_train = train_df[feature_cols].values
        self.y_train = train_df['target'].values
        self.X_test = test_df[feature_cols].values
        self.y_test = test_df['target'].values
        
        print(f"\n✅ Feature matrix prepared: {self.X_train.shape[1]} features")
        print("=" * 80 + "\n")
        
        return feature_cols
    
    def optimize_random_forest(self, trial):
        """Optuna objective function for RandomForest."""
        # Define hyperparameter search space
        params = {
            'n_estimators': trial.suggest_int('n_estimators', 100, 300, step=50),
            'max_depth': trial.suggest_int('max_depth', 3, 12),
            'min_samples_split': trial.suggest_int('min_samples_split', 2, 10),
            'min_samples_leaf': trial.suggest_int('min_samples_leaf', 2, 10),
            'max_features': trial.suggest_categorical('max_features', ['sqrt', 'log2']),
            'class_weight': 'balanced',
            'random_state': 42,
            'n_jobs': -1
        }
        
        # Walk-forward cross-validation
        tscv = TimeSeriesSplit(n_splits=self.n_splits)
        precision_scores = []
        
        for train_idx, val_idx in tscv.split(self.X_train):
            X_cv_train, X_cv_val = self.X_train[train_idx], self.X_train[val_idx]
            y_cv_train, y_cv_val = self.y_train[train_idx], self.y_train[val_idx]
            
            model = RandomForestClassifier(**params)
            model.fit(X_cv_train, y_cv_train)
            
            y_pred = model.predict(X_cv_val)
            precision = precision_score(y_cv_val, y_pred, average='binary', zero_division=0)
            precision_scores.append(precision)
        
        # Return average precision across folds
        return np.mean(precision_scores)
    
    def optimize_xgboost(self, trial):
        """Optuna objective function for XGBoost."""
        # Define hyperparameter search space
        params = {
            'learning_rate': trial.suggest_float('learning_rate', 0.005, 0.05, log=True),
            'max_depth': trial.suggest_int('max_depth', 3, 8),
            'min_child_weight': trial.suggest_int('min_child_weight', 1, 7),
            'subsample': trial.suggest_float('subsample', 0.6, 0.9),
            'colsample_bytree': trial.suggest_float('colsample_bytree', 0.6, 0.9),
            'n_estimators': trial.suggest_int('n_estimators', 100, 300, step=50),
            'gamma': trial.suggest_float('gamma', 0, 0.5),
            'scale_pos_weight': trial.suggest_float('scale_pos_weight', 1, 3),
            'random_state': 42,
            'n_jobs': -1,
            'eval_metric': 'logloss'
        }
        
        # Walk-forward cross-validation
        tscv = TimeSeriesSplit(n_splits=self.n_splits)
        precision_scores = []
        
        for train_idx, val_idx in tscv.split(self.X_train):
            X_cv_train, X_cv_val = self.X_train[train_idx], self.X_train[val_idx]
            y_cv_train, y_cv_val = self.y_train[train_idx], self.y_train[val_idx]
            
            model = xgb.XGBClassifier(**params)
            model.fit(X_cv_train, y_cv_train, verbose=False)
            
            y_pred = model.predict(X_cv_val)
            precision = precision_score(y_cv_val, y_pred, average='binary', zero_division=0)
            precision_scores.append(precision)
        
        # Return average precision across folds
        return np.mean(precision_scores)
    
    def train_and_save_best_model(self, model_type: str, best_params: dict, feature_cols: list):
        """Train final model with best parameters and save it."""
        print(f"\n🎯 Training final {model_type} model with best parameters...")
        import json
        if model_type == 'RandomForest':
            model = RandomForestClassifier(**best_params)
            save_dir = OPTIMIZED_RF_DIR
        else:  # XGBoost
            model = xgb.XGBClassifier(**best_params)
            save_dir = OPTIMIZED_XGB_DIR

        # Train on full training set
        model.fit(self.X_train, self.y_train)

        # Evaluate on test set
        y_pred_train = model.predict(self.X_train)
        y_pred_test = model.predict(self.X_test)

        train_acc = accuracy_score(self.y_train, y_pred_train)
        test_acc = accuracy_score(self.y_test, y_pred_test)
        train_prec = precision_score(self.y_train, y_pred_train, average='binary', zero_division=0)
        test_prec = precision_score(self.y_test, y_pred_test, average='binary', zero_division=0)
        train_recall = recall_score(self.y_train, y_pred_train, average='binary', zero_division=0)
        test_recall = recall_score(self.y_test, y_pred_test, average='binary', zero_division=0)
        train_f1 = f1_score(self.y_train, y_pred_train, average='binary', zero_division=0)
        test_f1 = f1_score(self.y_test, y_pred_test, average='binary', zero_division=0)

        print(f"\n📊 FINAL MODEL PERFORMANCE:")
        print(f"  Train Accuracy:  {train_acc:.4f}")
        print(f"  Test Accuracy:   {test_acc:.4f}")
        print(f"  Train Precision: {train_prec:.4f}")
        print(f"  Test Precision:  {test_prec:.4f}")
        print(f"  Train Recall:    {train_recall:.4f}")
        print(f"  Test Recall:     {test_recall:.4f}")
        print(f"  Train F1:        {train_f1:.4f}")
        print(f"  Test F1:         {test_f1:.4f}")

        print("\n📋 Test Set Classification Report:")
        print(classification_report(self.y_test, y_pred_test, target_names=['Bearish', 'Bullish']))

        # Save model (clean slate approach)
        model_path = os.path.join(save_dir, f'{model_type}_model.pkl')

        # Delete old file if it exists (avoid corruption)
        if os.path.exists(model_path):
            os.remove(model_path)
            print(f"🗑️  Removed old model file: {model_path}")

        # Save with compression for integrity
        joblib.dump(model, model_path, compress=3)
        print(f"💾 Model saved successfully!")
        print(f"   Path: {os.path.abspath(model_path)}")
        print(f"   Size: {os.path.getsize(model_path) / 1024:.2f} KB")

        # Save feature names
        feature_path = os.path.join(save_dir, 'feature_names.txt')
        with open(feature_path, 'w') as f:
            f.write('\n'.join(feature_cols))
        print(f"💾 Feature names saved to: {feature_path}")

        # Save metrics to JSON for API
        metrics_path = os.path.join(save_dir, 'metrics.json')
        metrics = {
            'train_accuracy': float(train_acc),
            'test_accuracy': float(test_acc),
            'train_precision': float(train_prec),
            'test_precision': float(test_prec),
            'train_recall': float(train_recall),
            'test_recall': float(test_recall),
            'train_f1': float(train_f1),
            'test_f1': float(test_f1),
            'test_samples': len(self.y_test),
            'train_samples': len(self.y_train),
            'last_trained': datetime.now().isoformat(),
            'params': best_params
        }
        with open(metrics_path, 'w') as f:
            json.dump(metrics, f, indent=2)
        print(f"💾 Metrics saved to: {metrics_path}")

        return model
    
    def generate_predictions(self, model, model_name: str, feature_cols: list):
        """Generate predictions for full dataset and save to database."""
        print(f"\n📈 Generating predictions for {model_name}...")
        
        # Combine train and test data
        full_data = pd.concat([self.train_data, self.test_data], ignore_index=True)
        full_data = full_data.sort_values(['symbol', 'time']).reset_index(drop=True)
        
        X_full = full_data[feature_cols].values
        
        # Generate predictions and probabilities
        predictions = model.predict(X_full)
        probabilities = model.predict_proba(X_full)
        
        # Convert to directional signals (-1 or +1)
        predicted_direction = np.where(predictions == 1, 1, -1)
        
        # Confidence score (probability of predicted class)
        confidence_scores = np.max(probabilities, axis=1)
        
        # Create predictions DataFrame
        pred_df = pd.DataFrame({
            'time': full_data['time'],
            'symbol': full_data['symbol'],
            'predicted_direction': predicted_direction,
            'confidence_score': confidence_scores,
            'model_name': model_name,
            'horizon': '1D',
            'created_at': datetime.now()
        })
        
        print(f"✅ Generated {len(pred_df):,} predictions")
        print(f"📊 Prediction Distribution:")
        print(pred_df['predicted_direction'].value_counts().sort_index())
        print(f"📈 Avg Confidence: {pred_df['confidence_score'].mean():.4f}")
        print(f"🎯 Bullish Signals: {(pred_df['predicted_direction'] == 1).sum():,} "
              f"({(pred_df['predicted_direction'] == 1).sum() / len(pred_df) * 100:.2f}%)")
        
        # Save to database
        print(f"\n💾 Saving predictions to database...")
        
        # Delete existing predictions for this model
        with engine.begin() as conn:
            conn.execute(text(f"DELETE FROM ai_predictions WHERE model_name = '{model_name}'"))
            print(f"🗑️ Deleted existing predictions for {model_name}")
        
        # Insert new predictions
        pred_df.to_sql('ai_predictions', engine, if_exists='append', index=False, method='multi', chunksize=1000)
        
        print(f"✅ Predictions saved to ai_predictions table")
        
        return pred_df


def main():
    """Main execution function."""
    print("\n" + "=" * 80)
    print(" " * 20 + "HYPERPARAMETER OPTIMIZATION")
    print(" " * 15 + "Optuna + Walk-Forward Validation")
    print("=" * 80)
    
    # Initialize optimizer
    optimizer = ModelOptimizer(n_trials=30, n_splits=5)
    
    # Load and prepare data
    feature_cols = optimizer.load_and_prepare_data()
    
    # ==================== OPTIMIZE RANDOM FOREST ====================
    print("\n" + "=" * 80)
    print("🌲 OPTIMIZING RANDOM FOREST")
    print("=" * 80)
    
    study_rf = optuna.create_study(
        direction='maximize',
        sampler=TPESampler(seed=42),
        study_name='RandomForest_Optimization'
    )
    
    print(f"\n🔍 Running {optimizer.n_trials} trials with {optimizer.n_splits}-fold TimeSeriesSplit...")
    study_rf.optimize(optimizer.optimize_random_forest, n_trials=optimizer.n_trials, show_progress_bar=True)
    
    print(f"\n✅ Optimization Complete!")
    print(f"🏆 Best Precision Score: {study_rf.best_value:.4f}")
    print(f"📋 Best Hyperparameters:")
    for key, value in study_rf.best_params.items():
        print(f"  {key}: {value}")
    
    # Train and save best RF model
    best_rf_params = study_rf.best_params.copy()
    best_rf_params.update({
        'class_weight': 'balanced',
        'random_state': 42,
        'n_jobs': -1
    })
    
    rf_model = optimizer.train_and_save_best_model('RandomForest', best_rf_params, feature_cols)
    
    # Generate and save RF predictions
    optimizer.generate_predictions(rf_model, 'Optimized_RF', feature_cols)
    
    # ==================== OPTIMIZE XGBOOST ====================
    print("\n" + "=" * 80)
    print("🚀 OPTIMIZING XGBOOST")
    print("=" * 80)
    
    study_xgb = optuna.create_study(
        direction='maximize',
        sampler=TPESampler(seed=42),
        study_name='XGBoost_Optimization'
    )
    
    print(f"\n🔍 Running {optimizer.n_trials} trials with {optimizer.n_splits}-fold TimeSeriesSplit...")
    study_xgb.optimize(optimizer.optimize_xgboost, n_trials=optimizer.n_trials, show_progress_bar=True)
    
    print(f"\n✅ Optimization Complete!")
    print(f"🏆 Best Precision Score: {study_xgb.best_value:.4f}")
    print(f"📋 Best Hyperparameters:")
    for key, value in study_xgb.best_params.items():
        print(f"  {key}: {value}")
    
    # Train and save best XGBoost model
    best_xgb_params = study_xgb.best_params.copy()
    best_xgb_params.update({
        'random_state': 42,
        'n_jobs': -1,
        'eval_metric': 'logloss'
    })
    
    xgb_model = optimizer.train_and_save_best_model('XGBoost', best_xgb_params, feature_cols)
    
    # Generate and save XGBoost predictions
    optimizer.generate_predictions(xgb_model, 'Optimized_XGB', feature_cols)
    
    # ==================== SUMMARY ====================
    print("\n" + "=" * 80)
    print("📊 OPTIMIZATION SUMMARY")
    print("=" * 80)
    print(f"\n🌲 RandomForest:")
    print(f"  Best Precision: {study_rf.best_value:.4f}")
    print(f"  Model saved to: {OPTIMIZED_RF_DIR}")
    
    print(f"\n🚀 XGBoost:")
    print(f"  Best Precision: {study_xgb.best_value:.4f}")
    print(f"  Model saved to: {OPTIMIZED_XGB_DIR}")
    
    print("\n💾 Predictions saved to ai_predictions table:")
    print("  - Optimized_RF")
    print("  - Optimized_XGB")
    
    print("\n✅ Hyperparameter optimization complete!")
    print("🎯 Next step: Run backtest_master_v9.py with optimized predictions")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
