from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime
from enum import Enum


class ServiceStatus(str, Enum):
    """Service status enumeration."""
    UP = "up"
    DOWN = "down"
    STARTING = "starting"
    ERROR = "error"


class HealthStatus(str, Enum):
    """Overall health status enumeration."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class ServiceHealthCheck(BaseModel):
    """Individual service health check result."""
    status: ServiceStatus
    response_time: float
    last_check: datetime
    error_message: Optional[str] = None
    dependencies_met: bool = True
    details: Optional[Dict[str, str]] = None


class SystemHealthResponse(BaseModel):
    """System-wide health check response."""
    timestamp: datetime
    overall_status: HealthStatus
    services: Dict[str, ServiceHealthCheck]
    uptime: float
    version: str = "0.1.0"


class DatabaseHealthCheck(BaseModel):
    """Database-specific health check details."""
    connected: bool
    pool_size: int
    active_connections: int
    response_time: float
    last_migration: Optional[str] = None


class RedisHealthCheck(BaseModel):
    """Redis-specific health check details."""
    connected: bool
    memory_usage: Optional[str] = None
    response_time: float
    keyspace_info: Optional[Dict[str, str]] = None


class RabbitMQHealthCheck(BaseModel):
    """RabbitMQ-specific health check details."""
    connected: bool
    queue_count: int
    message_count: int
    response_time: float
    node_info: Optional[Dict[str, str]] = None