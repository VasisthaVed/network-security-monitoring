import { useState, useEffect, useRef, useCallback } from 'react';
import { getWebSocketUrl } from '../api/config';

// WebSocket connection states
export const WS_STATES = {
  CONNECTING: 'connecting',
  CONNECTED: 'connected',
  DISCONNECTED: 'disconnected',
  RECONNECTING: 'reconnecting',
  ERROR: 'error',
  CLOSED: 'closed'
};

/**
 * Custom hook for WebSocket connections with automatic reconnection
 * @param {string} endpoint - WebSocket endpoint path
 * @param {Object} options - Configuration options
 * @returns {Object} WebSocket state and methods
 */
export const useWebSocket = (endpoint, options = {}) => {
  const {
    token = null,
    autoConnect = true,
    reconnectInterval = 5000,
    maxReconnectAttempts = 10,
    heartbeatInterval = 30000,
    onMessage = null,
    onConnect = null,
    onDisconnect = null,
    onError = null,
    onReconnect = null,
    protocols = []
  } = options;

  const [connectionState, setConnectionState] = useState(WS_STATES.DISCONNECTED);
  const [lastMessage, setLastMessage] = useState(null);
  const [error, setError] = useState(null);
  const [reconnectAttempts, setReconnectAttempts] = useState(0);

  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const heartbeatTimeoutRef = useRef(null);
  const messageQueueRef = useRef([]);
  const isManualCloseRef = useRef(false);

  // Build WebSocket URL with optional token
  const buildWebSocketUrl = useCallback(() => {
    const baseUrl = getWebSocketUrl().replace(/^http/, 'ws');
    const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    const url = `${baseUrl}${cleanEndpoint}`;
    
    if (token) {
      const separator = url.includes('?') ? '&' : '?';
      return `${url}${separator}token=${encodeURIComponent(token)}`;
    }
    
    return url;
  }, [endpoint, token]);

  // Clear all timeouts
  const clearTimeouts = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    if (heartbeatTimeoutRef.current) {
      clearTimeout(heartbeatTimeoutRef.current);
      heartbeatTimeoutRef.current = null;
    }
  }, []);

  // Start heartbeat
  const startHeartbeat = useCallback(() => {
    if (heartbeatInterval > 0) {
      heartbeatTimeoutRef.current = setTimeout(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send(JSON.stringify({ type: 'ping' }));
          startHeartbeat(); // Schedule next heartbeat
        }
      }, heartbeatInterval);
    }
  }, [heartbeatInterval]);

  // Process queued messages
  const processMessageQueue = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN && messageQueueRef.current.length > 0) {
      const queue = [...messageQueueRef.current];
      messageQueueRef.current = [];
      
      queue.forEach(message => {
        try {
          wsRef.current.send(JSON.stringify(message));
        } catch (err) {
          console.error('Failed to send queued message:', err);
          // Re-queue the message
          messageQueueRef.current.push(message);
        }
      });
    }
  }, []);

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN || 
        wsRef.current?.readyState === WebSocket.CONNECTING) {
      return;
    }

    try {
      setConnectionState(reconnectAttempts > 0 ? WS_STATES.RECONNECTING : WS_STATES.CONNECTING);
      setError(null);
      isManualCloseRef.current = false;

      const url = buildWebSocketUrl();
      wsRef.current = new WebSocket(url, protocols);

      wsRef.current.onopen = (event) => {
        console.log('WebSocket connected:', endpoint);
        setConnectionState(WS_STATES.CONNECTED);
        setReconnectAttempts(0);
        setError(null);
        
        // Process any queued messages
        processMessageQueue();
        
        // Start heartbeat
        startHeartbeat();
        
        // Call connection callback
        if (onConnect) {
          onConnect(event);
        }
        
        // Call reconnect callback if this was a reconnection
        if (reconnectAttempts > 0 && onReconnect) {
          onReconnect(reconnectAttempts);
        }
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          // Handle system messages
          if (data.type === 'ping') {
            // Respond to ping with pong
            wsRef.current.send(JSON.stringify({ type: 'pong' }));
            return;
          }
          
          if (data.type === 'pong') {
            // Heartbeat response received
            return;
          }
          
          setLastMessage(data);
          
          if (onMessage) {
            onMessage(data, event);
          }
        } catch (err) {
          console.error('Failed to parse WebSocket message:', err);
          setError(new Error('Failed to parse message'));
        }
      };

      wsRef.current.onclose = (event) => {
        console.log('WebSocket closed:', endpoint, event.code, event.reason);
        clearTimeouts();
        
        if (!isManualCloseRef.current) {
          setConnectionState(WS_STATES.DISCONNECTED);
          
          if (onDisconnect) {
            onDisconnect(event);
          }
          
          // Attempt reconnection if not manually closed and within retry limits
          if (reconnectAttempts < maxReconnectAttempts) {
            const delay = Math.min(reconnectInterval * Math.pow(2, reconnectAttempts), 30000);
            console.log(`Reconnecting in ${delay}ms (attempt ${reconnectAttempts + 1}/${maxReconnectAttempts})`);
            
            reconnectTimeoutRef.current = setTimeout(() => {
              setReconnectAttempts(prev => prev + 1);
              connect();
            }, delay);
          } else {
            console.error('Max reconnection attempts reached');
            setConnectionState(WS_STATES.ERROR);
            setError(new Error('Max reconnection attempts reached'));
          }
        } else {
          setConnectionState(WS_STATES.CLOSED);
        }
      };

      wsRef.current.onerror = (event) => {
        console.error('WebSocket error:', endpoint, event);
        setError(new Error('WebSocket connection error'));
        setConnectionState(WS_STATES.ERROR);
        
        if (onError) {
          onError(event);
        }
      };

    } catch (err) {
      console.error('Failed to create WebSocket connection:', err);
      setError(err);
      setConnectionState(WS_STATES.ERROR);
    }
  }, [
    endpoint, 
    buildWebSocketUrl, 
    protocols, 
    reconnectAttempts, 
    maxReconnectAttempts, 
    reconnectInterval,
    onConnect, 
    onDisconnect, 
    onError, 
    onMessage, 
    onReconnect,
    processMessageQueue,
    startHeartbeat,
    clearTimeouts
  ]);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    isManualCloseRef.current = true;
    clearTimeouts();
    
    if (wsRef.current) {
      wsRef.current.close(1000, 'Manual disconnect');
      wsRef.current = null;
    }
    
    setConnectionState(WS_STATES.CLOSED);
    setReconnectAttempts(0);
    messageQueueRef.current = [];
  }, [clearTimeouts]);

  // Send message
  const sendMessage = useCallback((message) => {
    if (!message) return false;

    const messageObj = typeof message === 'string' ? { data: message } : message;
    
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      try {
        wsRef.current.send(JSON.stringify(messageObj));
        return true;
      } catch (err) {
        console.error('Failed to send WebSocket message:', err);
        setError(err);
        return false;
      }
    } else {
      // Queue message for later sending
      messageQueueRef.current.push(messageObj);
      console.log('Message queued (WebSocket not ready):', messageObj);
      return false;
    }
  }, []);

  // Subscribe to topic
  const subscribe = useCallback((topic) => {
    return sendMessage({ type: 'subscribe', topic });
  }, [sendMessage]);

  // Unsubscribe from topic
  const unsubscribe = useCallback((topic) => {
    return sendMessage({ type: 'unsubscribe', topic });
  }, [sendMessage]);

  // Get connection statistics
  const getStats = useCallback(() => {
    return sendMessage({ type: 'get_stats' });
  }, [sendMessage]);

  // Reset reconnection attempts
  const resetReconnection = useCallback(() => {
    setReconnectAttempts(0);
    setError(null);
  }, []);

  // Auto-connect on mount
  useEffect(() => {
    if (autoConnect) {
      connect();
    }

    return () => {
      disconnect();
    };
  }, [autoConnect]); // Only depend on autoConnect to avoid reconnecting on every render

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      clearTimeouts();
      if (wsRef.current) {
        isManualCloseRef.current = true;
        wsRef.current.close();
      }
    };
  }, [clearTimeouts]);

  return {
    // State
    connectionState,
    isConnected: connectionState === WS_STATES.CONNECTED,
    isConnecting: connectionState === WS_STATES.CONNECTING,
    isReconnecting: connectionState === WS_STATES.RECONNECTING,
    lastMessage,
    error,
    reconnectAttempts,
    queuedMessages: messageQueueRef.current.length,
    
    // Methods
    connect,
    disconnect,
    sendMessage,
    subscribe,
    unsubscribe,
    getStats,
    resetReconnection,
    
    // WebSocket instance (for advanced usage)
    webSocket: wsRef.current
  };
};

export default useWebSocket;