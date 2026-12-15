from sqlalchemy import create_engine, text, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.exc import SQLAlchemyError, DisconnectionError, OperationalError
from sqlalchemy.pool import QueuePool
from contextlib import asynccontextmanager, contextmanager
from ..utils.config import settings
import logging
import time
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Database connection retry configuration
MAX_RETRY_ATTEMPTS = 5
INITIAL_RETRY_DELAY = 1.0  # seconds
MAX_RETRY_DELAY = 30.0  # seconds
BACKOFF_MULTIPLIER = 2.0

class DatabaseConnectionManager:
    """Manages database connections with retry logic and health monitoring."""
    
    def __init__(self):
        self.connection_attempts = 0
        self.last_connection_error = None
        self.last_successful_connection = None
        self.health_check_cache = {}
        self.health_check_cache_ttl = 30  # seconds
    
    def get_retry_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay."""
        delay = INITIAL_RETRY_DELAY * (BACKOFF_MULTIPLIER ** attempt)
        return min(delay, MAX_RETRY_DELAY)
    
    def log_connection_attempt(self, attempt: int, error: Optional[Exception] = None):
        """Log connection attempts for monitoring."""
        self.connection_attempts += 1
        if error:
            self.last_connection_error = {
                'error': str(error),
                'timestamp': datetime.utcnow(),
                'attempt': attempt
            }
            logger.warning(f"Database connection attempt {attempt} failed: {error}")
        else:
            self.last_successful_connection = datetime.utcnow()
            logger.info(f"Database connection established successfully on attempt {attempt}")

# Global connection manager instance
connection_manager = DatabaseConnectionManager()

# Enhanced database engine with proper connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    # Connection pool settings
    poolclass=QueuePool,
    pool_size=20,                    # Number of connections to maintain
    max_overflow=30,                 # Additional connections beyond pool_size
    pool_pre_ping=True,              # Validate connections before use
    pool_recycle=3600,               # Recycle connections after 1 hour
    pool_timeout=30,                 # Timeout when getting connection from pool
    
    # Connection settings
    connect_args={
        "connect_timeout": 10,       # Connection timeout in seconds
        "application_name": "nsm_backend",
        "options": "-c statement_timeout=30000"  # 30 second statement timeout
    },
    
    # Engine settings
    echo=settings.DEBUG,             # Log SQL queries in debug mode
    echo_pool=settings.DEBUG,        # Log pool events in debug mode
    future=True,                     # Use SQLAlchemy 2.0 style
)

# Enhanced async database engine
async_engine = create_async_engine(
    str(settings.DATABASE_URL).replace("postgresql://", "postgresql+asyncpg://"),
    # Connection pool settings
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_timeout=30,
    
    # Connection settings
    connect_args={
        "command_timeout": 30,
        "server_settings": {
            "application_name": "nsm_backend_async",
            "statement_timeout": "30000"
        }
    },
    
    # Engine settings
    echo=settings.DEBUG,
    future=True,
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

# Base class for models
from ..models import Base

def get_db():
    """
    Dependency function that yields database sessions with retry logic.
    
    Usage in FastAPI route:
    ```text
    from fastapi import Depends
    from .db.session import get_db
    
    @app.get("/items/")
    def read_items(db = Depends(get_db)):
        # Use the db session
        items = db.query(Item).all()
        return items
    ```
    """
    db = None
    attempt = 0
    
    while attempt < MAX_RETRY_ATTEMPTS:
        try:
            db = SessionLocal()
            # Test the connection
            db.execute(text("SELECT 1"))
            connection_manager.log_connection_attempt(attempt + 1)
            break
        except (OperationalError, DisconnectionError) as e:
            attempt += 1
            connection_manager.log_connection_attempt(attempt, e)
            
            if db:
                db.close()
                db = None
            
            if attempt >= MAX_RETRY_ATTEMPTS:
                logger.error(f"Failed to establish database connection after {MAX_RETRY_ATTEMPTS} attempts")
                raise SQLAlchemyError(f"Database connection failed after {MAX_RETRY_ATTEMPTS} attempts: {e}")
            
            # Wait before retrying
            delay = connection_manager.get_retry_delay(attempt - 1)
            logger.info(f"Retrying database connection in {delay} seconds...")
            time.sleep(delay)
        except Exception as e:
            if db:
                db.close()
            logger.error(f"Unexpected database error during connection: {e}")
            raise
            
    try:
        yield db
    finally:
        if db:
            db.close()


@contextmanager
def get_db_context():
    """
    Synchronous context manager for service-level DB access.
    Ensures sessions are properly closed and returned to the pool after use.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


def prune_old_records(days_to_keep: int = 30) -> Dict[str, int]:
    """
    Prune network logs and alerts older than specified days to prevent database bloating over time.
    Returns the count of deleted records.
    """
    cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
    deleted_counts = {"network_logs": 0, "alerts": 0}
    
    with get_db_context() as db:
        try:
            # Delete old network logs
            logs_result = db.execute(
                text("DELETE FROM network_logs WHERE timestamp < :cutoff"),
                {"cutoff": cutoff_date}
            )
            deleted_counts["network_logs"] = logs_result.rowcount
            
            # Delete old resolved/ignored alerts
            alerts_result = db.execute(
                text("DELETE FROM alerts WHERE created_at < :cutoff AND status IN ('resolved', 'false_positive', 'ignored')"),
                {"cutoff": cutoff_date}
            )
            deleted_counts["alerts"] = alerts_result.rowcount
            
            db.commit()
            logger.info(f"Successfully pruned old database records: {deleted_counts}")
        except Exception as e:
            db.rollback()
            logger.error(f"Error pruning old database records: {e}")
            
    return deleted_counts


@asynccontextmanager
async def get_db_session():
    """
    Async context manager for database sessions with retry logic.
    Used for health checks and other async operations.
    """
    session = None
    attempt = 0
    
    while attempt < MAX_RETRY_ATTEMPTS:
        try:
            session = AsyncSessionLocal()
            # Test the connection
            await session.execute(text("SELECT 1"))
            connection_manager.log_connection_attempt(attempt + 1)
            yield session
            return
        except (OperationalError, DisconnectionError) as e:
            attempt += 1
            connection_manager.log_connection_attempt(attempt, e)
            
            if session:
                await session.close()
                session = None
            
            if attempt >= MAX_RETRY_ATTEMPTS:
                logger.error(f"Failed to establish async database connection after {MAX_RETRY_ATTEMPTS} attempts")
                raise SQLAlchemyError(f"Async database connection failed after {MAX_RETRY_ATTEMPTS} attempts: {e}")
            
            # Wait before retrying
            delay = connection_manager.get_retry_delay(attempt - 1)
            logger.info(f"Retrying async database connection in {delay} seconds...")
            await asyncio.sleep(delay)
        except Exception as e:
            if session:
                await session.close()
            logger.error(f"Unexpected async database error: {e}")
            raise
        finally:
            if session:
                await session.close()


async def check_database_health() -> Dict[str, Any]:
    """
    Comprehensive database health check.
    Returns detailed health information including connection status, performance metrics, and pool status.
    """
    health_info = {
        'status': 'unknown',
        'timestamp': datetime.utcnow().isoformat(),
        'connection_pool': {},
        'performance': {},
        'errors': [],
        'warnings': []
    }
    
    try:
        # Check if we have cached health info that's still valid
        cache_key = 'db_health'
        if cache_key in connection_manager.health_check_cache:
            cached_info = connection_manager.health_check_cache[cache_key]
            if (datetime.utcnow() - cached_info['cached_at']).seconds < connection_manager.health_check_cache_ttl:
                return cached_info['data']
        
        start_time = time.time()
        
        # Test async connection
        async with get_db_session() as session:
            # Basic connectivity test
            result = await session.execute(text("SELECT 1 as test"))
            test_value = result.scalar()
            
            if test_value != 1:
                health_info['errors'].append("Basic connectivity test failed")
                health_info['status'] = 'error'
                return health_info
            
            # Performance test - simple query timing
            perf_start = time.time()
            await session.execute(text("SELECT version()"))
            query_time = time.time() - perf_start
            
            # Database version and info
            version_result = await session.execute(text("SELECT version()"))
            db_version = version_result.scalar()
            
            # Connection count check
            conn_result = await session.execute(text("""
                SELECT count(*) as active_connections 
                FROM pg_stat_activity 
                WHERE state = 'active'
            """))
            active_connections = conn_result.scalar()
            
            # Database size check
            size_result = await session.execute(text(f"""
                SELECT pg_size_pretty(pg_database_size('{settings.POSTGRES_DB}')) as db_size
            """))
            db_size = size_result.scalar()
            
        # Connection pool information
        pool = engine.pool
        health_info['connection_pool'] = {
            'size': pool.size(),
            'checked_in': pool.checkedin(),
            'checked_out': pool.checkedout(),
            'overflow': pool.overflow(),
            'invalid': pool.invalid()
        }
        
        # Performance metrics
        total_time = time.time() - start_time
        health_info['performance'] = {
            'total_check_time_ms': round(total_time * 1000, 2),
            'query_time_ms': round(query_time * 1000, 2),
            'active_connections': active_connections,
            'database_size': db_size,
            'database_version': db_version
        }
        
        # Evaluate health status
        if query_time > 1.0:  # Query took more than 1 second
            health_info['warnings'].append(f"Slow query performance: {query_time:.2f}s")
        
        if active_connections > 80:  # High connection count
            health_info['warnings'].append(f"High active connection count: {active_connections}")
        
        if pool.overflow() > pool.size() * 0.8:  # High overflow usage
            health_info['warnings'].append("High connection pool overflow usage")
        
        # Set overall status
        if health_info['errors']:
            health_info['status'] = 'error'
        elif health_info['warnings']:
            health_info['status'] = 'warning'
        else:
            health_info['status'] = 'healthy'
        
        # Cache the result
        connection_manager.health_check_cache[cache_key] = {
            'data': health_info,
            'cached_at': datetime.utcnow()
        }
        
        return health_info
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        health_info['status'] = 'error'
        health_info['errors'].append(f"Health check failed: {str(e)}")
        return health_info


def check_database_connectivity() -> bool:
    """
    Simple synchronous database connectivity check.
    Returns True if database is accessible, False otherwise.
    """
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:
        logger.error(f"Database connectivity check failed: {e}")
        return False


async def wait_for_database(max_wait_time: int = 60) -> bool:
    """
    Wait for database to become available with exponential backoff.
    
    Args:
        max_wait_time: Maximum time to wait in seconds
        
    Returns:
        True if database becomes available, False if timeout
    """
    start_time = time.time()
    attempt = 0
    
    while time.time() - start_time < max_wait_time:
        try:
            async with get_db_session() as session:
                await session.execute(text("SELECT 1"))
                logger.info(f"Database became available after {time.time() - start_time:.2f} seconds")
                return True
        except Exception as e:
            attempt += 1
            elapsed = time.time() - start_time
            remaining = max_wait_time - elapsed
            
            if remaining <= 0:
                break
                
            delay = min(connection_manager.get_retry_delay(attempt - 1), remaining)
            logger.info(f"Waiting for database... (attempt {attempt}, {remaining:.1f}s remaining)")
            await asyncio.sleep(delay)
    
    logger.error(f"Database did not become available within {max_wait_time} seconds")
    return False


def get_connection_stats() -> Dict[str, Any]:
    """Get current connection pool statistics."""
    pool = engine.pool
    return {
        'pool_size': pool.size(),
        'checked_in': pool.checkedin(),
        'checked_out': pool.checkedout(),
        'overflow': pool.overflow(),
        'invalid': pool.invalid(),
        'connection_attempts': connection_manager.connection_attempts,
        'last_successful_connection': connection_manager.last_successful_connection.isoformat() if connection_manager.last_successful_connection else None,
        'last_connection_error': connection_manager.last_connection_error
    }


def init_db():
    """
    Initialize the database by creating all tables with retry logic.
    This should be called during application startup.
    """
    attempt = 0
    
    while attempt < MAX_RETRY_ATTEMPTS:
        try:
            # Import all models here to ensure they are registered with SQLAlchemy
            try:
                from ..models.network_log import NetworkLog
                from ..models.alert import Alert
            except ImportError:
                logger.warning("Some models not found, skipping import")
            
            # Test connection first
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            # Create all tables
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables created successfully")
            connection_manager.log_connection_attempt(attempt + 1)
            return
            
        except (OperationalError, DisconnectionError) as e:
            attempt += 1
            connection_manager.log_connection_attempt(attempt, e)
            
            if attempt >= MAX_RETRY_ATTEMPTS:
                logger.error(f"Failed to initialize database after {MAX_RETRY_ATTEMPTS} attempts")
                raise SQLAlchemyError(f"Database initialization failed after {MAX_RETRY_ATTEMPTS} attempts: {e}")
            
            delay = connection_manager.get_retry_delay(attempt - 1)
            logger.info(f"Retrying database initialization in {delay} seconds...")
            time.sleep(delay)
        except Exception as e:
            logger.error(f"Unexpected error during database initialization: {e}")
            raise


# Add connection event listeners for monitoring
@event.listens_for(engine, "connect")
def receive_connect(dbapi_connection, connection_record):
    """Log successful database connections."""
    logger.debug("Database connection established")


@event.listens_for(engine, "checkout")
def receive_checkout(dbapi_connection, connection_record, connection_proxy):
    """Log connection checkouts from pool."""
    logger.debug("Connection checked out from pool")


@event.listens_for(engine, "checkin")
def receive_checkin(dbapi_connection, connection_record):
    """Log connection checkins to pool."""
    logger.debug("Connection checked in to pool")
