from fastapi import APIRouter, HTTPException, Depends
from typing import Dict
import logging

from ....schemas.health import SystemHealthResponse, ServiceHealthCheck
from ....services.health_service import health_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=SystemHealthResponse)
async def get_system_health():
    """
    Get comprehensive system health status.
    
    Returns health status for all system components including:
    - Database connectivity
    - Redis connectivity  
    - RabbitMQ connectivity
    - System resources (CPU, memory, disk)
    """
    try:
        health_status = await health_service.get_system_health()
        return health_status
    except Exception as e:
        logger.error(f"Error getting system health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get system health status")


@router.get("/database", response_model=ServiceHealthCheck)
async def get_database_health():
    """
    Get database health status.
    
    Checks PostgreSQL connectivity, connection pool status, and response time.
    """
    try:
        health_status = await health_service.check_database_health()
        return health_status
    except Exception as e:
        logger.error(f"Error checking database health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check database health")


@router.get("/redis", response_model=ServiceHealthCheck)
async def get_redis_health():
    """
    Get Redis health status.
    
    Checks Redis connectivity, memory usage, and response time.
    """
    try:
        health_status = await health_service.check_redis_health()
        return health_status
    except Exception as e:
        logger.error(f"Error checking Redis health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check Redis health")


@router.get("/rabbitmq", response_model=ServiceHealthCheck)
async def get_rabbitmq_health():
    """
    Get RabbitMQ health status.
    
    Checks RabbitMQ connectivity, queue status, and response time.
    """
    try:
        health_status = await health_service.check_rabbitmq_health()
        return health_status
    except Exception as e:
        logger.error(f"Error checking RabbitMQ health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check RabbitMQ health")


@router.get("/system", response_model=ServiceHealthCheck)
async def get_system_resources_health():
    """
    Get system resources health status.
    
    Checks CPU usage, memory usage, and disk usage.
    """
    try:
        health_status = await health_service.check_system_resources()
        return health_status
    except Exception as e:
        logger.error(f"Error checking system resources health: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to check system resources health")


@router.get("/ready")
async def readiness_check():
    """
    Kubernetes/Docker readiness probe endpoint.
    
    Returns 200 if all critical services are available, 503 otherwise.
    """
    try:
        health_status = await health_service.get_system_health()
        
        # Check if critical services are healthy
        critical_services = ["database"]
        for service_name in critical_services:
            service = health_status.services.get(service_name)
            if not service or service.status != "up":
                raise HTTPException(
                    status_code=503, 
                    detail=f"Critical service {service_name} is not ready"
                )
        
        return {"status": "ready", "timestamp": health_status.timestamp}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in readiness check: {str(e)}")
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/live")
async def liveness_check():
    """
    Kubernetes/Docker liveness probe endpoint.
    
    Returns 200 if the application is running, regardless of dependencies.
    """
    return {"status": "alive", "uptime": health_service.start_time}