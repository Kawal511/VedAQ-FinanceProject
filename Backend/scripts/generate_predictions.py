"""
Generate Predictions from Trained Models
=========================================
Load saved models and generate predictions without retraining.
"""

import sys
import logging
from pathlib import Path
import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import joblib
from datetime import datetime

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent))
from core import DatabaseManager, setup_logger

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/quant_db"

def find_latest_model(model_base_name: str) -> Path:
    """Find the most recent saved model."""
    models_dir = Path(__file__).parent / 'models' / model_base_name
    
    if not models_dir.exists():
        raise FileNotFoundError(f"No models found for {model_base_name}")
    
    # Get all version directories
    versions = [d for d in models_dir.iterdir() if d.is_dir()]
    
    if not versions:
        raise FileNotFoundError(f"No model versions found for {model_base_name}")
    
    # Sort by name (which is timestamp) and get latest
    latest = sorted(versions)[-1]
    model_file = latest / 'model.joblib'
    
    if not model_file.exists():
        raise FileNotFoundError(f"Model file not found: {model_file}")
    
    logger.info(f"Found model: {model_file}")
    return model_file


def load_features():
    """Load features from database."""
    db = DatabaseManager()
    
    query = """
        SELECT *
        FROM technical_features
        ORDER BY symbol, time
    """
    
    df = pd.read_sql(query, db.engine, parse_dates=['time'])
    logger.info(f"Loaded {len(df)} feature rows for {df['symbol'].nunique()} symbols")
    
    return df


def generate_predictions_for_model(model_name: str, feature_df: pd.DataFrame):
    """Generate and store predictions for a single model."""
    logger.info(f"\n{'='*80}")
    logger.info(f"Processing: {model_name}")
    logger.info(f"{'='*80}")
    
    # Load trained model
    try:
        model_path = find_latest_model(model_name)
        model = joblib.load(model_path)
        logger.info(f"Loaded model from {model_path}")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        return
    
    # Prepare feature columns (remove non-feature columns)
    exclude_cols = {'time', 'symbol'}
    feature_cols = [col for col in feature_df.columns if col not in exclude_cols]
    
    # Clean data: replace inf/nan with 0
    X = feature_df[feature_cols].replace([np.inf, -np.inf], np.nan).fillna(0)
    
    # Generate predictions
    logger.info(f"Generating predictions for {len(X)} samples...")
    
    y_pred = model.predict(X)
    
    if hasattr(model, 'predict_proba'):
        y_proba = model.predict_proba(X)[:, 1]
    else:
        y_proba = y_pred.astype(float)
    
    # Create predictions dataframe
    pred_df = pd.DataFrame({
        'time': feature_df['time'],
        'symbol': feature_df['symbol'],
        'model_name': model_name,
        'horizon': '1D',
        'predicted_direction': [1 if p == 1 else -1 for p in y_pred],
        'confidence_score': [min(abs(p - 0.5) * 2, 1.0) for p in y_proba],
        'predicted_volatility': None
    })
    
    # Store predictions in database
    logger.info(f"Storing {len(pred_df)} predictions...")
    
    db = DatabaseManager()
    
    # Delete existing predictions for this model
    with db.transaction() as conn:
        conn.execute(
            text("DELETE FROM ai_predictions WHERE model_name = :model_name AND horizon = '1D'"),
            {"model_name": model_name}
        )
    
    # Bulk insert
    pred_df.to_sql(
        'ai_predictions',
        db.engine,
        if_exists='append',
        index=False,
        method='multi',
        chunksize=1000
    )
    
    logger.info(f"✓ Stored {len(pred_df)} predictions for {model_name}")
    
    # Show sample statistics
    bull_pct = (pred_df['predicted_direction'] == 1).sum() / len(pred_df) * 100
    bear_pct = (pred_df['predicted_direction'] == -1).sum() / len(pred_df) * 100
    avg_conf = pred_df['confidence_score'].mean()
    
    logger.info(f"  Bull predictions: {bull_pct:.1f}%")
    logger.info(f"  Bear predictions: {bear_pct:.1f}%")
    logger.info(f"  Average confidence: {avg_conf:.3f}")


def main():
    """Main execution."""
    logger.info("="*80)
    logger.info("GENERATE PREDICTIONS FROM TRAINED MODELS")
    logger.info("="*80)
    
    # Load features once
    logger.info("\nLoading features from database...")
    feature_df = load_features()
    
    # Models to process
    models = [
        'Logistic_Baseline',
        'Random_Forest_Baseline',
        'Decision_Tree_Baseline',
        'Neural_Network_Baseline'
    ]
    
    success_count = 0
    
    for model_name in models:
        try:
            generate_predictions_for_model(model_name, feature_df)
            success_count += 1
        except Exception as e:
            logger.error(f"Failed to process {model_name}: {e}")
            continue
    
    logger.info("\n" + "="*80)
    logger.info(f"COMPLETE: {success_count}/{len(models)} models processed")
    logger.info("="*80)
    
    # Show final database state
    db = DatabaseManager()
    result = db.query_df("""
        SELECT 
            model_name, 
            COUNT(*) as predictions,
            COUNT(DISTINCT symbol) as symbols,
            MIN(time) as earliest,
            MAX(time) as latest
        FROM ai_predictions
        WHERE horizon = '1D'
        GROUP BY model_name
        ORDER BY model_name
    """)
    
    if not result.empty:
        logger.info("\nDatabase Summary:")
        print(result.to_string(index=False))
    else:
        logger.warning("No predictions found in database")


if __name__ == "__main__":
    main()
