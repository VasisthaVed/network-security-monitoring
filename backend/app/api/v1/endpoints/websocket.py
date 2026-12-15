"""
WebSocket management and monitoring endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
import logging

from ....services.websocket_service import get_websocket_service, WebSocketService

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/health")
async def websocket_health_check(
    ws_service: WebSocketService = Depends(get_websocket_service)
) -> Dict[str, Any]:
    """Get WebSocket service health status"""
    try:
        health_data = await ws_service.health_check()
        return health_data
    except Exception as e:
        logger.error(f"WebSocket health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="WebSocket health check failed"
        )

@router.get("/stats")
async def get_websocket_statistics(
    ws_service: WebSocketService = Depends(get_websocket_service)
) -> Dict[str, Any]:
    """Get detailed WebSocket connection statistics"""
    try:
        stats = ws_service.get_connection_stats()
        return {
            "status": "success",
            "data": stats
        }
    except Exception as e:
        logger.error(f"Failed to get WebSocket stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WebSocket statistics"
        )

@router.post("/broadcast/test")
async def test_broadcast(
    message: Dict[str, Any],
    ws_service: WebSocketService = Depends(get_websocket_service)
) -> Dict[str, Any]:
    """Test endpoint for broadcasting messages (development/testing only)"""
    try:
        # Add test message type
        test_message = {
            **message,
            "type": "test_broadcast",
            "source": "api_test"
        }
        
        sent_count = await ws_service.manager.broadcast(test_message)
        
        return {
            "status": "success",
            "message": "Test broadcast sent",
            "recipients": sent_count
        }
    except Exception as e:
        logger.error(f"Test broadcast failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Test broadcast failed"
        )

@router.post("/notify/{user_id}")
async def notify_user(
    user_id: str,
    notification: Dict[str, Any],
    ws_service: WebSocketService = Depends(get_websocket_service)
) -> Dict[str, Any]:
    """Send notification to a specific user"""
    try:
        sent_count = await ws_service.notify_user(user_id, notification)
        
        return {
            "status": "success",
            "message": f"Notification sent to user {user_id}",
            "connections_notified": sent_count
        }
    except Exception as e:
        logger.error(f"Failed to notify user {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send user notification"
        )