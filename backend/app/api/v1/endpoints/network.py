from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, HTTPException, Depends
from typing import List, Dict, Any, Optional
import json
import asyncio
import logging
from ....services.network_monitor import NetworkMonitor
from ....services.network_monitoring_service import get_network_monitoring_service, NetworkMonitoringService
from ....services.threat_detection import get_threat_detection_service, ThreatDetectionService
from ....services.websocket_service import websocket_service
from ....utils.config import get_settings
from ....core.auth import get_current_admin_user

router = APIRouter()
settings = get_settings()
manager = websocket_service.manager
logger = logging.getLogger(__name__)

@router.get("/traffic")
async def get_network_traffic():
    """Get current network traffic statistics"""
    return NetworkMonitor.get_traffic_stats()

@router.get("/monitoring/status")
async def get_monitoring_status(
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service)
):
    """Get network monitoring status and statistics"""
    try:
        return monitoring_service.get_monitoring_status()
    except Exception as e:
        logger.error(f"Error getting monitoring status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/monitoring/start")
async def start_monitoring(
    interface: Optional[str] = Query(None, description="Network interface to monitor"),
    capture_filter: Optional[str] = Query(None, description="BPF filter for packet capture"),
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Start network packet monitoring"""
    try:
        result = monitoring_service.start_monitoring(
            interface=interface,
            capture_filter=capture_filter
        )
        return result
    except Exception as e:
        logger.error(f"Error starting monitoring: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/monitoring/stop")
async def stop_monitoring(
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Stop network packet monitoring"""
    try:
        result = monitoring_service.stop_monitoring()
        return result
    except Exception as e:
        logger.error(f"Error stopping monitoring: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/monitoring/statistics")
async def get_monitoring_statistics(
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service)
):
    """Get detailed monitoring statistics"""
    try:
        return monitoring_service.get_monitoring_statistics()
    except Exception as e:
        logger.error(f"Error getting monitoring statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/logs/recent")
async def get_recent_network_logs(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of logs to return"),
    minutes: int = Query(60, ge=1, le=1440, description="Time window in minutes"),
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service)
):
    """Get recent network logs from database"""
    try:
        return monitoring_service.get_recent_network_logs(limit=limit, minutes=minutes)
    except Exception as e:
        logger.error(f"Error getting recent network logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/interfaces")
async def get_network_interfaces(
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service)
):
    """Get available network interfaces"""
    try:
        status = monitoring_service.get_monitoring_status()
        return {
            "interfaces": status["interfaces"],
            "scapy_available": status["scapy_available"]
        }
    except Exception as e:
        logger.error(f"Error getting network interfaces: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/interfaces/{interface_name}/validate")
async def validate_network_interface(
    interface_name: str,
    monitoring_service: NetworkMonitoringService = Depends(get_network_monitoring_service)
):
    """Validate a specific network interface"""
    try:
        return monitoring_service.validate_network_interface(interface_name)
    except Exception as e:
        logger.error(f"Error validating network interface: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/threat-detection/status")
async def get_threat_detection_status(
    threat_service: ThreatDetectionService = Depends(get_threat_detection_service)
):
    """Get threat detection model status"""
    try:
        return threat_service.get_model_status()
    except Exception as e:
        logger.error(f"Error getting threat detection status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/threat-detection/load-model")
async def load_threat_model(
    model_path: str = Query(..., description="Path to the ML model file"),
    model_name: str = Query(..., description="Name for the loaded model"),
    threat_service: ThreatDetectionService = Depends(get_threat_detection_service),
    current_user: dict = Depends(get_current_admin_user)
):
    """Load a custom ML model for threat detection"""
    try:
        success = threat_service.load_model(model_path, model_name)
        if success:
            return {"status": "success", "message": f"Model {model_name} loaded successfully"}
        else:
            raise HTTPException(status_code=400, detail=f"Failed to load model {model_name}")
    except Exception as e:
        logger.error(f"Error loading threat model: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/websocket/stats")
async def get_websocket_stats():
    """Get WebSocket connection statistics"""
    return manager.get_connection_stats()

@router.websocket("/ws/traffic")
async def websocket_traffic(
    websocket: WebSocket, 
    token: Optional[str] = Query(None, description="JWT authentication token")
):
    """WebSocket endpoint for real-time traffic updates with authentication support"""
    connection_id = None
    
    try:
        # Connect with optional authentication
        connection_id = await manager.connect(websocket, token)
        
        # Check if authenticated (security telemetry requires auth)
        connection = manager.active_connections.get(connection_id)
        if not connection or not connection.is_authenticated:
            await manager.disconnect(connection_id, code=1008, reason="Authentication required")
            return
        
        # Subscribe to traffic topic
        await manager.subscribe_to_topic(connection_id, "network_traffic")
        
        # Send initial data
        initial_data = NetworkMonitor.get_traffic_stats()
        await manager._send_to_connection(connection_id, {
            "type": "traffic_data",
            "data": initial_data
        })
        
        # Listen for incoming messages
        while True:
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(websocket.receive_json(), timeout=1.0)
                await manager.handle_message(connection_id, message)
                
            except asyncio.TimeoutError:
                # No message received, send periodic update to this specific client
                data = NetworkMonitor.get_traffic_stats()
                await manager._send_to_connection(connection_id, {
                    "type": "traffic_data", 
                    "data": data
                })
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket client {connection_id} disconnected")
                break
                
    except HTTPException as e:
        logger.warning(f"WebSocket auth failed: {e.detail}")
        if connection_id:
            await manager.disconnect(connection_id, code=1008, reason=str(e.detail))
    except Exception as e:
        logger.error(f"Error in WebSocket traffic endpoint: {e}")
        if connection_id:
            await manager.disconnect(connection_id, reason="Server error")
    finally:
        if connection_id:
            await manager.disconnect(connection_id)

@router.websocket("/ws/alerts")
async def websocket_alerts(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT authentication token")
):
    """WebSocket endpoint for real-time security alerts"""
    connection_id = None
    
    try:
        # Connect with optional authentication
        connection_id = await manager.connect(websocket, token)
        
        # Check if authenticated (security telemetry requires auth)
        connection = manager.active_connections.get(connection_id)
        if not connection or not connection.is_authenticated:
            await manager.disconnect(connection_id, code=1008, reason="Authentication required")
            return
        
        # Subscribe to alerts topic
        await manager.subscribe_to_topic(connection_id, "security_alerts")
        
        # Listen for incoming messages
        while True:
            try:
                message = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                await manager.handle_message(connection_id, message)
                
            except asyncio.TimeoutError:
                # Send periodic ping
                await manager.ping_connection(connection_id)
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket alerts client {connection_id} disconnected")
                break
                
    except HTTPException as e:
        logger.warning(f"WebSocket auth failed: {e.detail}")
        if connection_id:
            await manager.disconnect(connection_id, code=1008, reason=str(e.detail))
    except Exception as e:
        logger.error(f"Error in WebSocket alerts endpoint: {e}")
        if connection_id:
            await manager.disconnect(connection_id, reason="Server error")
    finally:
        if connection_id:
            await manager.disconnect(connection_id)

@router.websocket("/ws/system")
async def websocket_system_status(
    websocket: WebSocket,
    token: Optional[str] = Query(None, description="JWT authentication token")
):
    """WebSocket endpoint for real-time system status updates"""
    connection_id = None
    
    try:
        # Connect with authentication required for system status
        connection_id = await manager.connect(websocket, token)
        
        # Check if authenticated (system status requires auth)
        connection = manager.active_connections.get(connection_id)
        if not connection or not connection.is_authenticated:
            await manager.disconnect(connection_id, code=1008, reason="Authentication required")
            return
        
        # Subscribe to system status topic
        await manager.subscribe_to_topic(connection_id, "system_status")
        
        # Listen for incoming messages
        while True:
            try:
                message = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                await manager.handle_message(connection_id, message)
                
            except asyncio.TimeoutError:
                # Send periodic ping
                await manager.ping_connection(connection_id)
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket system client {connection_id} disconnected")
                break
                
    except HTTPException as e:
        logger.warning(f"WebSocket auth failed: {e.detail}")
        if connection_id:
            await manager.disconnect(connection_id, code=1008, reason=str(e.detail))
    except Exception as e:
        logger.error(f"Error in WebSocket system endpoint: {e}")
        if connection_id:
            await manager.disconnect(connection_id, reason="Server error")
    finally:
        if connection_id:
            await manager.disconnect(connection_id)
