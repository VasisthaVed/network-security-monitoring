// API Configuration
const API_CONFIG = {
  // Base URL for API requests
  BASE_URL: process.env.REACT_APP_API_URL || 'http://localhost:8000',
  
  // API version prefix
  API_PREFIX: '/api/v1',
  
  // Request timeout in milliseconds
  TIMEOUT: 30000,
  
  // Retry configuration
  RETRY: {
    attempts: 3,
    delay: 1000, // Initial delay in ms
    backoff: 2,  // Exponential backoff multiplier
  },
  
  // WebSocket configuration
  WEBSOCKET: {
    url: process.env.REACT_APP_WS_URL || 'ws://localhost:8000',
    reconnectInterval: 5000,
    maxReconnectAttempts: 10,
  },
};

// Get full API URL
export const getApiUrl = (endpoint = '') => {
  const baseUrl = API_CONFIG.BASE_URL.replace(/\/$/, '');
  const prefix = API_CONFIG.API_PREFIX;
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
  return `${baseUrl}${prefix}${cleanEndpoint}`;
};

// Get WebSocket URL
export const getWebSocketUrl = () => {
  return API_CONFIG.WEBSOCKET.url;
};

export default API_CONFIG;