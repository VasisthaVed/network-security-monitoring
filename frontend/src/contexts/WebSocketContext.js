import React, { createContext, useContext, useReducer, useCallback, useEffect } from 'react';
import { useWebSocket, WS_STATES } from '../hooks/useWebSocket';

// WebSocket Context
const WebSocketContext = createContext();

// Action types for WebSocket state management
const WS_ACTIONS = {
  SET_CONNECTION_STATE: 'SET_CONNECTION_STATE',
  ADD_MESSAGE: 'ADD_MESSAGE',
  SET_ERROR: 'SET_ERROR',
  CLEAR_MESSAGES: 'CLEAR_MESSAGES',
  UPDATE_STATS: 'UPDATE_STATS'
};

// Initial state
const initialState = {
  connections: {},
  messages: {
    traffic: [],
    alerts: [],
    system: [],
    general: []
  },
  connectionStates: {},
  errors: {},
  stats: null
};

// Reducer for WebSocket state
const webSocketReducer = (state, action) => {
  switch (action.type) {
    case WS_ACTIONS.SET_CONNECTION_STATE:
      return {
        ...state,
        connectionStates: {
          ...state.connectionStates,
          [action.payload.endpoint]: action.payload.state
        }
      };
      
    case WS_ACTIONS.ADD_MESSAGE:
      const { endpoint, message } = action.payload;
      const messageType = message.type || 'general';
      const targetArray = state.messages[messageType] || state.messages.general;
      
      return {
        ...state,
        messages: {
          ...state.messages,
          [messageType]: [
            ...targetArray.slice(-99), // Keep last 100 messages
            {
              ...message,
              timestamp: message.timestamp || new Date().toISOString(),
              endpoint,
              id: `${endpoint}-${Date.now()}-${Math.random()}`
            }
          ]
        }
      };
      
    case WS_ACTIONS.SET_ERROR:
      return {
        ...state,
        errors: {
          ...state.errors,
          [action.payload.endpoint]: action.payload.error
        }
      };
      
    case WS_ACTIONS.CLEAR_MESSAGES:
      return {
        ...state,
        messages: {
          ...state.messages,
          [action.payload.type]: []
        }
      };
      
    case WS_ACTIONS.UPDATE_STATS:
      return {
        ...state,
        stats: action.payload.stats
      };
      
    default:
      return state;
  }
};

/**
 * WebSocket Provider Component
 */
export const WebSocketProvider = ({ children, token = null }) => {
  const [state, dispatch] = useReducer(webSocketReducer, initialState);

  // Traffic WebSocket connection
  const trafficWS = useWebSocket('/api/v1/network/ws/traffic', {
    token,
    autoConnect: true,
    onMessage: (message) => {
      dispatch({
        type: WS_ACTIONS.ADD_MESSAGE,
        payload: { endpoint: 'traffic', message }
      });
    },
    onConnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'traffic', state: WS_STATES.CONNECTED }
      });
    },
    onDisconnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'traffic', state: WS_STATES.DISCONNECTED }
      });
    },
    onError: (error) => {
      dispatch({
        type: WS_ACTIONS.SET_ERROR,
        payload: { endpoint: 'traffic', error }
      });
    }
  });

  // Alerts WebSocket connection
  const alertsWS = useWebSocket('/api/v1/network/ws/alerts', {
    token,
    autoConnect: true,
    onMessage: (message) => {
      dispatch({
        type: WS_ACTIONS.ADD_MESSAGE,
        payload: { endpoint: 'alerts', message }
      });
    },
    onConnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'alerts', state: WS_STATES.CONNECTED }
      });
    },
    onDisconnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'alerts', state: WS_STATES.DISCONNECTED }
      });
    },
    onError: (error) => {
      dispatch({
        type: WS_ACTIONS.SET_ERROR,
        payload: { endpoint: 'alerts', error }
      });
    }
  });

  // System WebSocket connection (requires authentication)
  const systemWS = useWebSocket('/api/v1/network/ws/system', {
    token,
    autoConnect: !!token, // Only connect if token is available
    onMessage: (message) => {
      dispatch({
        type: WS_ACTIONS.ADD_MESSAGE,
        payload: { endpoint: 'system', message }
      });
      
      // Handle stats responses
      if (message.type === 'stats_response') {
        dispatch({
          type: WS_ACTIONS.UPDATE_STATS,
          payload: { stats: message.data }
        });
      }
    },
    onConnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'system', state: WS_STATES.CONNECTED }
      });
      
      // Request initial stats
      systemWS.getStats();
    },
    onDisconnect: () => {
      dispatch({
        type: WS_ACTIONS.SET_CONNECTION_STATE,
        payload: { endpoint: 'system', state: WS_STATES.DISCONNECTED }
      });
    },
    onError: (error) => {
      dispatch({
        type: WS_ACTIONS.SET_ERROR,
        payload: { endpoint: 'system', error }
      });
    }
  });

  // Utility functions
  const clearMessages = useCallback((type) => {
    dispatch({
      type: WS_ACTIONS.CLEAR_MESSAGES,
      payload: { type }
    });
  }, []);

  const subscribeToTopic = useCallback((endpoint, topic) => {
    const connections = { traffic: trafficWS, alerts: alertsWS, system: systemWS };
    const connection = connections[endpoint];
    
    if (connection && connection.isConnected) {
      return connection.subscribe(topic);
    }
    
    console.warn(`Cannot subscribe to topic ${topic}: ${endpoint} connection not available`);
    return false;
  }, [trafficWS, alertsWS, systemWS]);

  const unsubscribeFromTopic = useCallback((endpoint, topic) => {
    const connections = { traffic: trafficWS, alerts: alertsWS, system: systemWS };
    const connection = connections[endpoint];
    
    if (connection && connection.isConnected) {
      return connection.unsubscribe(topic);
    }
    
    return false;
  }, [trafficWS, alertsWS, systemWS]);

  const sendMessage = useCallback((endpoint, message) => {
    const connections = { traffic: trafficWS, alerts: alertsWS, system: systemWS };
    const connection = connections[endpoint];
    
    if (connection && connection.isConnected) {
      return connection.sendMessage(message);
    }
    
    console.warn(`Cannot send message: ${endpoint} connection not available`);
    return false;
  }, [trafficWS, alertsWS, systemWS]);

  const reconnectAll = useCallback(() => {
    trafficWS.connect();
    alertsWS.connect();
    if (token) {
      systemWS.connect();
    }
  }, [trafficWS, alertsWS, systemWS, token]);

  const disconnectAll = useCallback(() => {
    trafficWS.disconnect();
    alertsWS.disconnect();
    systemWS.disconnect();
  }, [trafficWS, alertsWS, systemWS]);

  // Get overall connection status
  const getConnectionStatus = useCallback(() => {
    const connections = {
      traffic: trafficWS.connectionState,
      alerts: alertsWS.connectionState,
      system: systemWS.connectionState
    };
    
    const connectedCount = Object.values(connections).filter(
      state => state === WS_STATES.CONNECTED
    ).length;
    
    const totalConnections = token ? 3 : 2; // System connection only if authenticated
    
    return {
      connections,
      connectedCount,
      totalConnections,
      isFullyConnected: connectedCount === totalConnections,
      hasAnyConnection: connectedCount > 0
    };
  }, [trafficWS.connectionState, alertsWS.connectionState, systemWS.connectionState, token]);

  // Periodic stats update for system connection
  useEffect(() => {
    if (systemWS.isConnected) {
      const interval = setInterval(() => {
        systemWS.getStats();
      }, 30000); // Update stats every 30 seconds
      
      return () => clearInterval(interval);
    }
  }, [systemWS.isConnected, systemWS.getStats]);

  const contextValue = {
    // State
    messages: state.messages,
    connectionStates: state.connectionStates,
    errors: state.errors,
    stats: state.stats,
    
    // Connection objects
    connections: {
      traffic: trafficWS,
      alerts: alertsWS,
      system: systemWS
    },
    
    // Utility functions
    clearMessages,
    subscribeToTopic,
    unsubscribeFromTopic,
    sendMessage,
    reconnectAll,
    disconnectAll,
    getConnectionStatus,
    
    // Connection status helpers
    isTrafficConnected: trafficWS.isConnected,
    isAlertsConnected: alertsWS.isConnected,
    isSystemConnected: systemWS.isConnected,
    
    // Error states
    trafficError: trafficWS.error,
    alertsError: alertsWS.error,
    systemError: systemWS.error
  };

  return (
    <WebSocketContext.Provider value={contextValue}>
      {children}
    </WebSocketContext.Provider>
  );
};

/**
 * Hook to use WebSocket context
 */
export const useWebSocketContext = () => {
  const context = useContext(WebSocketContext);
  
  if (!context) {
    throw new Error('useWebSocketContext must be used within a WebSocketProvider');
  }
  
  return context;
};

export default WebSocketContext;