import { api } from '../client';

export const threatsService = {
  // Get threat detections
  getThreats: async (params = {}) => {
    const response = await api.get('/threats', { params });
    return response.data;
  },

  // Get threat by ID
  getThreat: async (threatId) => {
    const response = await api.get(`/threats/${threatId}`);
    return response.data;
  },

  // Get threat statistics
  getThreatStats: async (timeRange = '24h') => {
    const response = await api.get('/threats/stats', {
      params: { time_range: timeRange }
    });
    return response.data;
  },

  // Get threat intelligence feeds
  getThreatIntel: async () => {
    const response = await api.get('/threats/intelligence');
    return response.data;
  },

  // Update threat intelligence
  updateThreatIntel: async () => {
    const response = await api.post('/threats/intelligence/update');
    return response.data;
  },

  // Get ML model status
  getModelStatus: async () => {
    const response = await api.get('/threats/model/status');
    return response.data;
  },

  // Retrain ML model
  retrainModel: async (trainingData) => {
    const response = await api.post('/threats/model/retrain', trainingData);
    return response.data;
  },

  // Get threat map data
  getThreatMapData: async (params = {}) => {
    const response = await api.get('/threats/map', { params });
    return response.data;
  },
};

export default threatsService;