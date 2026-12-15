import React from 'react';
import {
  Box,
  Typography,
  Chip,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  CircularProgress,
  Alert,
  Button,
} from '@mui/material';
import {
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import { useApiWithNotifications } from '../../hooks/useApiWithNotifications';
import { healthService } from '../../api';
import LoadingSpinner from '../Loading/LoadingSpinner';
import { useWebSocketContext } from '../../contexts/WebSocketContext';
import { WS_STATES } from '../../hooks/useWebSocket';

const SystemStatus = () => {
  const {
    data: systemHealth,
    loading,
    error,
    retry,
    execute: checkHealth,
  } = useApiWithNotifications(
    healthService.getDetailedHealth,
    {
      immediate: true,
      showErrorNotification: false, // We'll handle errors in the UI
      retryAttempts: 3,
      retryDelay: 2000,
    }
  );

  const { getConnectionStatus, connections } = useWebSocketContext();

  const getStatusIcon = (status) => {
    switch (status) {
      case 'healthy':
      case 'up':
        return <CheckCircleIcon color="success" />;
      case 'degraded':
      case 'warning':
        return <WarningIcon color="warning" />;
      case 'unhealthy':
      case 'down':
      case 'error':
        return <ErrorIcon color="error" />;
      default:
        return <CircularProgress size={20} />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'healthy':
      case 'up':
        return 'success';
      case 'degraded':
      case 'warning':
        return 'warning';
      case 'unhealthy':
      case 'down':
      case 'error':
        return 'error';
      default:
        return 'default';
    }
  };

  if (loading && !systemHealth) {
    return <LoadingSpinner message="Checking system status..." />;
  }

  if (error && !systemHealth) {
    return (
      <Box>
        <Alert 
          severity="error" 
          action={
            <Button
              color="inherit"
              size="small"
              onClick={retry}
              startIcon={<RefreshIcon />}
            >
              Retry
            </Button>
          }
        >
          Failed to load system status: {error.message}
        </Alert>
      </Box>
    );
  }

  if (!systemHealth) {
    return (
      <Box>
        <Typography variant="body2" color="text.secondary">
          No system status data available
        </Typography>
      </Box>
    );
  }

  const services = systemHealth.services || {};
  const overallStatus = systemHealth.overall_status || 'unknown';
  const wsStatus = getConnectionStatus();

  // Convert WebSocket states to service status format
  const wsServices = {
    'websocket_traffic': {
      status: connections.traffic.connectionState === WS_STATES.CONNECTED ? 'up' : 'down',
      response_time: null,
      error_message: connections.traffic.error?.message,
      last_check: new Date().toISOString()
    },
    'websocket_alerts': {
      status: connections.alerts.connectionState === WS_STATES.CONNECTED ? 'up' : 'down',
      response_time: null,
      error_message: connections.alerts.error?.message,
      last_check: new Date().toISOString()
    },
    'websocket_system': {
      status: connections.system.connectionState === WS_STATES.CONNECTED ? 'up' : 'down',
      response_time: null,
      error_message: connections.system.error?.message,
      last_check: new Date().toISOString()
    }
  };

  // Combine API services with WebSocket services
  const allServices = { ...services, ...wsServices };

  return (
    <Box>
      {/* Overall Status */}
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
        <Box display="flex" alignItems="center" gap={1}>
          {getStatusIcon(overallStatus)}
          <Typography variant="subtitle1">
            System Status
          </Typography>
        </Box>
        <Box display="flex" alignItems="center" gap={1}>
          <Chip
            label={overallStatus.toUpperCase()}
            color={getStatusColor(overallStatus)}
            size="small"
          />
          <Button
            size="small"
            onClick={checkHealth}
            disabled={loading}
            startIcon={loading ? <CircularProgress size={16} /> : <RefreshIcon />}
          >
            Refresh
          </Button>
        </Box>
      </Box>

      {/* Service Status List */}
      <List dense>
        {Object.entries(allServices).map(([serviceName, serviceStatus]) => (
          <ListItem key={serviceName} divider>
            <ListItemIcon>
              {getStatusIcon(serviceStatus.status)}
            </ListItemIcon>
            <ListItemText
              primary={
                <Box display="flex" alignItems="center" justifyContent="space-between">
                  <Typography variant="body2" sx={{ textTransform: 'capitalize' }}>
                    {serviceName.replace('_', ' ')}
                  </Typography>
                  <Chip
                    label={serviceStatus.status?.toUpperCase() || 'UNKNOWN'}
                    color={getStatusColor(serviceStatus.status)}
                    size="small"
                    variant="outlined"
                  />
                </Box>
              }
              secondary={
                <Box>
                  {serviceStatus.response_time && (
                    <Typography variant="caption" color="text.secondary">
                      Response time: {serviceStatus.response_time}ms
                    </Typography>
                  )}
                  {serviceStatus.error_message && (
                    <Typography variant="caption" color="error" display="block">
                      Error: {serviceStatus.error_message}
                    </Typography>
                  )}
                  {serviceStatus.last_check && (
                    <Typography variant="caption" color="text.secondary" display="block">
                      Last check: {new Date(serviceStatus.last_check).toLocaleTimeString()}
                    </Typography>
                  )}
                </Box>
              }
            />
          </ListItem>
        ))}
      </List>

      {/* Last Updated */}
      {systemHealth.timestamp && (
        <Box mt={2}>
          <Typography variant="caption" color="text.secondary">
            Last updated: {new Date(systemHealth.timestamp).toLocaleString()}
          </Typography>
        </Box>
      )}
    </Box>
  );
};

export default SystemStatus;