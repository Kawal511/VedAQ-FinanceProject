"""
Logger Module
=============
Standardized logging setup for the trading system.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


# Default log directory
LOG_DIR = Path(__file__).parent.parent.parent / 'logs'


def setup_logger(
    name: str,
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    console: bool = True
) -> logging.Logger:
    """
    Setup a standardized logger with console and optional file output.
    
    Args:
        name: Logger name (usually __name__).
        level: Logging level (default: INFO).
        log_file: Optional log file name. If None, only console logging.
        console: Whether to log to console (default: True).
        
    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        LOG_DIR.mkdir(exist_ok=True)
        file_path = LOG_DIR / log_file
        file_handler = logging.FileHandler(file_path, mode='a', encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_run_logger(script_name: str) -> logging.Logger:
    """
    Get a logger configured for a specific script run with timestamped log file.
    
    Args:
        script_name: Name of the script (without .py extension).
        
    Returns:
        Configured logger with timestamped log file.
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = f"{script_name}_{timestamp}.log"
    return setup_logger(script_name, log_file=log_file)


class LoggerMixin:
    """
    Mixin class to add logging capability to any class.
    
    Usage:
        class MyClass(LoggerMixin):
            def my_method(self):
                self.logger.info("Hello from my method")
    """
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class."""
        if not hasattr(self, '_logger'):
            self._logger = setup_logger(self.__class__.__name__)
        return self._logger
