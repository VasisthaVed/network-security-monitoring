import { api } from '../client';

export const healthService = {
  // Get basic health status
  getHealth: async () => {
    const response = await api.get('/health');
    return response.data;
  },

  // Get detailed system health
  getDetailedHealth: async () => {
    const response = await api.get('/health/detailed');
    return response.data;
  },

  // Get configuration status
  getConfigStatus: async () => {
    const response = await api.get('/config/status');
    return response.data;
  },

  // Validate configuration
  validateConfig: async () => {
    const response = await api.get('/config/validate');
    return response.data;
  },
};

export default healthService;