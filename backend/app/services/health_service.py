import asyncio
import time
import logging
from datetime import datetime
from typing import Dict, Optional
import psutil
import redis
import pika
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.session import get_db_session
from ..utils.config import settings
from ..schemas.health import (
    ServiceHealthCheck, 
    SystemHealthResponse, 
    ServiceStatus, 
    HealthStatus,
    DatabaseHealthCheck,
    RedisHealthCheck,
    RabbitMQHealthCheck
)

logger = logging.getLogger(__name__)


class HealthService:
    """Service for performing health checks on system components."""
    
    def __init__(self):
        self.start_time = time.time()
    
    async def check_database_health(self) -> ServiceHealthCheck:
        """Check database connectivity and performance."""
        start_time = time.time()
        
        try:
            async with get_db_session() as session:
                # Test basic connectivity
                result = await session.execute(text("SELECT 1"))
                result.fetchone()
                
                # Get connection pool info
                pool = session.get_bind().pool
                pool_size = pool.size()
                checked_out = pool.checkedout()
                
                response_time = time.time() - start_time
                
                details = {
                    "pool_size": str(pool_size),
                    "active_connections": str(checked_out),
                    "database_name": settings.POSTGRES_DB
                }
                
                return ServiceHealthCheck(
                    status=ServiceStatus.UP,
                    response_time=response_time,
                    last_check=datetime.utcnow(),
                    dependencies_met=True,
                    details=details
                )
                
        except Exception as e:
            response_time = time.time() - start_time
            logger.error(f"Database health check failed: {str(e)}")
            
            return ServiceHealthCheck(
                status=ServiceStatus.DOWN,
                response_time=response_time,
                last_check=datetime.utcnow(),
                error_message=str(e),
                dependencies_met=False
            )
    
    async def check_redis_health(self) -> ServiceHealthCheck:
        """Check Redis connectivity and performance."""
        start_time = time.time()
        
        try:
            # Create Redis connection
            redis_client = redis.Redis.from_url(settings.REDIS_URL)
            
            # Test connectivity with ping
            await asyncio.get_event_loop().run_in_executor(
                None, redis_client.ping
            )
            
            # Get Redis info
            info = await asyncio.get_event_loop().run_in_executor(
                None, redis_client.info
            )
            
            response_time = time.time() - start_time
            
            details = {
                "memory_usage": info.get("used_memory_human", "unknown"),
                "connected_clients": str(info.get("connected_clients", 0)),
                "redis_version": info.get("redis_version", "unknown")
            }
            
            redis_client.close()
            
            return ServiceHealthCheck(
                status=ServiceStatus.UP,
                response_time=response_time,
                last_check=datetime.utcnow(),
                dependencies_met=True,
                details=details
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            logger.error(f"Redis health check failed: {str(e)}")
            
            return ServiceHealthCheck(
                status=ServiceStatus.DOWN,
                response_time=response_time,
                last_check=datetime.utcnow(),
                error_message=str(e),
                dependencies_met=False
            )
    
    async def check_rabbitmq_health(self) -> ServiceHealthCheck:
        """Check RabbitMQ connectivity and performance."""
        start_time = time.time()
        
        try:
            # Create RabbitMQ connection
            connection = await asyncio.get_event_loop().run_in_executor(
                None, pika.BlockingConnection, pika.URLParameters(settings.RABBITMQ_URL)
            )
            
            channel = connection.channel()
            
            # Get queue information
            method = channel.queue_declare(queue='health_check', passive=True, durable=False)
            queue_info = method.method
            
            response_time = time.time() - start_time
            
            details = {
                "queue_count": "1",  # At least the health check queue
                "message_count": str(queue_info.message_count),
                "consumer_count": str(queue_info.consumer_count)
            }
            
            connection.close()
            
            return ServiceHealthCheck(
                status=ServiceStatus.UP,
                response_time=response_time,
                last_check=datetime.utcnow(),
                dependencies_met=True,
                details=details
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            logger.error(f"RabbitMQ health check failed: {str(e)}")
            
            return ServiceHealthCheck(
                status=ServiceStatus.DOWN,
                response_time=response_time,
                last_check=datetime.utcnow(),
                error_message=str(e),
                dependencies_met=False
            )
    
    async def check_system_resources(self) -> ServiceHealthCheck:
        """Check system resource usage."""
        start_time = time.time()
        
        try:
            # Get system metrics
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            response_time = time.time() - start_time
            
            # Determine status based on resource usage
            status = ServiceStatus.UP
            if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
                status = ServiceStatus.ERROR
            elif cpu_percent > 70 or memory.percent > 70 or disk.percent > 70:
                status = ServiceStatus.DEGRADED if hasattr(ServiceStatus, 'DEGRADED') else ServiceStatus.UP
            
            details = {
                "cpu_percent": f"{cpu_percent:.1f}%",
                "memory_percent": f"{memory.percent:.1f}%",
                "disk_percent": f"{disk.percent:.1f}%",
                "available_memory": f"{memory.available / (1024**3):.1f}GB"
            }
            
            return ServiceHealthCheck(
                status=status,
                response_time=response_time,
                last_check=datetime.utcnow(),
                dependencies_met=True,
                details=details
            )
            
        except Exception as e:
            response_time = time.time() - start_time
            logger.error(f"System resources health check failed: {str(e)}")
            
            return ServiceHealthCheck(
                status=ServiceStatus.ERROR,
                response_time=response_time,
                last_check=datetime.utcnow(),
                error_message=str(e),
                dependencies_met=False
            )
    
    async def get_system_health(self) -> SystemHealthResponse:
        """Get comprehensive system health status."""
        logger.info("Performing system health check")
        
        # Run all health checks concurrently
        health_checks = await asyncio.gather(
            self.check_database_health(),
            self.check_redis_health(),
            self.check_rabbitmq_health(),
            self.check_system_resources(),
            return_exceptions=True
        )
        
        # Map results to service names
        services = {
            "database": health_checks[0] if not isinstance(health_checks[0], Exception) else ServiceHealthCheck(
                status=ServiceStatus.ERROR,
                response_time=0.0,
                last_check=datetime.utcnow(),
                error_message=str(health_checks[0]),
                dependencies_met=False
            ),
            "redis": health_checks[1] if not isinstance(health_checks[1], Exception) else ServiceHealthCheck(
                status=ServiceStatus.ERROR,
                response_time=0.0,
                last_check=datetime.utcnow(),
                error_message=str(health_checks[1]),
                dependencies_met=False
            ),
            "rabbitmq": health_checks[2] if not isinstance(health_checks[2], Exception) else ServiceHealthCheck(
                status=ServiceStatus.ERROR,
                response_time=0.0,
                last_check=datetime.utcnow(),
                error_message=str(health_checks[2]),
                dependencies_met=False
            ),
            "system": health_checks[3] if not isinstance(health_checks[3], Exception) else ServiceHealthCheck(
                status=ServiceStatus.ERROR,
                response_time=0.0,
                last_check=datetime.utcnow(),
                error_message=str(health_checks[3]),
                dependencies_met=False
            )
        }
        
        # Determine overall health status
        overall_status = self._calculate_overall_status(services)
        
        # Calculate uptime
        uptime = time.time() - self.start_time
        
        return SystemHealthResponse(
            timestamp=datetime.utcnow(),
            overall_status=overall_status,
            services=services,
            uptime=uptime,
            version="0.1.0"
        )
    
    def _calculate_overall_status(self, services: Dict[str, ServiceHealthCheck]) -> HealthStatus:
        """Calculate overall system health based on individual service statuses."""
        down_services = [name for name, service in services.items() if service.status == ServiceStatus.DOWN]
        error_services = [name for name, service in services.items() if service.status == ServiceStatus.ERROR]
        
        if down_services:
            # Critical services down
            if any(service in down_services for service in ["database"]):
                return HealthStatus.UNHEALTHY
            else:
                return HealthStatus.DEGRADED
        
        if error_services:
            return HealthStatus.DEGRADED
        
        return HealthStatus.HEALTHY


# Global health service instance
health_service = HealthService()