import logging
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware
from .utils.config import settings, validate_startup_configuration, ConfigurationError
from .api.routes import api_router
from .db.session import engine, Base
from .core.logging import setup_logging, get_logger
from .core.middleware import (
    ErrorHandlingMiddleware,
    RequestLoggingMiddleware,
    SecurityHeadersMiddleware,
    create_error_response
)
from .core.exceptions import NSMException, NSMHTTPException
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

# Setup structured logging
setup_logging(
    log_level=settings.LOG_LEVEL,
    logs_dir=settings.LOGS_DIR,
    use_json_format=settings.LOG_FORMAT == "json",
    enable_file_logging=settings.ENABLE_FILE_LOGGING,
    enable_debug_logging=settings.DEBUG or settings.ENABLE_SQL_LOGGING
)
logger = get_logger(__name__)

# Initialize Sentry for error tracking
if settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        integrations=[
            FastApiIntegration(),
            SqlalchemyIntegration(),
        ],
        traces_sample_rate=0.1,
        environment=settings.ENVIRONMENT,
    )

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events."""
    # Startup: Validate configuration
    try:
        logger.info("Starting configuration validation...")
        if not validate_startup_configuration():
            raise ConfigurationError("Configuration validation failed")
        logger.info("Configuration validation completed successfully")
    except Exception as e:
        logger.error(f"Configuration validation error: {e}")
        if settings.ENVIRONMENT == "production":
            raise
        else:
            logger.warning("Continuing with potentially invalid configuration in development mode")
    
    # Startup: Create database tables
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise
    
    # Startup: Initialize services
    try:
        # Initialize WebSocket service
        from .services.websocket_service import websocket_service
        await websocket_service.initialize()
        logger.info("WebSocket service initialized")
        
        logger.info("Services initialized")
    except Exception as e:
        logger.error(f"Error initializing services: {e}")
        raise
    
    yield  # Application runs here
    
    # Shutdown: Clean up resources
    try:
        from .services.websocket_service import websocket_service
        await websocket_service.shutdown()
        logger.info("WebSocket service shutdown")
    except Exception as e:
        logger.error(f"Error shutting down WebSocket service: {e}")
    
    logger.info("Shutting down application...")

# Create FastAPI app with lifespan
app = FastAPI(
    title="Network Security Monitor API",
    description="REST API for Network Security Monitoring and Threat Detection System",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)

# Middleware (order matters - first added is outermost)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(ErrorHandlingMiddleware)
app.add_middleware(
    RequestLoggingMiddleware, 
    log_requests=settings.ENABLE_REQUEST_LOGGING, 
    log_responses=settings.ENABLE_REQUEST_LOGGING
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Accept",
        "Accept-Language",
        "Content-Language",
        "Content-Type",
        "Authorization",
        "X-Requested-With",
        "X-CSRFToken",
        "Cache-Control",
        "Pragma",
        "Expires"
    ],
    expose_headers=["Content-Range", "X-Content-Range"],
    max_age=86400,  # 24 hours
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY.get_secret_value(),
    session_cookie="nsm_session",
)

# Include API routes
app.include_router(api_router, prefix="/api/v1")

# Simple health check endpoint for load balancers
@app.get("/health")
async def health_check():
    """Simple health check endpoint for load balancers and monitoring."""
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat() + "Z"}

# Comprehensive health check endpoint
@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check that redirects to the comprehensive health API."""
    from .services.health_service import health_service
    try:
        health_status = await health_service.get_system_health()
        return health_status
    except Exception as e:
        logger.error(f"Detailed health check failed: {str(e)}")
        return {"status": "error", "message": str(e)}

# Configuration status endpoint
@app.get("/config/status")
async def configuration_status():
    """Get current configuration validation status."""
    from .utils.config import get_configuration_status
    try:
        config_status = get_configuration_status()
        return config_status
    except Exception as e:
        logger.error(f"Configuration status check failed: {str(e)}")
        return {"status": "error", "message": str(e)}

# Configuration validation endpoint
@app.get("/config/validate")
async def validate_configuration():
    """Validate current configuration and return detailed results."""
    from .utils.config import ConfigValidator, settings
    try:
        validation_results = ConfigValidator.validate_all(settings)
        return {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "validation_results": validation_results,
            "environment": settings.ENVIRONMENT,
            "debug_mode": settings.DEBUG
        }
    except Exception as e:
        logger.error(f"Configuration validation failed: {str(e)}")
        return {
            "status": "error", 
            "message": str(e),
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint that returns a welcome message."""
    return {
        "message": "Welcome to Network Security Monitor API",
        "version": "0.1.0",
        "environment": settings.ENVIRONMENT,
        "docs": "/api/docs"
    }

# Exception handlers for validation errors (handled by middleware but kept for compatibility)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle request validation errors with standardized response."""
    logger.error(f"Validation error: {exc.errors()}")
    return create_error_response(
        message="Request validation failed",
        error_code="VALIDATION_ERROR",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details={"validation_errors": exc.errors(), "body": exc.body}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
