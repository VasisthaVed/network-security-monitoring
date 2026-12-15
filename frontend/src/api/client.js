import axios from 'axios';
import API_CONFIG, { getApiUrl } from './config';

// Create axios instance with default configuration
const apiClient = axios.create({
  baseURL: getApiUrl(),
  timeout: API_CONFIG.TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
  withCredentials: true,
});

// Request interceptor for adding auth tokens and logging
apiClient.interceptors.request.use(
  (config) => {
    // Add timestamp for request tracking
    config.metadata = { startTime: new Date() };
    
    // Add auth token if available
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    // Log request in development
    if (process.env.NODE_ENV === 'development') {
      console.log(`🚀 API Request: ${config.method?.toUpperCase()} ${config.url}`, {
        data: config.data,
        params: config.params,
      });
    }
    
    return config;
  },
  (error) => {
    console.error('❌ Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for error handling and logging
apiClient.interceptors.response.use(
  (response) => {
    // Calculate request duration
    const duration = new Date() - response.config.metadata.startTime;
    
    // Log response in development
    if (process.env.NODE_ENV === 'development') {
      console.log(`✅ API Response: ${response.config.method?.toUpperCase()} ${response.config.url} (${duration}ms)`, {
        status: response.status,
        data: response.data,
      });
    }
    
    return response;
  },
  async (error) => {
    const originalRequest = error.config;
    
    // Calculate request duration if available
    const duration = originalRequest?.metadata?.startTime 
      ? new Date() - originalRequest.metadata.startTime 
      : 'unknown';
    
    // Log error in development
    if (process.env.NODE_ENV === 'development') {
      console.error(`❌ API Error: ${originalRequest?.method?.toUpperCase()} ${originalRequest?.url} (${duration}ms)`, {
        status: error.response?.status,
        message: error.message,
        data: error.response?.data,
      });
    }
    
    // Handle specific error cases
    if (error.response) {
      // Server responded with error status
      const { status, data } = error.response;
      
      switch (status) {
        case 401:
          // Unauthorized - clear auth token and redirect to login
          localStorage.removeItem('authToken');
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
          break;
          
        case 403:
          // Forbidden - show access denied message
          console.warn('Access denied to resource');
          break;
          
        case 404:
          // Not found - handle gracefully
          console.warn('Resource not found');
          break;
          
        case 429:
          // Rate limited - implement retry with backoff
          if (!originalRequest._retryCount) {
            originalRequest._retryCount = 0;
          }
          
          if (originalRequest._retryCount < API_CONFIG.RETRY.attempts) {
            originalRequest._retryCount++;
            const delay = API_CONFIG.RETRY.delay * Math.pow(API_CONFIG.RETRY.backoff, originalRequest._retryCount - 1);
            
            console.log(`Rate limited. Retrying in ${delay}ms... (attempt ${originalRequest._retryCount})`);
            
            await new Promise(resolve => setTimeout(resolve, delay));
            return apiClient(originalRequest);
          }
          break;
          
        case 500:
        case 502:
        case 503:
        case 504:
          // Server errors - implement retry logic
          if (!originalRequest._retryCount) {
            originalRequest._retryCount = 0;
          }
          
          if (originalRequest._retryCount < API_CONFIG.RETRY.attempts) {
            originalRequest._retryCount++;
            const delay = API_CONFIG.RETRY.delay * Math.pow(API_CONFIG.RETRY.backoff, originalRequest._retryCount - 1);
            
            console.log(`Server error ${status}. Retrying in ${delay}ms... (attempt ${originalRequest._retryCount})`);
            
            await new Promise(resolve => setTimeout(resolve, delay));
            return apiClient(originalRequest);
          }
          break;
      }
      
      // Create standardized error object
      const apiError = new Error(data?.message || `HTTP ${status} Error`);
      apiError.status = status;
      apiError.code = data?.error_code || 'API_ERROR';
      apiError.details = data?.details || {};
      apiError.response = error.response;
      
      return Promise.reject(apiError);
    } else if (error.request) {
      // Network error - no response received
      if (!originalRequest._retryCount) {
        originalRequest._retryCount = 0;
      }
      
      if (originalRequest._retryCount < API_CONFIG.RETRY.attempts) {
        originalRequest._retryCount++;
        const delay = API_CONFIG.RETRY.delay * Math.pow(API_CONFIG.RETRY.backoff, originalRequest._retryCount - 1);
        
        console.log(`Network error. Retrying in ${delay}ms... (attempt ${originalRequest._retryCount})`);
        
        await new Promise(resolve => setTimeout(resolve, delay));
        return apiClient(originalRequest);
      }
      
      // Create network error
      const networkError = new Error('Network error - please check your connection');
      networkError.code = 'NETWORK_ERROR';
      networkError.isNetworkError = true;
      
      return Promise.reject(networkError);
    } else {
      // Request setup error
      const setupError = new Error(error.message || 'Request setup error');
      setupError.code = 'REQUEST_SETUP_ERROR';
      
      return Promise.reject(setupError);
    }
  }
);

// API methods
export const api = {
  // GET request
  get: (url, config = {}) => apiClient.get(url, config),
  
  // POST request
  post: (url, data = {}, config = {}) => apiClient.post(url, data, config),
  
  // PUT request
  put: (url, data = {}, config = {}) => apiClient.put(url, data, config),
  
  // PATCH request
  patch: (url, data = {}, config = {}) => apiClient.patch(url, data, config),
  
  // DELETE request
  delete: (url, config = {}) => apiClient.delete(url, config),
  
  // Upload file
  upload: (url, file, onProgress = null) => {
    const formData = new FormData();
    formData.append('file', file);
    
    return apiClient.post(url, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress: onProgress ? (progressEvent) => {
        const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percentCompleted);
      } : undefined,
    });
  },
  
  // Download file
  download: (url, filename = null) => {
    return apiClient.get(url, {
      responseType: 'blob',
    }).then(response => {
      // Create blob link to download
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      
      // Get filename from response headers or use provided filename
      const contentDisposition = response.headers['content-disposition'];
      const filenameMatch = contentDisposition && contentDisposition.match(/filename="(.+)"/);
      const downloadFilename = filename || (filenameMatch ? filenameMatch[1] : 'download');
      
      link.setAttribute('download', downloadFilename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      return response;
    });
  },
};

// Health check function
export const checkApiHealth = async () => {
  try {
    // Health endpoint is at the root, not under /api/v1 prefix
    const rootUrl = getApiUrl().replace(/\/api\/v1\/?$/, '');
    const response = await axios.get(`${rootUrl}/health`);
    return {
      isHealthy: true,
      status: response.data.status,
      timestamp: response.data.timestamp,
    };
  } catch (error) {
    return {
      isHealthy: false,
      error: error.message,
      code: error.code || 'HEALTH_CHECK_FAILED',
    };
  }
};

// Get system status
export const getSystemStatus = async () => {
  try {
    // Detailed health endpoint is at the root
    const rootUrl = getApiUrl().replace(/\/api\/v1\/?$/, '');
    const response = await axios.get(`${rootUrl}/health/detailed`);
    return response.data;
  } catch (error) {
    throw error;
  }
};

export default apiClient;