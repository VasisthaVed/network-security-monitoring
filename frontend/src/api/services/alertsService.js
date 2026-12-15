import { api } from '../client';

export const alertsService = {
  // Get all alerts with optional filtering
  getAlerts: async (params = {}) => {
    const response = await api.get('/alerts', { params });
    return response.data;
  },

  // Get alert by ID
  getAlert: async (alertId) => {
    const response = await api.get(`/alerts/${alertId}`);
    return response.data;
  },

  // Create new alert
  createAlert: async (alertData) => {
    const response = await api.post('/alerts', alertData);
    return response.data;
  },

  // Update alert
  updateAlert: async (alertId, alertData) => {
    const response = await api.put(`/alerts/${alertId}`, alertData);
    return response.data;
  },

  // Delete alert
  deleteAlert: async (alertId) => {
    const response = await api.delete(`/alerts/${alertId}`);
    return response.data;
  },

  // Mark alert as resolved
  resolveAlert: async (alertId) => {
    const response = await api.patch(`/alerts/${alertId}/resolve`);
    return response.data;
  },

  // Get alert statistics
  getAlertStats: async (timeRange = '24h') => {
    const response = await api.get('/alerts/stats', { 
      params: { time_range: timeRange } 
    });
    return response.data;
  },
};

export default alertsService;