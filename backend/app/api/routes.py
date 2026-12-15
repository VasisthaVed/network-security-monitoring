from fastapi import APIRouter
from ..api.v1.endpoints import network, alerts, threats, simulation, settings, health, logging, websocket

api_router = APIRouter()

# Include API endpoints
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(network.router, prefix="/network", tags=["network"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(threats.router, prefix="/threats", tags=["threats"])
api_router.include_router(simulation.router, prefix="/simulation", tags=["simulation"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
api_router.include_router(logging.router, prefix="/logging", tags=["logging"])
api_router.include_router(websocket.router, prefix="/websocket", tags=["websocket"])
