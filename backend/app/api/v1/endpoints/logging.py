"""
API endpoints for logging configuration and management.
"""
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field

from ....core.log_config import (
    update_log_level,
    get_current_log_levels,
    enable_sql_logging
)
from ....core.logging import get_logger
from ....core.auth import get_current_admin_user


logger = get_logger(__name__)
router = APIRouter()


class LogLevelUpdate(BaseModel):
    """Request model for updating log levels."""
    logger_name: str = Field(..., description="Name of the logger to update")
    level: str = Field(..., pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$", description="New log level")


class LogLevelResponse(BaseModel):
    """Response model for log level operations."""
    success: bool
    message: str
    current_levels: Optional[Dict[str, str]] = None


class SQLLoggingToggle(BaseModel):
    """Request model for toggling SQL logging."""
    enabled: bool = Field(..., description="Whether to enable SQL logging")


@router.get("/levels", response_model=Dict[str, str])
async def get_log_levels(current_user: dict = Depends(get_current_admin_user)):
    """
    Get current log levels for all configured loggers.
    
    Returns:
        Dictionary mapping logger names to their current log levels
    """
    try:
        levels = get_current_log_levels()
        logger.info("Retrieved current log levels", extra={"log_levels": levels})
        return levels
    except Exception as e:
        logger.error(f"Failed to get log levels: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve log levels"
        )


@router.post("/levels", response_model=LogLevelResponse)
async def update_logger_level(request: LogLevelUpdate, current_user: dict = Depends(get_current_admin_user)):
    """
    Update the log level for a specific logger.
    
    Args:
        request: Log level update request
    
    Returns:
        Success status and current log levels
    """
    try:
        success = update_log_level(request.logger_name, request.level)
        
        if success:
            current_levels = get_current_log_levels()
            logger.info(
                f"Updated log level for {request.logger_name} to {request.level}",
                extra={
                    "logger_name": request.logger_name,
                    "new_level": request.level,
                    "current_levels": current_levels
                }
            )
            return LogLevelResponse(
                success=True,
                message=f"Successfully updated {request.logger_name} to {request.level}",
                current_levels=current_levels
            )
        else:
            logger.warning(
                f"Failed to update log level for {request.logger_name}",
                extra={
                    "logger_name": request.logger_name,
                    "requested_level": request.level
                }
            )
            return LogLevelResponse(
                success=False,
                message=f"Failed to update log level for {request.logger_name}"
            )
    
    except Exception as e:
        logger.error(f"Error updating log level: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update log level"
        )


@router.post("/sql-logging", response_model=LogLevelResponse)
async def toggle_sql_logging(request: SQLLoggingToggle, current_user: dict = Depends(get_current_admin_user)):
    """
    Enable or disable SQL query logging.
    
    Args:
        request: SQL logging toggle request
    
    Returns:
        Success status and message
    """
    try:
        enable_sql_logging(request.enabled)
        
        action = "enabled" if request.enabled else "disabled"
        logger.info(f"SQL logging {action}", extra={"sql_logging_enabled": request.enabled})
        
        return LogLevelResponse(
            success=True,
            message=f"SQL logging {action} successfully"
        )
    
    except Exception as e:
        logger.error(f"Error toggling SQL logging: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle SQL logging"
        )


@router.get("/config")
async def get_logging_config(current_user: dict = Depends(get_current_admin_user)):
    """
    Get current logging configuration information.
    
    Returns:
        Current logging configuration details
    """
    try:
        import logging
        
        config_info = {
            "root_level": logging.getLogger().level,
            "root_level_name": logging.getLevelName(logging.getLogger().level),
            "handlers": [],
            "loggers": get_current_log_levels()
        }
        
        # Get handler information
        for handler in logging.getLogger().handlers:
            handler_info = {
                "type": type(handler).__name__,
                "level": handler.level,
                "level_name": logging.getLevelName(handler.level)
            }
            
            # Add file information for file handlers
            if hasattr(handler, 'baseFilename'):
                handler_info["filename"] = handler.baseFilename
            
            config_info["handlers"].append(handler_info)
        
        logger.debug("Retrieved logging configuration", extra={"config_info": config_info})
        return config_info
    
    except Exception as e:
        logger.error(f"Failed to get logging configuration: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve logging configuration"
        )


@router.post("/test")
async def test_logging(current_user: dict = Depends(get_current_admin_user)):
    """
    Test logging at different levels for debugging purposes.
    
    Returns:
        Confirmation that test logs were generated
    """
    try:
        test_logger = get_logger("app.test")
        
        # Generate test logs at different levels
        test_logger.debug("This is a DEBUG level test message")
        test_logger.info("This is an INFO level test message")
        test_logger.warning("This is a WARNING level test message")
        test_logger.error("This is an ERROR level test message")
        
        # Test with extra data
        test_logger.info(
            "Test message with extra data",
            extra={
                "test_data": {"key": "value", "number": 42},
                "test_type": "logging_endpoint_test"
            }
        )
        
        return {
            "message": "Test logs generated successfully",
            "levels_tested": ["DEBUG", "INFO", "WARNING", "ERROR"],
            "timestamp": "2024-01-01T00:00:00Z"
        }
    
    except Exception as e:
        logger.error(f"Failed to generate test logs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate test logs"
        )