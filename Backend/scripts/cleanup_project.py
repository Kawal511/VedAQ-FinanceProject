#!/usr/bin/env python3
"""
Production Cleanup Script - AI Council Hedge Fund
Removes experimental artifacts and prepares for containerized deployment.
"""

import os
import shutil
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Define project root (parent of scripts/)
PROJECT_ROOT = Path(__file__).parent.parent.absolute()


def remove_old_backtests():
    """Remove outdated backtest versions (keep v9.py as production logic)."""
    logger.info("🗑️  Cleaning old backtest versions...")
    
    backtest_files = [
        "backtest_master_v9_1.py",
        "backtest_master_v9_2.py",
        "backtest_master_v9_3.py",
        "backtest_master_v9_4.py",
    ]
    
    deleted_count = 0
    for filename in backtest_files:
        filepath = PROJECT_ROOT / "scripts" / filename
        if filepath.exists():
            try:
                filepath.unlink()
                logger.info(f"   ✅ Deleted: {filename}")
                deleted_count += 1
            except Exception as e:
                logger.error(f"   ❌ Failed to delete {filename}: {e}")
        else:
            logger.debug(f"   ⏭️  Not found: {filename}")
    
    logger.info(f"✅ Removed {deleted_count} old backtest files")


def remove_unused_models():
    """Keep only Optimized_RF and Optimized_XGB, remove Baseline/Meta_Learner."""
    logger.info("🗑️  Cleaning unused model directories...")
    
    models_dir = PROJECT_ROOT / "scripts" / "models"
    
    if not models_dir.exists():
        logger.warning("   ⚠️  models/ directory not found")
        return
    
    # Models to keep
    keep_models = {"Optimized_RF", "Optimized_XGB"}
    
    deleted_count = 0
    for item in models_dir.iterdir():
        if item.is_dir() and item.name not in keep_models:
            try:
                shutil.rmtree(item)
                logger.info(f"   ✅ Deleted: {item.name}")
                deleted_count += 1
            except Exception as e:
                logger.error(f"   ❌ Failed to delete {item.name}: {e}")
    
    logger.info(f"✅ Removed {deleted_count} unused model directories")


def remove_temporary_files():
    """Remove __pycache__, .pytest_cache, and .log files."""
    logger.info("🗑️  Cleaning temporary files...")
    
    deleted_count = 0
    
    # Remove __pycache__ directories
    for pycache_dir in PROJECT_ROOT.rglob("__pycache__"):
        try:
            shutil.rmtree(pycache_dir)
            logger.info(f"   ✅ Deleted: {pycache_dir.relative_to(PROJECT_ROOT)}")
            deleted_count += 1
        except Exception as e:
            logger.error(f"   ❌ Failed to delete {pycache_dir}: {e}")
    
    # Remove .pytest_cache
    pytest_cache = PROJECT_ROOT / ".pytest_cache"
    if pytest_cache.exists():
        try:
            shutil.rmtree(pytest_cache)
            logger.info(f"   ✅ Deleted: .pytest_cache")
            deleted_count += 1
        except Exception as e:
            logger.error(f"   ❌ Failed to delete .pytest_cache: {e}")
    
    # Remove .log files
    for log_file in PROJECT_ROOT.rglob("*.log"):
        try:
            log_file.unlink()
            logger.info(f"   ✅ Deleted: {log_file.relative_to(PROJECT_ROOT)}")
            deleted_count += 1
        except Exception as e:
            logger.error(f"   ❌ Failed to delete {log_file}: {e}")
    
    logger.info(f"✅ Removed {deleted_count} temporary files/directories")


def prompt_clear_paper_trades():
    """Ask user if they want to clear paper_trades table for fresh start."""
    logger.info("📊 Database Cleanup Option")
    logger.info("=" * 60)
    
    response = input("\n❓ Clear paper_trades table to start fresh? (yes/no): ").strip().lower()
    
    if response in ['yes', 'y']:
        logger.info("🗑️  Clearing paper_trades table...")
        
        try:
            import sqlalchemy as sa
            from sqlalchemy import create_engine, text
            
            # Read database connection from .env
            from dotenv import load_dotenv
            load_dotenv()
            
            db_host = os.getenv("DB_HOST", "localhost")
            db_port = os.getenv("DB_PORT", "5432")
            db_name = os.getenv("DB_NAME", "quant_db")
            db_user = os.getenv("DB_USER", "postgres")
            db_pass = os.getenv("DB_PASSWORD", "postgres")
            
            database_url = f"postgresql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}"
            engine = create_engine(database_url)
            
            with engine.connect() as conn:
                # Clear paper_trades
                conn.execute(text("TRUNCATE TABLE paper_trades CASCADE;"))
                conn.commit()
                logger.info("   ✅ paper_trades table cleared successfully")
                
                # Optionally clear ai_predictions
                clear_predictions = input("   Also clear ai_predictions table? (yes/no): ").strip().lower()
                if clear_predictions in ['yes', 'y']:
                    conn.execute(text("TRUNCATE TABLE ai_predictions CASCADE;"))
                    conn.commit()
                    logger.info("   ✅ ai_predictions table cleared successfully")
            
            engine.dispose()
            
        except Exception as e:
            logger.error(f"   ❌ Failed to clear database tables: {e}")
            logger.warning("   Manual cleanup: docker exec timescaledb psql -U postgres -d quant_db -c 'TRUNCATE TABLE paper_trades CASCADE;'")
    else:
        logger.info("   ⏭️  Skipping database cleanup")


def generate_cleanup_report():
    """Generate summary report of cleanup actions."""
    logger.info("\n" + "=" * 60)
    logger.info("🎉 CLEANUP COMPLETE - PRODUCTION READY")
    logger.info("=" * 60)
    
    logger.info("\n📦 Retained Production Assets:")
    
    # Check models
    models_dir = PROJECT_ROOT / "scripts" / "models"
    if models_dir.exists():
        for model in models_dir.iterdir():
            if model.is_dir():
                model_size = sum(f.stat().st_size for f in model.rglob('*') if f.is_file())
                logger.info(f"   ✅ {model.name} ({model_size / 1024:.2f} KB)")
    
    logger.info("\n🚀 Next Steps:")
    logger.info("   1. Review README.md for updated documentation")
    logger.info("   2. Test build: docker build -t ai-hedge-fund .")
    logger.info("   3. Run production: docker-compose up -d")
    logger.info("   4. Monitor logs: docker logs -f ai-hedge-fund")


def main():
    """Execute production cleanup workflow."""
    logger.info("=" * 60)
    logger.info("🧹 AI COUNCIL HEDGE FUND - PRODUCTION CLEANUP")
    logger.info("=" * 60)
    logger.info(f"📂 Project Root: {PROJECT_ROOT}\n")
    
    # Confirm cleanup
    logger.warning("⚠️  This will delete experimental files and unused models")
    response = input("Continue? (yes/no): ").strip().lower()
    
    if response not in ['yes', 'y']:
        logger.info("❌ Cleanup cancelled")
        return
    
    print()
    
    # Execute cleanup tasks
    remove_old_backtests()
    print()
    
    remove_unused_models()
    print()
    
    remove_temporary_files()
    print()
    
    prompt_clear_paper_trades()
    print()
    
    generate_cleanup_report()


if __name__ == "__main__":
    main()
