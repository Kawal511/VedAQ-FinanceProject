"""
Database Module
===============
Centralized database connection and query management.
"""

import pandas as pd
from typing import Optional, List, Dict, Any, Union
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from .config import DatabaseConfig, DEFAULT_CONFIG
from .exceptions import DatabaseConnectionError
from .logger import setup_logger

logger = setup_logger(__name__)


class DatabaseManager:
    """
    Centralized database manager with connection pooling and helper methods.
    
    Usage:
        db = DatabaseManager()
        
        # Using context manager
        with db.connection() as conn:
            result = conn.execute(text("SELECT * FROM tickers"))
        
        # Using helper methods
        df = db.query_df("SELECT * FROM features WHERE symbol = :symbol", {'symbol': 'AAPL'})
        
        # Bulk insert
        db.insert_df(df, 'market_data_equity', if_exists='append')
    """
    
    _instance: Optional['DatabaseManager'] = None
    
    def __new__(cls, config: Optional[DatabaseConfig] = None):
        """Singleton pattern - only one database manager instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, config: Optional[DatabaseConfig] = None):
        """
        Initialize database manager with connection pool.
        
        Args:
            config: Database configuration. Uses DEFAULT_CONFIG if not provided.
        """
        if self._initialized:
            return
        
        self.config = config or DEFAULT_CONFIG.database
        self._engine: Optional[Engine] = None
        self._initialized = True
        
        logger.info(f"DatabaseManager initialized for {self.config.database}@{self.config.host}")
    
    @property
    def engine(self) -> Engine:
        """Get or create SQLAlchemy engine with connection pooling."""
        if self._engine is None:
            self._engine = create_engine(
                self.config.url,
                pool_size=self.config.pool_size,
                max_overflow=self.config.max_overflow,
                pool_timeout=self.config.pool_timeout,
                pool_recycle=self.config.pool_recycle,
            )
            logger.info("Database engine created with connection pooling")
        return self._engine
    
    def verify_connection(self) -> bool:
        """
        Verify database connection is working.
        
        Returns:
            True if connection successful, False otherwise.
        """
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("✓ Database connection verified")
            return True
        except SQLAlchemyError as e:
            logger.error(f"✗ Database connection failed: {e}")
            return False
    
    @contextmanager
    def connection(self):
        """
        Context manager for database connections.
        
        Yields:
            SQLAlchemy connection object.
            
        Example:
            with db.connection() as conn:
                result = conn.execute(text("SELECT * FROM tickers"))
        """
        conn = self.engine.connect()
        try:
            yield conn
            conn.commit()
        except SQLAlchemyError as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise DatabaseConnectionError(f"Database operation failed: {e}")
        finally:
            conn.close()
    
    @contextmanager
    def transaction(self):
        """
        Context manager for database transactions with automatic rollback on error.
        
        Yields:
            SQLAlchemy connection object in transaction.
        """
        with self.engine.begin() as conn:
            yield conn
    
    def execute(self, query: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """
        Execute a SQL query.
        
        Args:
            query: SQL query string (use :param for parameters).
            params: Dictionary of query parameters.
            
        Returns:
            Query result object.
        """
        with self.connection() as conn:
            result = conn.execute(text(query), params or {})
            return result
    
    def query_df(
        self, 
        query: str, 
        params: Optional[Dict[str, Any]] = None,
        parse_dates: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Execute a query and return results as a DataFrame.
        
        Args:
            query: SQL query string.
            params: Dictionary of query parameters.
            parse_dates: List of column names to parse as dates.
            
        Returns:
            Query results as pandas DataFrame.
        """
        # SQLAlchemy 2.0 compatible approach
        if params:
            # Convert :param style to %(param)s for pd.read_sql
            import re
            query_formatted = re.sub(r':(\w+)', r'%(\1)s', query)
            return pd.read_sql(query_formatted, self.engine, params=params, parse_dates=parse_dates)
        return pd.read_sql(query, self.engine, parse_dates=parse_dates)
    
    def insert_df(
        self, 
        df: pd.DataFrame, 
        table_name: str,
        if_exists: str = 'append',
        index: bool = False,
        chunksize: int = 1000
    ) -> int:
        """
        Insert a DataFrame into a database table.
        
        Args:
            df: DataFrame to insert.
            table_name: Target table name.
            if_exists: How to behave if table exists ('fail', 'replace', 'append').
            index: Whether to write DataFrame index as column.
            chunksize: Rows per batch insert.
            
        Returns:
            Number of rows inserted.
        """
        rows = len(df)
        df.to_sql(
            table_name,
            self.engine,
            if_exists=if_exists,
            index=index,
            chunksize=chunksize
        )
        logger.info(f"Inserted {rows:,} rows into {table_name}")
        return rows
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database."""
        query = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = :table_name
            )
        """
        with self.connection() as conn:
            result = conn.execute(text(query), {'table_name': table_name})
            return result.scalar()
    
    def column_exists(self, table_name: str, column_name: str) -> bool:
        """Check if a column exists in a table."""
        query = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = :table_name AND column_name = :column_name
            )
        """
        with self.connection() as conn:
            result = conn.execute(text(query), {
                'table_name': table_name, 
                'column_name': column_name
            })
            return result.scalar()
    
    def get_table_count(self, table_name: str) -> int:
        """Get row count for a table."""
        with self.connection() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            return result.scalar()
    
    def get_symbols(self, active_only: bool = True) -> List[str]:
        """Get list of all ticker symbols."""
        query = "SELECT symbol FROM tickers"
        if active_only:
            query += " WHERE is_active = TRUE"
        query += " ORDER BY symbol"
        
        with self.connection() as conn:
            result = conn.execute(text(query))
            return [row[0] for row in result.fetchall()]
    
    def truncate_table(self, table_name: str) -> None:
        """Truncate (empty) a table."""
        with self.transaction() as conn:
            conn.execute(text(f"TRUNCATE TABLE {table_name}"))
        logger.warning(f"Truncated table: {table_name}")
    
    def close(self) -> None:
        """Close all database connections."""
        if self._engine:
            self._engine.dispose()
            self._engine = None
            logger.info("Database connections closed")
    
    def __del__(self):
        """Cleanup on deletion."""
        self.close()


# Convenience function for quick database access
def get_db() -> DatabaseManager:
    """Get the singleton DatabaseManager instance."""
    return DatabaseManager()
