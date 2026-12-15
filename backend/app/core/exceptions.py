"""
Custom exception classes for the Network Security Monitor application.
"""
from typing import Any, Dict, Optional
from fastapi import HTTPException, status


class NSMException(Exception):
    """Base exception class for NSM application."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        super().__init__(self.message)


class DatabaseConnectionError(NSMException):
    """Raised when database connection fails."""
    pass


class RedisConnectionError(NSMException):
    """Raised when Redis connection fails."""
    pass


class RabbitMQConnectionError(NSMException):
    """Raised when RabbitMQ connection fails."""
    pass


class ConfigurationError(NSMException):
    """Raised when configuration validation fails."""
    pass


class NetworkMonitoringError(NSMException):
    """Raised when network monitoring operations fail."""
    pass


class ThreatDetectionError(NSMException):
    """Raised when threat detection operations fail."""
    pass


class ValidationError(NSMException):
    """Raised when data validation fails."""
    pass


class AuthenticationError(NSMException):
    """Raised when authentication fails."""
    pass


class AuthorizationError(NSMException):
    """Raised when authorization fails."""
    pass


class RateLimitExceededError(NSMException):
    """Raised when rate limit is exceeded."""
    pass


class ServiceUnavailableError(NSMException):
    """Raised when a required service is unavailable."""
    pass


class NSMHTTPException(HTTPException):
    """Custom HTTP exception with additional context."""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: Optional[str] = None,
        correlation_id: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None
    ):
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.error_code = error_code
        self.correlation_id = correlation_id


# HTTP Exception mappings
EXCEPTION_STATUS_MAPPING = {
    DatabaseConnectionError: status.HTTP_503_SERVICE_UNAVAILABLE,
    RedisConnectionError: status.HTTP_503_SERVICE_UNAVAILABLE,
    RabbitMQConnectionError: status.HTTP_503_SERVICE_UNAVAILABLE,
    ConfigurationError: status.HTTP_500_INTERNAL_SERVER_ERROR,
    NetworkMonitoringError: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ThreatDetectionError: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ValidationError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    AuthenticationError: status.HTTP_401_UNAUTHORIZED,
    AuthorizationError: status.HTTP_403_FORBIDDEN,
    RateLimitExceededError: status.HTTP_429_TOO_MANY_REQUESTS,
    ServiceUnavailableError: status.HTTP_503_SERVICE_UNAVAILABLE,
}