"""
Pytest configuration and fixtures for backend integration tests.
"""
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer
import redis.asyncio as redis
import os
import tempfile
from pathlib import Path

# Import app components
from app.main import app
from app.db.session import Base, get_db
from app.utils.config import settings


class TestSettings:
    """Test-specific settings that override production settings."""
    
    def __init__(self, postgres_url: str, redis_url: str):
        self.DATABASE_URL = postgres_url
        self.REDIS_URL = redis_url
        self.ENVIRONMENT = "test"
        self.DEBUG = True
        self.LOG_LEVEL = "DEBUG"
        self.ENABLE_REQUEST_LOGGING = False
        self.ENABLE_FILE_LOGGING = False
        self.SECRET_KEY = "test-secret-key-for-testing-only"
        self.CORS_ORIGINS = ["http://localhost:3000", "http://testserver"]


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container():
    """Start a PostgreSQL container for testing."""
    with PostgresContainer("postgres:15") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def redis_container():
    """Start a Redis container for testing."""
    with RedisContainer("redis:7") as redis_container:
        yield redis_container


@pytest.fixture(scope="session")
def test_settings(postgres_container, redis_container):
    """Create test settings with container URLs."""
    postgres_url = postgres_container.get_connection_url()
    redis_url = f"redis://{redis_container.get_container_host_ip()}:{redis_container.get_exposed_port(6379)}"
    return TestSettings(postgres_url, redis_url)


@pytest.fixture(scope="session")
def test_engine(test_settings):
    """Create test database engine."""
    engine = create_engine(
        test_settings.DATABASE_URL,
        pool_pre_ping=True,
        echo=False  # Set to True for SQL debugging
    )
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def test_async_engine(test_settings):
    """Create test async database engine."""
    async_url = test_settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(
        async_url,
        pool_pre_ping=True,
        echo=False
    )
    yield engine
    # Note: async engine cleanup happens automatically


@pytest.fixture(scope="session")
async def setup_database(test_engine):
    """Set up test database schema."""
    # Create all tables
    Base.metadata.create_all(bind=test_engine)
    yield
    # Cleanup is handled by container teardown


@pytest.fixture
def db_session(test_engine, setup_database):
    """Create a database session for testing."""
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
async def async_db_session(test_async_engine, setup_database):
    """Create an async database session for testing."""
    AsyncTestSessionLocal = async_sessionmaker(
        test_async_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with AsyncTestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest.fixture
async def redis_client(test_settings):
    """Create a Redis client for testing."""
    client = redis.from_url(test_settings.REDIS_URL)
    try:
        # Test connection
        await client.ping()
        yield client
    finally:
        await client.close()


@pytest.fixture
async def test_client(test_settings, db_session):
    """Create a test client with dependency overrides."""
    
    # Override database dependency
    def override_get_db():
        try:
            yield db_session
        finally:
            pass  # Session cleanup handled by fixture
    
    app.dependency_overrides[get_db] = override_get_db
    
    # Override settings
    original_settings = settings
    for key, value in test_settings.__dict__.items():
        setattr(settings, key, value)
    
    async with AsyncClient(app=app, base_url="http://testserver") as client:
        yield client
    
    # Restore original settings and dependencies
    app.dependency_overrides.clear()
    for key, value in original_settings.__dict__.items():
        setattr(settings, key, value)


@pytest.fixture
def sample_network_log_data():
    """Sample network log data for testing."""
    return {
        "protocol": "TCP",
        "src_ip": "192.168.1.100",
        "src_port": 12345,
        "dst_ip": "10.0.0.1",
        "dst_port": 80,
        "packet_size": 1024,
        "flags": "SYN",
        "ttl": 64,
        "flow_id": "test-flow-123",
        "is_malicious": False,
        "threat_score": 0.1
    }


@pytest.fixture
def sample_alert_data():
    """Sample alert data for testing."""
    return {
        "title": "Test Security Alert",
        "description": "This is a test alert for integration testing",
        "alert_type": "test_alert",
        "severity": "medium",
        "source_ip": "192.168.1.100",
        "destination_ip": "10.0.0.1",
        "confidence": 75
    }


@pytest.fixture
async def websocket_test_client(test_client):
    """Create a WebSocket test client."""
    # This will be used for WebSocket testing
    # Implementation depends on the WebSocket framework being used
    yield test_client


# Utility functions for tests
def create_test_user_data():
    """Create test user data."""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "is_active": True
    }


def assert_response_structure(response_data: dict, expected_keys: list):
    """Assert that response contains expected keys."""
    for key in expected_keys:
        assert key in response_data, f"Expected key '{key}' not found in response"


def assert_database_record_exists(session, model_class, **filters):
    """Assert that a database record exists with given filters."""
    record = session.query(model_class).filter_by(**filters).first()
    assert record is not None, f"No {model_class.__name__} record found with filters: {filters}"
    return record


def assert_database_record_count(session, model_class, expected_count: int, **filters):
    """Assert the count of database records matching filters."""
    query = session.query(model_class)
    if filters:
        query = query.filter_by(**filters)
    actual_count = query.count()
    assert actual_count == expected_count, f"Expected {expected_count} {model_class.__name__} records, found {actual_count}"


# Markers for different test categories
pytest.mark.integration = pytest.mark.integration
pytest.mark.database = pytest.mark.database
pytest.mark.api = pytest.mark.api
pytest.mark.websocket = pytest.mark.websocket
pytest.mark.slow = pytest.mark.slow