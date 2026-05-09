"""
================================================================================
DATABASE MIGRATIONS MODULE
================================================================================
Unified database schema management and migrations.

This module consolidates:
- setup_market_regimes_table.py (table creation)
- migrate_tickers_parent_index.py (schema migrations)

Features:
- Version-controlled migrations
- Idempotent operations (safe to run multiple times)
- TimescaleDB hypertable support
- Automatic rollback on failure

Author: Lead Software Architect
Date: January 2026
================================================================================
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

# Import from core module
import sys
sys.path.insert(0, str(Path(__file__).parent))
from core import (
    Config,
    DatabaseManager,
    setup_logger,
    LoggerMixin,
    DatabaseError
)


# ============================================================================
# MIGRATION BASE CLASS
# ============================================================================

@dataclass
class MigrationInfo:
    """Metadata for a migration."""
    version: str
    name: str
    description: str
    applied_at: Optional[datetime] = None


class Migration(ABC, LoggerMixin):
    """
    Abstract base class for database migrations.
    
    Subclasses must implement:
    - version: Unique version identifier (e.g., '001', '002')
    - name: Short name for the migration
    - description: Detailed description
    - up(): Apply the migration
    - down(): Rollback the migration (optional)
    """
    
    @property
    @abstractmethod
    def version(self) -> str:
        """Unique version identifier."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Short migration name."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Detailed description."""
        pass
    
    @abstractmethod
    def up(self, conn) -> bool:
        """Apply the migration. Returns True on success."""
        pass
    
    def down(self, conn) -> bool:
        """Rollback the migration. Returns True on success."""
        self.logger.warning(f"Rollback not implemented for migration {self.version}")
        return False
    
    def get_info(self) -> MigrationInfo:
        """Get migration metadata."""
        return MigrationInfo(
            version=self.version,
            name=self.name,
            description=self.description
        )


# ============================================================================
# CONCRETE MIGRATIONS
# ============================================================================

class CreateMigrationTableMigration(Migration):
    """Create the migrations tracking table."""
    
    version = "000"
    name = "create_migrations_table"
    description = "Create table to track applied migrations"
    
    def up(self, conn) -> bool:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version VARCHAR(20) PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                applied_at TIMESTAMPTZ DEFAULT NOW()
            );
        """))
        self.logger.info("Created schema_migrations table")
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("DROP TABLE IF EXISTS schema_migrations;"))
        return True


class CreateMarketRegimesTableMigration(Migration):
    """Create the market_regimes table with TimescaleDB hypertable."""
    
    version = "001"
    name = "create_market_regimes"
    description = "Create market_regimes table for storing regime classifications"
    
    def up(self, conn) -> bool:
        # Check if table exists
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'market_regimes'
            );
        """))
        
        if result.scalar():
            self.logger.info("Table 'market_regimes' already exists")
            return True
        
        # Create table
        conn.execute(text("""
            CREATE TABLE market_regimes (
                time TIMESTAMPTZ NOT NULL,
                symbol TEXT NOT NULL,
                regime_label INTEGER NOT NULL,
                regime_name TEXT,
                confidence DOUBLE PRECISION,
                hmm_state INTEGER,
                volatility_regime TEXT,
                trend_strength DOUBLE PRECISION,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                
                CONSTRAINT market_regimes_regime_check 
                    CHECK (regime_label >= 0 AND regime_label <= 3)
            );
        """))
        self.logger.info("Created market_regimes table")
        
        # Create hypertable
        try:
            conn.execute(text("""
                SELECT create_hypertable(
                    'market_regimes', 
                    'time',
                    if_not_exists => TRUE
                );
            """))
            self.logger.info("Converted to TimescaleDB hypertable")
        except Exception as e:
            self.logger.warning(f"Could not create hypertable (TimescaleDB may not be installed): {e}")
        
        # Create indexes
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_market_regimes_symbol_time 
            ON market_regimes (symbol, time DESC);
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_market_regimes_regime 
            ON market_regimes (regime_label, time DESC);
        """))
        
        self.logger.info("Created indexes on market_regimes")
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("DROP TABLE IF EXISTS market_regimes CASCADE;"))
        return True


class CreateMarketRiskTableMigration(Migration):
    """Create the market_risk table for GARCH volatility forecasts."""
    
    version = "002"
    name = "create_market_risk"
    description = "Create market_risk table for volatility forecasts"
    
    def up(self, conn) -> bool:
        # Check if table exists
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'market_risk'
            );
        """))
        
        if result.scalar():
            self.logger.info("Table 'market_risk' already exists")
            return True
        
        conn.execute(text("""
            CREATE TABLE market_risk (
                time TIMESTAMPTZ NOT NULL,
                symbol TEXT NOT NULL,
                garch_volatility DOUBLE PRECISION,
                realized_vol_5d DOUBLE PRECISION,
                realized_vol_20d DOUBLE PRECISION,
                vol_regime TEXT,
                var_95 DOUBLE PRECISION,
                cvar_95 DOUBLE PRECISION,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """))
        self.logger.info("Created market_risk table")
        
        # Create hypertable
        try:
            conn.execute(text("""
                SELECT create_hypertable(
                    'market_risk', 
                    'time',
                    if_not_exists => TRUE
                );
            """))
        except Exception as e:
            self.logger.warning(f"Could not create hypertable: {e}")
        
        # Create index
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_market_risk_symbol_time 
            ON market_risk (symbol, time DESC);
        """))
        
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("DROP TABLE IF EXISTS market_risk CASCADE;"))
        return True


class AddParentIndexToTickersMigration(Migration):
    """Add parent_index column to tickers table."""
    
    version = "003"
    name = "add_parent_index"
    description = "Add parent_index column to tickers for regional index mapping"
    
    # Mapping of region to parent index
    REGION_TO_INDEX = {
        'IN': '^NSEI',  # Nifty 50 for India
        'US': '^GSPC'   # S&P 500 for USA
    }
    
    def up(self, conn) -> bool:
        # Check if column exists
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'tickers' 
                AND column_name = 'parent_index'
            );
        """))
        
        if result.scalar():
            self.logger.info("Column 'parent_index' already exists")
            return True
        
        # Add column
        conn.execute(text("""
            ALTER TABLE tickers 
            ADD COLUMN parent_index TEXT;
        """))
        self.logger.info("Added 'parent_index' column")
        
        # Populate based on region
        for region, index in self.REGION_TO_INDEX.items():
            result = conn.execute(
                text("""
                    UPDATE tickers 
                    SET parent_index = :index 
                    WHERE region = :region 
                    AND instrument_type = 'EQUITY'
                    AND parent_index IS NULL
                """),
                {"region": region, "index": index}
            )
            self.logger.info(f"Set parent_index='{index}' for {region} equities")
        
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("""
            ALTER TABLE tickers 
            DROP COLUMN IF EXISTS parent_index;
        """))
        return True


class CreateSyntheticScenariosTableMigration(Migration):
    """Create table for TimeGAN synthetic market scenarios."""
    
    version = "004"
    name = "create_synthetic_scenarios"
    description = "Create table for GAN-generated synthetic market data"
    
    def up(self, conn) -> bool:
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'synthetic_market_scenarios'
            );
        """))
        
        if result.scalar():
            self.logger.info("Table 'synthetic_market_scenarios' already exists")
            return True
        
        conn.execute(text("""
            CREATE TABLE synthetic_market_scenarios (
                scenario_id SERIAL,
                generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                symbol TEXT NOT NULL,
                scenario_type TEXT DEFAULT 'timegan',
                sequence_position INTEGER NOT NULL,
                log_return DOUBLE PRECISION,
                volatility DOUBLE PRECISION,
                volume_ratio DOUBLE PRECISION,
                adx DOUBLE PRECISION,
                rsi DOUBLE PRECISION,
                macd DOUBLE PRECISION,
                regime_label INTEGER,
                
                PRIMARY KEY (scenario_id, sequence_position)
            );
        """))
        self.logger.info("Created synthetic_market_scenarios table")
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_synthetic_symbol 
            ON synthetic_market_scenarios (symbol, generated_at);
        """))
        
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("DROP TABLE IF EXISTS synthetic_market_scenarios CASCADE;"))
        return True


class CreateAIPredictionsTableMigration(Migration):
    """Create/verify ai_predictions table structure."""
    
    version = "005"
    name = "create_ai_predictions"
    description = "Create table for ML model predictions"
    
    def up(self, conn) -> bool:
        result = conn.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'ai_predictions'
            );
        """))
        
        if result.scalar():
            self.logger.info("Table 'ai_predictions' already exists")
            return True
        
        conn.execute(text("""
            CREATE TABLE ai_predictions (
                time TIMESTAMPTZ NOT NULL,
                symbol TEXT NOT NULL,
                model_name TEXT NOT NULL,
                model_version TEXT,
                prediction_proba DOUBLE PRECISION,
                predicted_class INTEGER,
                confidence DOUBLE PRECISION,
                feature_importance JSONB,
                created_at TIMESTAMPTZ DEFAULT NOW()
            );
        """))
        self.logger.info("Created ai_predictions table")
        
        try:
            conn.execute(text("""
                SELECT create_hypertable(
                    'ai_predictions', 
                    'time',
                    if_not_exists => TRUE
                );
            """))
        except Exception as e:
            self.logger.warning(f"Could not create hypertable: {e}")
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_ai_predictions_symbol_time 
            ON ai_predictions (symbol, time DESC);
        """))
        
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS idx_ai_predictions_model 
            ON ai_predictions (model_name, time DESC);
        """))
        
        return True
    
    def down(self, conn) -> bool:
        conn.execute(text("DROP TABLE IF EXISTS ai_predictions CASCADE;"))
        return True


# ============================================================================
# MIGRATION MANAGER
# ============================================================================

class MigrationManager(LoggerMixin):
    """
    Manages database migrations with version tracking.
    
    Features:
    - Tracks applied migrations in schema_migrations table
    - Runs migrations in order
    - Supports rollback (if implemented)
    - Idempotent operations
    """
    
    # Register all migrations here
    MIGRATIONS: List[type] = [
        CreateMigrationTableMigration,
        CreateMarketRegimesTableMigration,
        CreateMarketRiskTableMigration,
        AddParentIndexToTickersMigration,
        CreateSyntheticScenariosTableMigration,
        CreateAIPredictionsTableMigration,
    ]
    
    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize migration manager.
        
        Args:
            db_manager: Database manager instance
        """
        self.db = db_manager or DatabaseManager()
    
    def get_applied_versions(self) -> set:
        """Get set of already applied migration versions."""
        try:
            df = self.db.query_df(
                "SELECT version FROM schema_migrations",
                {}
            )
            return set(df['version'].tolist())
        except Exception:
            # Table doesn't exist yet
            return set()
    
    def record_migration(self, migration: Migration, conn) -> None:
        """Record a migration as applied."""
        info = migration.get_info()
        conn.execute(
            text("""
                INSERT INTO schema_migrations (version, name, description)
                VALUES (:version, :name, :description)
                ON CONFLICT (version) DO NOTHING
            """),
            {
                "version": info.version,
                "name": info.name,
                "description": info.description
            }
        )
    
    def remove_migration_record(self, migration: Migration, conn) -> None:
        """Remove a migration record (for rollback)."""
        conn.execute(
            text("DELETE FROM schema_migrations WHERE version = :version"),
            {"version": migration.version}
        )
    
    def run_migrations(self, target_version: Optional[str] = None) -> Tuple[int, int]:
        """
        Run all pending migrations up to target version.
        
        Args:
            target_version: Stop at this version (None = run all)
            
        Returns:
            Tuple of (applied_count, skipped_count)
        """
        applied = 0
        skipped = 0
        
        applied_versions = self.get_applied_versions()
        self.logger.info(f"Found {len(applied_versions)} previously applied migrations")
        
        for migration_class in self.MIGRATIONS:
            migration = migration_class()
            
            if migration.version in applied_versions:
                self.logger.debug(f"Skipping {migration.version}: already applied")
                skipped += 1
                continue
            
            if target_version and migration.version > target_version:
                self.logger.info(f"Stopping at target version {target_version}")
                break
            
            self.logger.info(f"Applying migration {migration.version}: {migration.name}")
            
            try:
                with self.db.transaction() as conn:
                    success = migration.up(conn)
                    
                    if success:
                        # Record migration (skip for version 000 since table is just created)
                        if migration.version != "000":
                            self.record_migration(migration, conn)
                        applied += 1
                        self.logger.info(f"  ✓ Migration {migration.version} applied")
                    else:
                        self.logger.error(f"  ✗ Migration {migration.version} failed")
                        break
                        
            except Exception as e:
                self.logger.error(f"  ✗ Migration {migration.version} error: {e}")
                raise DatabaseError(f"Migration failed: {e}")
        
        return applied, skipped
    
    def rollback(self, target_version: str) -> int:
        """
        Rollback migrations to target version.
        
        Args:
            target_version: Rollback to this version (exclusive)
            
        Returns:
            Number of migrations rolled back
        """
        rolled_back = 0
        applied_versions = self.get_applied_versions()
        
        # Get migrations to rollback (in reverse order)
        to_rollback = [
            m for m in reversed(self.MIGRATIONS)
            if m().version in applied_versions and m().version > target_version
        ]
        
        for migration_class in to_rollback:
            migration = migration_class()
            
            self.logger.info(f"Rolling back migration {migration.version}: {migration.name}")
            
            try:
                with self.db.transaction() as conn:
                    success = migration.down(conn)
                    
                    if success:
                        self.remove_migration_record(migration, conn)
                        rolled_back += 1
                        self.logger.info(f"  ✓ Migration {migration.version} rolled back")
                    else:
                        self.logger.error(f"  ✗ Rollback {migration.version} failed")
                        break
                        
            except Exception as e:
                self.logger.error(f"  ✗ Rollback {migration.version} error: {e}")
                raise
        
        return rolled_back
    
    def status(self) -> List[MigrationInfo]:
        """
        Get status of all migrations.
        
        Returns:
            List of MigrationInfo with applied_at populated for applied migrations
        """
        applied = {}
        
        try:
            df = self.db.query_df(
                "SELECT version, applied_at FROM schema_migrations",
                {}
            )
            applied = dict(zip(df['version'], df['applied_at']))
        except Exception:
            pass
        
        status = []
        for migration_class in self.MIGRATIONS:
            migration = migration_class()
            info = migration.get_info()
            info.applied_at = applied.get(info.version)
            status.append(info)
        
        return status


# ============================================================================
# CLI ENTRY POINT
# ============================================================================

def main():
    """Main entry point for migrations."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Database migration management"
    )
    parser.add_argument(
        "command",
        choices=["migrate", "rollback", "status"],
        help="Migration command to run"
    )
    parser.add_argument(
        "--version", "-v",
        help="Target version for migrate/rollback"
    )
    
    args = parser.parse_args()
    
    # Set up logging
    logger = setup_logger("migrations", log_file="migrations.log")
    
    manager = MigrationManager()
    
    if args.command == "migrate":
        logger.info("Running migrations...")
        applied, skipped = manager.run_migrations(args.version)
        logger.info(f"Complete: {applied} applied, {skipped} skipped")
        
    elif args.command == "rollback":
        if not args.version:
            logger.error("--version required for rollback")
            return 1
        logger.info(f"Rolling back to version {args.version}...")
        rolled_back = manager.rollback(args.version)
        logger.info(f"Rolled back {rolled_back} migrations")
        
    elif args.command == "status":
        print("\nMigration Status:")
        print("-" * 60)
        for info in manager.status():
            status = "✓ Applied" if info.applied_at else "○ Pending"
            print(f"  [{info.version}] {info.name}: {status}")
            if info.applied_at:
                print(f"           Applied at: {info.applied_at}")
        print("-" * 60)
    
    return 0


if __name__ == "__main__":
    exit(main())
