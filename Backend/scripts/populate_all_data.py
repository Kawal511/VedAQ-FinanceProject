"""
Master Data Population Script
==============================
Orchestrates the complete data pipeline:
1. Ingest market data for all tickers
2. Generate technical features
3. Populate market regimes

Author: Lead Architect
Date: January 2026
"""

import subprocess
import sys
import logging
from datetime import datetime
from sqlalchemy import create_engine, text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/quant_db"

def get_all_tickers():
    """Get all active tickers from database"""
    engine = create_engine(DATABASE_URL)
    query = "SELECT symbol FROM tickers WHERE is_active = TRUE ORDER BY symbol"
    
    with engine.connect() as conn:
        result = conn.execute(text(query))
        tickers = [row[0] for row in result]
    
    logger.info(f"Found {len(tickers)} active tickers")
    return tickers

def run_command(description, command):
    """Run a command and handle errors"""
    logger.info("=" * 80)
    logger.info(f"STEP: {description}")
    logger.info("=" * 80)
    logger.info(f"Command: {command}")
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            capture_output=False,
            text=True
        )
        logger.info(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"✗ {description} failed with exit code {e.returncode}")
        return False

def main():
    """Main execution"""
    start_time = datetime.now()
    
    logger.info("=" * 80)
    logger.info("MASTER DATA POPULATION PIPELINE")
    logger.info("=" * 80)
    logger.info(f"Start time: {start_time}")
    
    # Get tickers
    tickers = get_all_tickers()
    ticker_list = " ".join(tickers)
    
    # Step 1: Ingest market data (run for all tickers by default)
    success = run_command(
        "Step 1: Ingest Market Data",
        "python scripts/data_ingestion.py --force"
    )
    if not success:
        logger.warning("Market data ingestion had issues, continuing...")
    
    # Step 2: Generate technical features
    success = run_command(
        "Step 2: Generate Technical Features",
        "python scripts/generate_features.py"
    )
    if not success:
        logger.error("Feature generation failed, stopping pipeline")
        sys.exit(1)
    
    # Step 3: Populate market regimes
    success = run_command(
        "Step 3: Populate Market Regimes",
        "python scripts/populate_market_regimes.py"
    )
    if not success:
        logger.warning("Market regimes population had issues, continuing...")
    
    end_time = datetime.now()
    duration = end_time - start_time
    
    logger.info("=" * 80)
    logger.info("PIPELINE COMPLETE!")
    logger.info("=" * 80)
    logger.info(f"End time: {end_time}")
    logger.info(f"Duration: {duration}")
    logger.info("\nDatabase is now ready for training!")
    logger.info("Next commands:")
    logger.info("  python scripts/train_ensemble.py")
    logger.info("  python scripts/build_and_run_rag.py")
    logger.info("  python scripts/backtest_v8.py")

if __name__ == "__main__":
    main()
