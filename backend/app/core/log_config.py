"""
Dynamic logging configuration management.
"""
import os
import logging
import logging.config
from pathlib import Path
from typing import Dict, Any, Optional

from ..utils.config import settings


def get_logging_config(
    log_level: str = "INFO",
    logs_dir: Optional[Path] = None,
    use_json_format: bool = False,
    enable_file_logging: bool = True,
    enable_debug_logging: bool = False
) -> Dict[str, Any]:
    """
    Generate logging configuration dictionary.
    
    Args:
        log_level: Base logging level
        logs_dir: Directory for log files
        use_json_format: Whether to use JSON formatting
        enable_file_logging: Whether to enable file logging
        enable_debug_logging: Whether to enable debug-level logging for specific modules
    
    Returns:
        Logging configuration dictionary
    """
    # Determine formatter based on format preference
    if use_json_format:
        formatter_config = {
            '()': 'app.core.logging.JSONFormatter'
        }
    else:
        formatter_config = {
            '()': 'app.core.logging.StandardFormatter'
        }
    
    # Base configuration
    config = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': formatter_config,
            'simple': {
                'format': '%(levelname)s - %(message)s'
            }
        },
        'filters': {
            'correlation_id': {
                '()': 'app.core.logging.CorrelationIdFilter',
            }
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'level': log_level,
                'formatter': 'standard',
                'filters': ['correlation_id'],
                'stream': 'ext://sys.stdout'
            }
        },
        'loggers': {
            # Root logger
            '': {
                'level': log_level,
                'handlers': ['console'],
                'propagate': False
            },
            # Application loggers
            'app': {
                'level': 'DEBUG' if enable_debug_logging else log_level,
                'handlers': ['console'],
                'propagate': False
            },
            # FastAPI/Uvicorn loggers
            'uvicorn': {
                'level': 'INFO',
                'handlers': ['console'],
                'propagate': False
            },
            'uvicorn.access': {
                'level': 'INFO',
                'handlers': ['console'],
                'propagate': False
            },
            'uvicorn.error': {
                'level': 'INFO',
                'handlers': ['console'],
                'propagate': False
            },
            # Database loggers
            'sqlalchemy.engine': {
                'level': 'WARNING',
                'handlers': ['console'],
                'propagate': False
            },
            'sqlalchemy.dialects': {
                'level': 'WARNING',
                'handlers': ['console'],
                'propagate': False
            },
            'sqlalchemy.pool': {
                'level': 'WARNING',
                'handlers': ['console'],
                'propagate': False
            },
            # Third-party loggers
            'httpx': {
                'level': 'WARNING',
                'handlers': ['console'],
                'propagate': False
            },
            'httpcore': {
                'level': 'WARNING',
                'handlers': ['console'],
                'propagate': False
            }
        }
    }
    
    # Add file handlers if enabled
    if enable_file_logging and logs_dir:
        # Ensure logs directory exists
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Application log file
        config['handlers']['app_file'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': log_level,
            'formatter': 'standard',
            'filters': ['correlation_id'],
            'filename': str(logs_dir / 'app.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'encoding': 'utf-8'
        }
        
        # Error log file (errors and above)
        config['handlers']['error_file'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'ERROR',
            'formatter': 'standard',
            'filters': ['correlation_id'],
            'filename': str(logs_dir / 'error.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 10,
            'encoding': 'utf-8'
        }
        
        # Access log file (for request/response logging)
        config['handlers']['access_file'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'INFO',
            'formatter': 'standard',
            'filters': ['correlation_id'],
            'filename': str(logs_dir / 'access.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'encoding': 'utf-8'
        }
        
        # Security log file
        config['handlers']['security_file'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'INFO',
            'formatter': 'standard',
            'filters': ['correlation_id'],
            'filename': str(logs_dir / 'security.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 10,
            'encoding': 'utf-8'
        }
        
        # Performance log file
        config['handlers']['performance_file'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'INFO',
            'formatter': 'standard',
            'filters': ['correlation_id'],
            'filename': str(logs_dir / 'performance.log'),
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'encoding': 'utf-8'
        }
        
        # Add file handlers to appropriate loggers
        config['loggers']['']['handlers'].extend(['app_file', 'error_file'])
        config['loggers']['app']['handlers'].extend(['app_file', 'error_file'])
        config['loggers']['uvicorn']['handlers'].append('access_file')
        config['loggers']['uvicorn.access']['handlers'].append('access_file')
        
        # Add specialized loggers for different log types
        config['loggers']['app.security'] = {
            'level': 'INFO',
            'handlers': ['console', 'security_file', 'error_file'],
            'propagate': False
        }
        
        config['loggers']['app.performance'] = {
            'level': 'INFO',
            'handlers': ['console', 'performance_file'],
            'propagate': False
        }
        
        config['loggers']['app.database'] = {
            'level': 'DEBUG' if enable_debug_logging else 'INFO',
            'handlers': ['console', 'app_file'],
            'propagate': False
        }
    
    # Enable SQL query logging in debug mode
    if enable_debug_logging:
        config['loggers']['sqlalchemy.engine']['level'] = 'INFO'
        config['loggers']['sqlalchemy.dialects']['level'] = 'DEBUG'
    
    return config


def configure_logging_from_env() -> None:
    """Configure logging based on environment variables."""
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    use_json_format = os.getenv('LOG_FORMAT', 'standard').lower() == 'json'
    enable_file_logging = os.getenv('ENABLE_FILE_LOGGING', 'true').lower() == 'true'
    enable_debug_logging = os.getenv('ENABLE_DEBUG_LOGGING', 'false').lower() == 'true'
    
    # Get logs directory from settings or environment
    logs_dir = None
    if hasattr(settings, 'LOGS_DIR'):
        logs_dir = settings.LOGS_DIR
    else:
        logs_dir_env = os.getenv('LOGS_DIR')
        if logs_dir_env:
            logs_dir = Path(logs_dir_env)
    
    # Generate and apply configuration
    config = get_logging_config(
        log_level=log_level,
        logs_dir=logs_dir,
        use_json_format=use_json_format,
        enable_file_logging=enable_file_logging,
        enable_debug_logging=enable_debug_logging
    )
    
    logging.config.dictConfig(config)


def update_log_level(logger_name: str, level: str) -> bool:
    """
    Dynamically update log level for a specific logger.
    
    Args:
        logger_name: Name of the logger to update
        level: New log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        True if successful, False otherwise
    """
    try:
        logger = logging.getLogger(logger_name)
        numeric_level = getattr(logging, level.upper(), None)
        if numeric_level is None:
            return False
        
        logger.setLevel(numeric_level)
        
        # Also update handlers if it's the root logger
        if logger_name == '' or logger_name == 'root':
            for handler in logger.handlers:
                handler.setLevel(numeric_level)
        
        return True
    except Exception:
        return False


def get_current_log_levels() -> Dict[str, str]:
    """
    Get current log levels for all configured loggers.
    
    Returns:
        Dictionary mapping logger names to their current log levels
    """
    levels = {}
    
    # Get all loggers
    loggers = [logging.getLogger(name) for name in logging.root.manager.loggerDict]
    loggers.append(logging.getLogger())  # Add root logger
    
    for logger in loggers:
        if logger.level != logging.NOTSET:
            levels[logger.name or 'root'] = logging.getLevelName(logger.level)
    
    return levels


def enable_sql_logging(enable: bool = True) -> None:
    """
    Enable or disable SQL query logging.
    
    Args:
        enable: Whether to enable SQL logging
    """
    sql_logger = logging.getLogger('sqlalchemy.engine')
    if enable:
        sql_logger.setLevel(logging.INFO)
    else:
        sql_logger.setLevel(logging.WARNING)


def create_logger_for_module(module_name: str, level: str = "INFO") -> logging.Logger:
    """
    Create a logger for a specific module with appropriate configuration.
    
    Args:
        module_name: Name of the module
        level: Log level for the logger
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(f"app.{module_name}")
    logger.setLevel(getattr(logging, level.upper()))
    return logger