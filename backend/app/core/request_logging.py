"""
Request and response logging utilities for debugging and monitoring.
"""
import json
import time
from typing import Any, Dict, Optional
from fastapi import Request, Response
from starlette.types import Message

from .logging import get_logger, get_correlation_id


logger = get_logger(__name__)


class RequestResponseLogger:
    """Utility class for detailed request/response logging."""
    
    def __init__(self, log_request_body: bool = False, log_response_body: bool = False):
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
    
    async def log_request_details(self, request: Request) -> Dict[str, Any]:
        """Log detailed request information."""
        # Basic request info
        request_info = {
            "method": request.method,
            "url": str(request.url),
            "path": request.url.path,
            "query_params": dict(request.query_params),
            "headers": dict(request.headers),
            "client": {
                "host": request.client.host if request.client else None,
                "port": request.client.port if request.client else None
            },
            "correlation_id": get_correlation_id()
        }
        
        # Log request body if enabled and present
        if self.log_request_body and request.method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                if body:
                    # Try to parse as JSON for better formatting
                    try:
                        request_info["body"] = json.loads(body.decode())
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        request_info["body"] = body.decode(errors='replace')[:1000]  # Limit size
            except Exception as e:
                request_info["body_error"] = str(e)
        
        logger.debug("Request details", extra={"request_details": request_info})
        return request_info
    
    def log_response_details(
        self, 
        response: Response, 
        process_time: float,
        response_body: Optional[bytes] = None
    ) -> Dict[str, Any]:
        """Log detailed response information."""
        response_info = {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "process_time": process_time,
            "correlation_id": get_correlation_id()
        }
        
        # Log response body if enabled
        if self.log_response_body and response_body:
            try:
                # Try to parse as JSON for better formatting
                try:
                    response_info["body"] = json.loads(response_body.decode())
                except (json.JSONDecodeError, UnicodeDecodeError):
                    response_info["body"] = response_body.decode(errors='replace')[:1000]  # Limit size
            except Exception as e:
                response_info["body_error"] = str(e)
        
        logger.debug("Response details", extra={"response_details": response_info})
        return response_info


class DatabaseQueryLogger:
    """Logger for database queries and operations."""
    
    @staticmethod
    def log_query(query: str, params: Optional[Dict[str, Any]] = None, execution_time: Optional[float] = None):
        """Log database query execution."""
        log_data = {
            "query": query,
            "correlation_id": get_correlation_id()
        }
        
        if params:
            log_data["params"] = params
        
        if execution_time is not None:
            log_data["execution_time"] = execution_time
        
        logger.debug("Database query executed", extra=log_data)
    
    @staticmethod
    def log_query_error(query: str, error: Exception, params: Optional[Dict[str, Any]] = None):
        """Log database query errors."""
        log_data = {
            "query": query,
            "error": str(error),
            "error_type": type(error).__name__,
            "correlation_id": get_correlation_id()
        }
        
        if params:
            log_data["params"] = params
        
        logger.error("Database query failed", extra=log_data, exc_info=True)


class APICallLogger:
    """Logger for external API calls."""
    
    @staticmethod
    def log_api_call(
        url: str, 
        method: str, 
        status_code: Optional[int] = None,
        response_time: Optional[float] = None,
        error: Optional[Exception] = None
    ):
        """Log external API call."""
        log_data = {
            "api_url": url,
            "method": method,
            "correlation_id": get_correlation_id()
        }
        
        if status_code is not None:
            log_data["status_code"] = status_code
        
        if response_time is not None:
            log_data["response_time"] = response_time
        
        if error:
            log_data["error"] = str(error)
            log_data["error_type"] = type(error).__name__
            logger.error("External API call failed", extra=log_data, exc_info=True)
        else:
            logger.info("External API call completed", extra=log_data)


class SecurityLogger:
    """Logger for security-related events."""
    
    @staticmethod
    def log_authentication_attempt(
        username: Optional[str] = None,
        success: bool = False,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        failure_reason: Optional[str] = None
    ):
        """Log authentication attempts."""
        log_data = {
            "event_type": "authentication_attempt",
            "username": username,
            "success": success,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "correlation_id": get_correlation_id()
        }
        
        if failure_reason:
            log_data["failure_reason"] = failure_reason
        
        if success:
            logger.info("Authentication successful", extra=log_data)
        else:
            logger.warning("Authentication failed", extra=log_data)
    
    @staticmethod
    def log_authorization_failure(
        username: Optional[str] = None,
        resource: Optional[str] = None,
        action: Optional[str] = None,
        ip_address: Optional[str] = None
    ):
        """Log authorization failures."""
        log_data = {
            "event_type": "authorization_failure",
            "username": username,
            "resource": resource,
            "action": action,
            "ip_address": ip_address,
            "correlation_id": get_correlation_id()
        }
        
        logger.warning("Authorization failed", extra=log_data)
    
    @staticmethod
    def log_suspicious_activity(
        activity_type: str,
        description: str,
        ip_address: Optional[str] = None,
        username: Optional[str] = None,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Log suspicious security activities."""
        log_data = {
            "event_type": "suspicious_activity",
            "activity_type": activity_type,
            "description": description,
            "ip_address": ip_address,
            "username": username,
            "correlation_id": get_correlation_id()
        }
        
        if additional_data:
            log_data.update(additional_data)
        
        logger.warning("Suspicious activity detected", extra=log_data)


class PerformanceLogger:
    """Logger for performance monitoring."""
    
    @staticmethod
    def log_slow_operation(
        operation_name: str,
        execution_time: float,
        threshold: float = 1.0,
        additional_data: Optional[Dict[str, Any]] = None
    ):
        """Log slow operations that exceed threshold."""
        if execution_time > threshold:
            log_data = {
                "event_type": "slow_operation",
                "operation_name": operation_name,
                "execution_time": execution_time,
                "threshold": threshold,
                "correlation_id": get_correlation_id()
            }
            
            if additional_data:
                log_data.update(additional_data)
            
            logger.warning("Slow operation detected", extra=log_data)
    
    @staticmethod
    def log_resource_usage(
        resource_type: str,
        usage_value: float,
        max_value: Optional[float] = None,
        unit: str = "count"
    ):
        """Log resource usage metrics."""
        log_data = {
            "event_type": "resource_usage",
            "resource_type": resource_type,
            "usage_value": usage_value,
            "unit": unit,
            "correlation_id": get_correlation_id()
        }
        
        if max_value is not None:
            log_data["max_value"] = max_value
            log_data["usage_percentage"] = (usage_value / max_value) * 100
        
        logger.info("Resource usage logged", extra=log_data)