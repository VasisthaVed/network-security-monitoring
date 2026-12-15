import { api } from '../client';

export const networkService = {
  // Get network traffic data
  getTrafficData: async (params = {}) => {
    const response = await api.get('/network/traffic', { params });
    return response.data;
  },

  // Get network devices
  getDevices: async () => {
    const response = await api.get('/network/devices');
    return response.data;
  },

  // Get network interfaces
  getInterfaces: async () => {
    const response = await api.get('/network/interfaces');
    return response.data;
  },

  // Get network statistics
  getNetworkStats: async (timeRange = '1h') => {
    const response = await api.get('/network/stats', {
      params: { time_range: timeRange }
    });
    return response.data;
  },

  // Start network monitoring
  startMonitoring: async (interfaceName) => {
    const response = await api.post('/network/monitoring/start', {
      interface: interfaceName
    });
    return response.data;
  },

  // Stop network monitoring
  stopMonitoring: async () => {
    const response = await api.post('/network/monitoring/stop');
    return response.data;
  },

  // Get monitoring status
  getMonitoringStatus: async () => {
    const response = await api.get('/network/monitoring/status');
    return response.data;
  },
};

export default networkService;