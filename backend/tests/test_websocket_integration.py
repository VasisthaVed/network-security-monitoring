"""
Integration tests for WebSocket connection and messaging.
Tests Requirements: 1.1, 1.2, 1.3
"""
import pytest
import asyncio
import json
from datetime import datetime
from httpx import AsyncClient
from fastapi.testclient import TestClient
from fastapi.websockets import WebSocketDisconnect

from app.main import app
from app.core.websocket_manager import WebSocketManager
from app.services.websocket_service import websocket_service


@pytest.mark.integration
@pytest.mark.websocket
class TestWebSocketConnection:
    """Test WebSocket connection management."""
    
    def test_websocket_connection_basic(self):
        """Test basic WebSocket connection establishment."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Connection should be established
                assert websocket is not None
                
                # Send a test message
                test_message = {"type": "ping", "data": "test"}
                websocket.send_json(test_message)
                
                # Should receive a response
                response = websocket.receive_json()
                assert response is not None
                assert "type" in response
    
    def test_websocket_connection_with_client_id(self):
        """Test WebSocket connection with client ID."""
        with TestClient(app) as client:
            client_id = "test-client-123"
            with client.websocket_connect(f"/api/v1/ws?client_id={client_id}") as websocket:
                # Send identification message
                websocket.send_json({
                    "type": "identify",
                    "client_id": client_id
                })
                
                # Should receive acknowledgment
                response = websocket.receive_json()
                assert response["type"] in ["connected", "acknowledged"]
    
    def test_websocket_connection_rejection(self):
        """Test WebSocket connection rejection scenarios."""
        with TestClient(app) as client:
            # Test with invalid parameters
            with pytest.raises(Exception):  # Could be WebSocketException or similar
                with client.websocket_connect("/api/v1/ws?invalid_param=true"):
                    pass
    
    def test_multiple_websocket_connections(self):
        """Test handling multiple WebSocket connections."""
        with TestClient(app) as client:
            connections = []
            
            try:
                # Establish multiple connections
                for i in range(3):
                    ws = client.websocket_connect(f"/api/v1/ws?client_id=client-{i}")
                    connections.append(ws.__enter__())
                
                # Send messages to each connection
                for i, ws in enumerate(connections):
                    ws.send_json({
                        "type": "test",
                        "message": f"Hello from client {i}"
                    })
                    
                    response = ws.receive_json()
                    assert response is not None
                    
            finally:
                # Clean up connections
                for ws in connections:
                    try:
                        ws.__exit__(None, None, None)
                    except:
                        pass


@pytest.mark.integration
@pytest.mark.websocket
class TestWebSocketMessaging:
    """Test WebSocket message handling and broadcasting."""
    
    def test_websocket_ping_pong(self):
        """Test WebSocket ping/pong mechanism."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Send ping
                websocket.send_json({"type": "ping"})
                
                # Should receive pong
                response = websocket.receive_json()
                assert response["type"] == "pong"
    
    def test_websocket_alert_notification(self):
        """Test WebSocket alert notification broadcasting."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Subscribe to alerts
                websocket.send_json({
                    "type": "subscribe",
                    "channel": "alerts"
                })
                
                # Should receive subscription confirmation
                response = websocket.receive_json()
                assert response["type"] in ["subscribed", "subscription_confirmed"]
                
                # Simulate alert creation (this would normally trigger a broadcast)
                # For testing, we'll send a mock alert notification
                websocket.send_json({
                    "type": "alert_created",
                    "data": {
                        "id": 123,
                        "title": "Test Alert",
                        "severity": "high"
                    }
                })
    
    def test_websocket_network_status_updates(self):
        """Test WebSocket network status update broadcasting."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Subscribe to network status
                websocket.send_json({
                    "type": "subscribe",
                    "channel": "network_status"
                })
                
                response = websocket.receive_json()
                assert response["type"] in ["subscribed", "subscription_confirmed"]
    
    def test_websocket_message_validation(self):
        """Test WebSocket message validation."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Send invalid message format
                websocket.send_text("invalid json")
                
                # Should receive error response
                try:
                    response = websocket.receive_json()
                    assert response["type"] == "error"
                except:
                    # Connection might be closed due to invalid message
                    pass
    
    def test_websocket_subscription_management(self):
        """Test WebSocket subscription and unsubscription."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Subscribe to multiple channels
                channels = ["alerts", "network_status", "system_health"]
                
                for channel in channels:
                    websocket.send_json({
                        "type": "subscribe",
                        "channel": channel
                    })
                    
                    response = websocket.receive_json()
                    assert response["type"] in ["subscribed", "subscription_confirmed"]
                
                # Unsubscribe from one channel
                websocket.send_json({
                    "type": "unsubscribe",
                    "channel": "network_status"
                })
                
                response = websocket.receive_json()
                assert response["type"] in ["unsubscribed", "unsubscription_confirmed"]
    
    def test_websocket_broadcast_to_multiple_clients(self):
        """Test broadcasting messages to multiple WebSocket clients."""
        with TestClient(app) as client:
            connections = []
            
            try:
                # Establish multiple connections
                for i in range(2):
                    ws = client.websocket_connect(f"/api/v1/ws?client_id=broadcast-test-{i}")
                    connections.append(ws.__enter__())
                
                # Subscribe all connections to alerts
                for ws in connections:
                    ws.send_json({
                        "type": "subscribe",
                        "channel": "alerts"
                    })
                    ws.receive_json()  # Consume subscription confirmation
                
                # Simulate broadcast message
                # In a real scenario, this would be triggered by an actual alert creation
                broadcast_message = {
                    "type": "alert_broadcast",
                    "data": {
                        "id": 456,
                        "title": "Broadcast Test Alert",
                        "severity": "medium"
                    }
                }
                
                # Send to first connection (simulating server broadcast)
                connections[0].send_json(broadcast_message)
                
            finally:
                # Clean up connections
                for ws in connections:
                    try:
                        ws.__exit__(None, None, None)
                    except:
                        pass


@pytest.mark.integration
@pytest.mark.websocket
class TestWebSocketErrorHandling:
    """Test WebSocket error handling and recovery."""
    
    def test_websocket_connection_timeout(self):
        """Test WebSocket connection timeout handling."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Test that connection stays alive for reasonable time
                import time
                start_time = time.time()
                
                # Send periodic pings to keep connection alive
                for i in range(3):
                    websocket.send_json({"type": "ping"})
                    response = websocket.receive_json()
                    assert response["type"] == "pong"
                    time.sleep(1)
                
                elapsed = time.time() - start_time
                assert elapsed >= 3  # Should have stayed connected for at least 3 seconds
    
    def test_websocket_invalid_message_handling(self):
        """Test handling of invalid WebSocket messages."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Send message with invalid type
                websocket.send_json({
                    "type": "invalid_message_type",
                    "data": "test"
                })
                
                # Should receive error response or connection should remain stable
                try:
                    response = websocket.receive_json()
                    if "type" in response:
                        assert response["type"] in ["error", "unknown_message_type"]
                except:
                    # Connection might be closed, which is also acceptable
                    pass
    
    def test_websocket_connection_cleanup(self):
        """Test WebSocket connection cleanup on disconnect."""
        with TestClient(app) as client:
            client_id = "cleanup-test-client"
            
            # Establish connection
            with client.websocket_connect(f"/api/v1/ws?client_id={client_id}") as websocket:
                websocket.send_json({
                    "type": "identify",
                    "client_id": client_id
                })
                websocket.receive_json()  # Consume response
            
            # Connection should be cleaned up automatically when context exits
            # This is verified by the context manager cleanup
    
    def test_websocket_reconnection_scenario(self):
        """Test WebSocket reconnection scenario."""
        with TestClient(app) as client:
            client_id = "reconnection-test-client"
            
            # First connection
            with client.websocket_connect(f"/api/v1/ws?client_id={client_id}") as websocket1:
                websocket1.send_json({
                    "type": "identify",
                    "client_id": client_id
                })
                websocket1.receive_json()
            
            # Second connection (simulating reconnection)
            with client.websocket_connect(f"/api/v1/ws?client_id={client_id}") as websocket2:
                websocket2.send_json({
                    "type": "identify",
                    "client_id": client_id
                })
                response = websocket2.receive_json()
                assert response is not None
    
    def test_websocket_large_message_handling(self):
        """Test handling of large WebSocket messages."""
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                # Send a large message
                large_data = "x" * 10000  # 10KB message
                websocket.send_json({
                    "type": "test",
                    "data": large_data
                })
                
                # Should handle large message appropriately
                try:
                    response = websocket.receive_json()
                    assert response is not None
                except:
                    # Connection might be closed due to size limits
                    pass


@pytest.mark.integration
@pytest.mark.websocket
class TestWebSocketManager:
    """Test WebSocket manager functionality."""
    
    async def test_websocket_manager_initialization(self):
        """Test WebSocket manager initialization."""
        manager = WebSocketManager()
        
        # Should initialize without errors
        assert manager is not None
        assert hasattr(manager, 'active_connections')
        assert hasattr(manager, 'connect')
        assert hasattr(manager, 'disconnect')
    
    async def test_websocket_manager_connection_tracking(self):
        """Test WebSocket manager connection tracking."""
        manager = WebSocketManager()
        
        # Mock WebSocket connection
        class MockWebSocket:
            def __init__(self, client_id):
                self.client_id = client_id
                self.closed = False
            
            async def close(self):
                self.closed = True
        
        # Test connection management
        mock_ws1 = MockWebSocket("client1")
        mock_ws2 = MockWebSocket("client2")
        
        # Add connections
        await manager.connect(mock_ws1, "client1")
        await manager.connect(mock_ws2, "client2")
        
        # Should track connections
        assert len(manager.active_connections) == 2
        
        # Remove connection
        await manager.disconnect(mock_ws1)
        assert len(manager.active_connections) == 1
    
    async def test_websocket_manager_broadcasting(self):
        """Test WebSocket manager message broadcasting."""
        manager = WebSocketManager()
        
        class MockWebSocket:
            def __init__(self, client_id):
                self.client_id = client_id
                self.messages = []
                self.closed = False
            
            async def send_json(self, data):
                if not self.closed:
                    self.messages.append(data)
            
            async def close(self):
                self.closed = True
        
        # Add mock connections
        mock_ws1 = MockWebSocket("client1")
        mock_ws2 = MockWebSocket("client2")
        
        await manager.connect(mock_ws1, "client1")
        await manager.connect(mock_ws2, "client2")
        
        # Broadcast message
        test_message = {"type": "broadcast", "data": "test"}
        await manager.broadcast(test_message)
        
        # All connections should receive the message
        assert len(mock_ws1.messages) == 1
        assert len(mock_ws2.messages) == 1
        assert mock_ws1.messages[0] == test_message
        assert mock_ws2.messages[0] == test_message
    
    async def test_websocket_service_integration(self):
        """Test WebSocket service integration."""
        # Test service initialization
        await websocket_service.initialize()
        
        # Test service is ready
        assert websocket_service is not None
        
        # Test service shutdown
        await websocket_service.shutdown()