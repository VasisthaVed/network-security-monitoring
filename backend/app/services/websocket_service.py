"""
WebSocket service for broadcasting real-time updates across the application
"""

import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from ..core.websocket_manager import ConnectionManager
from ..utils.config import get_settings

logger = logging.getLogger(__name__)

class WebSocketService:
    """Service for managing WebSocket broadcasts and notifications"""
    
    def __init__(self):
        settings = get_settings()
        self.manager = ConnectionManager(secret_key=settings.SECRET_KEY.get_secret_value())
        self._initialized = False
    
    async def initialize(self):
        """Initialize the WebSocket service"""
        if not self._initialized:
            await self.manager.start_cleanup_task()
            self._initialized = True
            logger.info("WebSocket service initialized")
    
    async def shutdown(self):
        """Shutdown the WebSocket service"""
        if self._initialized:
            await self.manager.stop_cleanup_task()
            self._initialized = False
            logger.info("WebSocket service shutdown")
    
    def get_manager(self) -> ConnectionManager:
        """Get the connection manager instance"""
        return self.manager
    
    async def broadcast_alert(self, alert_data: Dict[str, Any]) -> int:
        """Broadcast security alert to all subscribers"""
        message = {
            "type": "security_alert",
            "data": alert_data,
            "severity": alert_data.get("severity", "medium"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        sent_count = await self.manager.broadcast_to_topic("security_alerts", message)
        logger.info(f"Broadcasted security alert to {sent_count} subscribers")
        return sent_count
    
    async def broadcast_system_status(self, status_data: Dict[str, Any]) -> int:
        """Broadcast system status update to authenticated subscribers"""
        message = {
            "type": "system_status_update",
            "data": status_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        sent_count = await self.manager.broadcast_to_topic("system_status", message)
        logger.info(f"Broadcasted system status to {sent_count} subscribers")
        return sent_count
    
    async def broadcast_network_traffic(self, traffic_data: Dict[str, Any]) -> int:
        """Broadcast network traffic data to subscribers"""
        message = {
            "type": "traffic_data",
            "data": traffic_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        sent_count = await self.manager.broadcast_to_topic("network_traffic", message)
        return sent_count
    
    async def notify_user(self, user_id: str, notification: Dict[str, Any]) -> int:
        """Send notification to specific user"""
        message = {
            "type": "user_notification",
            "data": notification,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        sent_count = await self.manager.send_to_user(user_id, message)
        logger.info(f"Sent notification to user {user_id} ({sent_count} connections)")
        return sent_count
    
    async def broadcast_threat_detection(self, threat_data: Dict[str, Any]) -> int:
        """Broadcast threat detection results"""
        message = {
            "type": "threat_detection",
            "data": threat_data,
            "risk_level": threat_data.get("risk_level", "low"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Send to both alerts and traffic subscribers
        alert_count = await self.manager.broadcast_to_topic("security_alerts", message)
        traffic_count = await self.manager.broadcast_to_topic("network_traffic", message)
        
        total_sent = alert_count + traffic_count
        logger.info(f"Broadcasted threat detection to {total_sent} subscribers")
        return total_sent
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics"""
        return self.manager.get_connection_stats()
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on WebSocket service"""
        stats = self.get_connection_stats()
        
        health_status = {
            "service": "websocket",
            "status": "healthy" if self._initialized else "unhealthy",
            "initialized": self._initialized,
            "connections": stats["total_connections"],
            "authenticated_connections": stats["authenticated_connections"],
            "active_topics": stats["active_topics"],
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return health_status

# Global WebSocket service instance
websocket_service = WebSocketService()

async def get_websocket_service() -> WebSocketService:
    """Get the global WebSocket service instance"""
    if not websocket_service._initialized:
        await websocket_service.initialize()
    return websocket_service