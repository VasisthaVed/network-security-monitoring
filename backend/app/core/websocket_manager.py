from typing import List, Dict, Any, Optional, Set
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, status
from jose import JWTError, jwt
import json
import asyncio
import logging
import time
from datetime import datetime, timedelta
from collections import defaultdict, deque
import uuid
import redis.asyncio as aioredis
from ..utils.config import settings

logger = logging.getLogger(__name__)

class WebSocketConnection:
    """Represents a WebSocket connection with metadata"""
    
    def __init__(self, websocket: WebSocket, connection_id: str, user_id: Optional[str] = None):
        self.websocket = websocket
        self.connection_id = connection_id
        self.user_id = user_id
        self.connected_at = datetime.utcnow()
        self.last_ping = datetime.utcnow()
        self.is_authenticated = user_id is not None
        self.subscriptions: Set[str] = set()
        self.message_queue: deque = deque(maxlen=100)  # Buffer for offline messages
        
    def __hash__(self):
        return hash(self.connection_id)
    
    def __eq__(self, other):
        if isinstance(other, WebSocketConnection):
            return self.connection_id == other.connection_id
        return False

class ConnectionManager:
    def __init__(self, secret_key: str = "your-secret-key"):
        self.active_connections: Dict[str, WebSocketConnection] = {}
        self.user_connections: Dict[str, Set[str]] = defaultdict(set)  # user_id -> connection_ids
        self.topic_subscribers: Dict[str, Set[str]] = defaultdict(set)  # topic -> connection_ids
        self.secret_key = secret_key
        self.algorithm = "HS256"
        self.ping_interval = 30  # seconds
        self.connection_timeout = 300  # 5 minutes
        self._cleanup_task = None
        self.redis_client = None
        self._redis_listener_task = None
        
    async def start_cleanup_task(self):
        """Start background task for connection cleanup, health monitoring, and Redis Pub/Sub"""
        if self.redis_client is None:
            self.redis_client = aioredis.from_url(settings.REDIS_URL)
            
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
            
        if self._redis_listener_task is None:
            self._redis_listener_task = asyncio.create_task(self.redis_listener())
    
    async def stop_cleanup_task(self):
        """Stop background cleanup and Redis listener tasks"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
            
        if self._redis_listener_task:
            self._redis_listener_task.cancel()
            try:
                await self._redis_listener_task
            except asyncio.CancelledError:
                pass
            self._redis_listener_task = None
            
        if self.redis_client:
            await self.redis_client.close()
            self.redis_client = None

    def _verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify JWT token and return payload"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError as e:
            logger.warning(f"JWT verification failed: {e}")
            return None

    async def connect(self, websocket: WebSocket, token: Optional[str] = None) -> str:
        """Accept WebSocket connection with optional authentication"""
        connection_id = str(uuid.uuid4())
        user_id = None
        
        # Authenticate if token provided
        if token:
            payload = self._verify_token(token)
            if payload:
                user_id = payload.get("sub")
                logger.info(f"Authenticated WebSocket connection for user: {user_id}")
            else:
                logger.warning("Invalid token provided for WebSocket connection")
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                raise HTTPException(status_code=401, detail="Invalid authentication token")
        
        await websocket.accept()
        
        connection = WebSocketConnection(websocket, connection_id, user_id)
        self.active_connections[connection_id] = connection
        
        if user_id:
            self.user_connections[user_id].add(connection_id)
        
        logger.info(f"WebSocket connected: {connection_id} (user: {user_id})")
        
        # Send connection confirmation
        await self._send_to_connection(connection_id, {
            "type": "connection_established",
            "connection_id": connection_id,
            "authenticated": connection.is_authenticated,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return connection_id

    async def disconnect(self, connection_id: str, code: int = 1000, reason: str = "Normal closure"):
        """Disconnect a WebSocket connection"""
        if connection_id not in self.active_connections:
            return
            
        connection = self.active_connections[connection_id]
        
        # Remove from user connections
        if connection.user_id:
            self.user_connections[connection.user_id].discard(connection_id)
            if not self.user_connections[connection.user_id]:
                del self.user_connections[connection.user_id]
        
        # Remove from topic subscriptions
        for topic in connection.subscriptions:
            self.topic_subscribers[topic].discard(connection_id)
            if not self.topic_subscribers[topic]:
                del self.topic_subscribers[topic]
        
        # Close WebSocket if still open
        try:
            await connection.websocket.close(code=code, reason=reason)
        except Exception as e:
            logger.warning(f"Error closing WebSocket {connection_id}: {e}")
        
        del self.active_connections[connection_id]
        logger.info(f"WebSocket disconnected: {connection_id} (reason: {reason})")

    async def subscribe_to_topic(self, connection_id: str, topic: str) -> bool:
        """Subscribe a connection to a topic"""
        if connection_id not in self.active_connections:
            return False
            
        connection = self.active_connections[connection_id]
        connection.subscriptions.add(topic)
        self.topic_subscribers[topic].add(connection_id)
        
        logger.info(f"Connection {connection_id} subscribed to topic: {topic}")
        return True

    async def unsubscribe_from_topic(self, connection_id: str, topic: str) -> bool:
        """Unsubscribe a connection from a topic"""
        if connection_id not in self.active_connections:
            return False
            
        connection = self.active_connections[connection_id]
        connection.subscriptions.discard(topic)
        self.topic_subscribers[topic].discard(connection_id)
        
        if not self.topic_subscribers[topic]:
            del self.topic_subscribers[topic]
        
        logger.info(f"Connection {connection_id} unsubscribed from topic: {topic}")
        return True

    async def _send_to_connection(self, connection_id: str, message: Dict[str, Any]) -> bool:
        """Send message to a specific connection with error handling"""
        if connection_id not in self.active_connections:
            return False
            
        connection = self.active_connections[connection_id]
        
        try:
            # Add message metadata
            message_with_meta = {
                **message,
                "message_id": str(uuid.uuid4()),
                "timestamp": datetime.utcnow().isoformat(),
                "connection_id": connection_id
            }
            
            await connection.websocket.send_json(message_with_meta)
            connection.last_ping = datetime.utcnow()
            return True
            
        except WebSocketDisconnect:
            logger.info(f"WebSocket {connection_id} disconnected during send")
            await self.disconnect(connection_id, reason="Connection lost")
            return False
        except Exception as e:
            logger.error(f"Error sending message to {connection_id}: {e}")
            await self.disconnect(connection_id, reason="Send error")
            return False

    async def _local_send_to_user(self, user_id: str, message: Dict[str, Any]) -> int:
        """Send message to all local connections of a specific user"""
        if user_id not in self.user_connections:
            return 0
            
        connection_ids = list(self.user_connections[user_id])
        sent_count = 0
        
        for connection_id in connection_ids:
            if await self._send_to_connection(connection_id, message):
                sent_count += 1
                
        return sent_count

    async def send_to_user(self, user_id: str, message: Dict[str, Any]) -> int:
        """Publish user notification to Redis to send across all instances"""
        try:
            if self.redis_client:
                pub_data = {"user_id": user_id, "message": message}
                await self.redis_client.publish("user_notifications", json.dumps(pub_data))
                return 1
        except Exception as e:
            logger.error(f"Error publishing user notification to Redis: {e}")
        # Fallback to local
        return await self._local_send_to_user(user_id, message)

    async def _local_broadcast_to_topic(self, topic: str, message: Dict[str, Any]) -> int:
        """Broadcast message to all local subscribers of a topic"""
        if topic not in self.topic_subscribers:
            return 0
            
        connection_ids = list(self.topic_subscribers[topic])
        sent_count = 0
        
        message_with_topic = {**message, "topic": topic}
        
        for connection_id in connection_ids:
            if await self._send_to_connection(connection_id, message_with_topic):
                sent_count += 1
                
        logger.info(f"Broadcasted message locally to {sent_count} subscribers of topic: {topic}")
        return sent_count

    async def broadcast_to_topic(self, topic: str, message: Dict[str, Any]) -> int:
        """Publish topic message to Redis to broadcast across all instances"""
        try:
            if self.redis_client:
                await self.redis_client.publish(topic, json.dumps(message))
                return 1
        except Exception as e:
            logger.error(f"Error publishing topic broadcast to Redis: {e}")
        # Fallback to local
        return await self._local_broadcast_to_topic(topic, message)

    async def _local_broadcast(self, message: Dict[str, Any]) -> int:
        """Broadcast message to all local connected clients"""
        connection_ids = list(self.active_connections.keys())
        sent_count = 0
        
        for connection_id in connection_ids:
            if await self._send_to_connection(connection_id, message):
                sent_count += 1
                
        logger.info(f"Broadcasted message locally to {sent_count} connections")
        return sent_count

    async def broadcast(self, message: Dict[str, Any]) -> int:
        """Publish global message to Redis to broadcast across all instances"""
        try:
            if self.redis_client:
                await self.redis_client.publish("global_broadcast", json.dumps(message))
                return 1
        except Exception as e:
            logger.error(f"Error publishing global broadcast to Redis: {e}")
        # Fallback to local
        return await self._local_broadcast(message)

    async def ping_connection(self, connection_id: str) -> bool:
        """Send ping to a specific connection"""
        return await self._send_to_connection(connection_id, {
            "type": "ping",
            "timestamp": datetime.utcnow().isoformat()
        })

    async def ping_all_connections(self) -> int:
        """Send ping to all connections"""
        return await self.broadcast({
            "type": "ping",
            "timestamp": datetime.utcnow().isoformat()
        })

    def get_connection_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        now = datetime.utcnow()
        
        stats = {
            "total_connections": len(self.active_connections),
            "authenticated_connections": sum(1 for conn in self.active_connections.values() if conn.is_authenticated),
            "anonymous_connections": sum(1 for conn in self.active_connections.values() if not conn.is_authenticated),
            "unique_users": len(self.user_connections),
            "active_topics": len(self.topic_subscribers),
            "connections_by_topic": {topic: len(subs) for topic, subs in self.topic_subscribers.items()},
            "oldest_connection": None,
            "newest_connection": None
        }
        
        if self.active_connections:
            connections = list(self.active_connections.values())
            oldest = min(connections, key=lambda c: c.connected_at)
            newest = max(connections, key=lambda c: c.connected_at)
            
            stats["oldest_connection"] = {
                "connection_id": oldest.connection_id,
                "connected_at": oldest.connected_at.isoformat(),
                "duration_seconds": (now - oldest.connected_at).total_seconds()
            }
            
            stats["newest_connection"] = {
                "connection_id": newest.connection_id,
                "connected_at": newest.connected_at.isoformat(),
                "duration_seconds": (now - newest.connected_at).total_seconds()
            }
        
        return stats

    async def _periodic_cleanup(self):
        """Periodic cleanup of stale connections"""
        while True:
            try:
                await asyncio.sleep(self.ping_interval)
                await self._cleanup_stale_connections()
                await self.ping_all_connections()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in periodic cleanup: {e}")

    async def _cleanup_stale_connections(self):
        """Remove stale connections that haven't responded to pings"""
        now = datetime.utcnow()
        stale_connections = []
        
        for connection_id, connection in self.active_connections.items():
            time_since_ping = (now - connection.last_ping).total_seconds()
            if time_since_ping > self.connection_timeout:
                stale_connections.append(connection_id)
        
        for connection_id in stale_connections:
            logger.info(f"Cleaning up stale connection: {connection_id}")
            await self.disconnect(connection_id, reason="Connection timeout")

    async def handle_message(self, connection_id: str, message: Dict[str, Any]):
        """Handle incoming WebSocket messages"""
        if connection_id not in self.active_connections:
            return
            
        connection = self.active_connections[connection_id]
        message_type = message.get("type")
        
        try:
            if message_type == "pong":
                connection.last_ping = datetime.utcnow()
                
            elif message_type == "subscribe":
                topic = message.get("topic")
                if topic:
                    await self.subscribe_to_topic(connection_id, topic)
                    await self._send_to_connection(connection_id, {
                        "type": "subscription_confirmed",
                        "topic": topic
                    })
                    
            elif message_type == "unsubscribe":
                topic = message.get("topic")
                if topic:
                    await self.unsubscribe_from_topic(connection_id, topic)
                    await self._send_to_connection(connection_id, {
                        "type": "unsubscription_confirmed",
                        "topic": topic
                    })
                    
            elif message_type == "get_stats":
                if connection.is_authenticated:  # Only authenticated users can get stats
                    stats = self.get_connection_stats()
                    await self._send_to_connection(connection_id, {
                        "type": "stats_response",
                        "data": stats
                    })
                    
            else:
                logger.warning(f"Unknown message type from {connection_id}: {message_type}")
                
        except Exception as e:
            logger.error(f"Error handling message from {connection_id}: {e}")
            await self._send_to_connection(connection_id, {
                "type": "error",
                "message": "Failed to process message"
            })

    async def redis_listener(self):
        """Listen to Redis channels and broadcast to local connections"""
        pubsub = self.redis_client.pubsub()
        await pubsub.subscribe("global_broadcast", "security_alerts", "network_traffic", "system_status", "user_notifications")
        try:
            async for message in pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel'].decode('utf-8') if isinstance(message['channel'], bytes) else message['channel']
                    data = json.loads(message['data'])
                    
                    if channel == "global_broadcast":
                        await self._local_broadcast(data)
                    elif channel == "user_notifications":
                        user_id = data.get("user_id")
                        user_msg = data.get("message")
                        if user_id and user_msg:
                            await self._local_send_to_user(user_id, user_msg)
                    else: # security_alerts, network_traffic, system_status
                        await self._local_broadcast_to_topic(channel, data)
        except asyncio.CancelledError:
            try:
                await pubsub.unsubscribe()
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Error in Redis subscription listener: {e}")
            # Reconnect after delay
            await asyncio.sleep(5)
            if self.redis_client:
                self._redis_listener_task = asyncio.create_task(self.redis_listener())
