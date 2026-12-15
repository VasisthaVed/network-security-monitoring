"""
Middleware for error handling, logging, and request processing.
"""
import time
import traceback
from typing import Callable, Dict, Any, Optional
from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from .logging import (
    get_logger, 
    set_correlation_id, 
    generate_correlation_id, 
    get_correlation_id
)
from .exceptions import (
    NSMException, 
    NSMHTTPException, 
    EXCEPTION_STATUS_MAPPING
)


logger = get_logger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for centralized error handling and response standardization.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and handle any exceptions."""
        correlation_id = get_correlation_id()
        
        try:
            response = await call_next(request)
            return response
            
        except NSMHTTPException as exc:
            # Handle custom HTTP exceptions
            return await self._handle_nsm_http_exception(exc, correlation_id)
            
        except NSMException as exc:
            # Handle custom application exceptions
            return await self._handle_nsm_exception(exc, correlation_id)
            
        except HTTPException as exc:
            # Handle FastAPI HTTP exceptions
            return await self._handle_http_exception(exc, correlation_id)
            
        except Exception as exc:
            # Handle unexpected exceptions
            return await self._handle_unexpected_exception(exc, correlation_id, request)
    
    async def _handle_nsm_http_exception(
        self, 
        exc: NSMHTTPException, 
        correlation_id: Optional[str]
    ) -> JSONResponse:
        """Handle NSM HTTP exceptions."""
        logger.error(
            f"NSM HTTP Exception: {exc.detail}",
            extra={
                "error_code": exc.error_code,
                "status_code": exc.status_code,
                "correlation_id": correlation_id
            }
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "message": exc.detail,
                    "error_code": exc.error_code,
                    "correlation_id": correlation_id,
                    "timestamp": time.time()
                }
            },
            headers=exc.headers
        )
    
    async def _handle_nsm_exception(
        self, 
        exc: NSMException, 
        correlation_id: Optional[str]
    ) -> JSONResponse:
        """Handle NSM application exceptions."""
        status_code = EXCEPTION_STATUS_MAPPING.get(
            type(exc), 
            status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        
        logger.error(
            f"NSM Exception: {exc.message}",
            extra={
                "error_code": exc.error_code,
                "details": exc.details,
                "status_code": status_code,
                "correlation_id": correlation_id
            }
        )
        
        return JSONResponse(
            status_code=status_code,
            content={
                "error": {
                    "message": exc.message,
                    "error_code": exc.error_code,
                    "details": exc.details,
                    "correlation_id": correlation_id,
                    "timestamp": time.time()
                }
            }
        )
    
    async def _handle_http_exception(
        self, 
        exc: HTTPException, 
        correlation_id: Optional[str]
    ) -> JSONResponse:
        """Handle FastAPI HTTP exceptions."""
        logger.warning(
            f"HTTP Exception: {exc.detail}",
            extra={
                "status_code": exc.status_code,
                "correlation_id": correlation_id
            }
        )
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "message": exc.detail,
                    "error_code": "HTTP_EXCEPTION",
                    "correlation_id": correlation_id,
                    "timestamp": time.time()
                }
            },
            headers=exc.headers
        )
    
    async def _handle_unexpected_exception(
        self, 
        exc: Exception, 
        correlation_id: Optional[str],
        request: Request
    ) -> JSONResponse:
        """Handle unexpected exceptions."""
        error_details = {
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
            "request_method": request.method,
            "request_url": str(request.url),
            "correlation_id": correlation_id
        }
        
        logger.error(
            f"Unexpected exception: {str(exc)}",
            exc_info=True,
            extra=error_details
        )
        
        # Don't expose internal error details in production
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "message": "Internal server error",
                    "error_code": "INTERNAL_SERVER_ERROR",
                    "correlation_id": correlation_id,
                    "timestamp": time.time()
                }
            }
        )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for request/response logging with correlation IDs.
    """
    
    def __init__(self, app: ASGIApp, log_requests: bool = True, log_responses: bool = True):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request with logging."""
        # Generate or extract correlation ID
        correlation_id = request.headers.get("X-Correlation-ID")
        if not correlation_id:
            correlation_id = generate_correlation_id()
        
        # Set correlation ID in context
        set_correlation_id(correlation_id)
        
        # Start timing
        start_time = time.time()
        
        # Log request
        if self.log_requests:
            await self._log_request(request, correlation_id)
        
        # Process request
        response = await call_next(request)
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Add correlation ID to response headers
        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Process-Time"] = str(process_time)
        
        # Log response
        if self.log_responses:
            await self._log_response(response, process_time, correlation_id)
        
        return response
    
    async def _log_request(self, request: Request, correlation_id: str) -> None:
        """Log incoming request details."""
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        
        # Get user agent
        user_agent = request.headers.get("user-agent", "unknown")
        
        logger.info(
            f"Request: {request.method} {request.url.path}",
            extra={
                "request_method": request.method,
                "request_path": request.url.path,
                "request_query": str(request.query_params),
                "client_ip": client_ip,
                "user_agent": user_agent,
                "correlation_id": correlation_id,
                "request_size": request.headers.get("content-length", "0")
            }
        )
    
    async def _log_response(
        self, 
        response: Response, 
        process_time: float, 
        correlation_id: str
    ) -> None:
        """Log response details."""
        logger.info(
            f"Response: {response.status_code} - {process_time:.3f}s",
            extra={
                "response_status": response.status_code,
                "process_time": process_time,
                "correlation_id": correlation_id,
                "response_size": response.headers.get("content-length", "0")
            }
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to responses.
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": "default-src 'self'",
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)
        
        # Add security headers
        for header, value in self.security_headers.items():
            response.headers[header] = value
        
        return response


def create_error_response(
    message: str,
    error_code: str = "UNKNOWN_ERROR",
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
    details: Optional[Dict[str, Any]] = None,
    correlation_id: Optional[str] = None
) -> JSONResponse:
    """
    Create a standardized error response.
    
    Args:
        message: Error message
        error_code: Error code identifier
        status_code: HTTP status code
        details: Additional error details
        correlation_id: Request correlation ID
    
    Returns:
        JSONResponse with standardized error format
    """
    if correlation_id is None:
        correlation_id = get_correlation_id()
    
    content = {
        "error": {
            "message": message,
            "error_code": error_code,
            "correlation_id": correlation_id,
            "timestamp": time.time()
        }
    }
    
    if details:
        content["error"]["details"] = details
    
    return JSONResponse(
        status_code=status_code,
        content=content
    )