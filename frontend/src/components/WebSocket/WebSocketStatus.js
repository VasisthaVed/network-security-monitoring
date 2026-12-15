import React, { useState } from 'react';
import {
  Box,
  Chip,
  IconButton,
  Tooltip,
  Popover,
  Typography,
  List,
  ListItem,
  ListItemIcon,
  ListItemText,
  Button,
  Divider,
  Alert
} from '@mui/material';
import {
  Wifi as WifiIcon,
  WifiOff as WifiOffIcon,
  Refresh as RefreshIcon,
  Info as InfoIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  Warning as WarningIcon,
  HourglassEmpty as HourglassIcon
} from '@mui/icons-material';
import { useWebSocketContext } from '../../contexts/WebSocketContext';
import { WS_STATES } from '../../hooks/useWebSocket';

const getStatusColor = (state) => {
  switch (state) {
    case WS_STATES.CONNECTED:
      return 'success';
    case WS_STATES.CONNECTING:
    case WS_STATES.RECONNECTING:
      return 'warning';
    case WS_STATES.ERROR:
      return 'error';
    case WS_STATES.DISCONNECTED:
    case WS_STATES.CLOSED:
    default:
      return 'default';
  }
};

const getStatusIcon = (state) => {
  switch (state) {
    case WS_STATES.CONNECTED:
      return <CheckCircleIcon fontSize="small" />;
    case WS_STATES.CONNECTING:
    case WS_STATES.RECONNECTING:
      return <HourglassIcon fontSize="small" />;
    case WS_STATES.ERROR:
      return <ErrorIcon fontSize="small" />;
    case WS_STATES.DISCONNECTED:
    case WS_STATES.CLOSED:
    default:
      return <WifiOffIcon fontSize="small" />;
  }
};

const formatConnectionState = (state) => {
  switch (state) {
    case WS_STATES.CONNECTED:
      return 'Connected';
    case WS_STATES.CONNECTING:
      return 'Connecting';
    case WS_STATES.RECONNECTING:
      return 'Reconnecting';
    case WS_STATES.ERROR:
      return 'Error';
    case WS_STATES.DISCONNECTED:
      return 'Disconnected';
    case WS_STATES.CLOSED:
      return 'Closed';
    default:
      return 'Unknown';
  }
};

const WebSocketStatus = ({ showDetails = true, compact = false }) => {
  const {
    connections,
    getConnectionStatus,
    reconnectAll,
    stats,
    trafficError,
    alertsError,
    systemError
  } = useWebSocketContext();

  const [anchorEl, setAnchorEl] = useState(null);
  const open = Boolean(anchorEl);

  const connectionStatus = getConnectionStatus();
  const { connectedCount, totalConnections, isFullyConnected, hasAnyConnection } = connectionStatus;

  const handleClick = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleReconnect = () => {
    reconnectAll();
    handleClose();
  };

  // Main status indicator
  const getMainStatus = () => {
    if (isFullyConnected) {
      return { color: 'success', icon: <WifiIcon />, label: 'Connected' };
    } else if (hasAnyConnection) {
      return { color: 'warning', icon: <WarningIcon />, label: 'Partial' };
    } else {
      return { color: 'error', icon: <WifiOffIcon />, label: 'Disconnected' };
    }
  };

  const mainStatus = getMainStatus();

  if (compact) {
    return (
      <Tooltip title={`WebSocket: ${connectedCount}/${totalConnections} connected`}>
        <IconButton
          size="small"
          onClick={handleClick}
          color={mainStatus.color}
        >
          {mainStatus.icon}
        </IconButton>
      </Tooltip>
    );
  }

  return (
    <Box display="flex" alignItems="center" gap={1}>
      <Chip
        icon={mainStatus.icon}
        label={showDetails ? `${mainStatus.label} (${connectedCount}/${totalConnections})` : mainStatus.label}
        color={mainStatus.color}
        variant="outlined"
        size="small"
        onClick={handleClick}
        clickable
      />
      
      {showDetails && (
        <Tooltip title="Reconnect all connections">
          <IconButton size="small" onClick={handleReconnect}>
            <RefreshIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      )}

      <Popover
        open={open}
        anchorEl={anchorEl}
        onClose={handleClose}
        anchorOrigin={{
          vertical: 'bottom',
          horizontal: 'left',
        }}
        transformOrigin={{
          vertical: 'top',
          horizontal: 'left',
        }}
      >
        <Box sx={{ p: 2, minWidth: 300, maxWidth: 400 }}>
          <Typography variant="h6" gutterBottom>
            WebSocket Connections
          </Typography>
          
          <List dense>
            <ListItem>
              <ListItemIcon>
                {getStatusIcon(connections.traffic.connectionState)}
              </ListItemIcon>
              <ListItemText
                primary="Network Traffic"
                secondary={`${formatConnectionState(connections.traffic.connectionState)}${
                  connections.traffic.reconnectAttempts > 0 
                    ? ` (${connections.traffic.reconnectAttempts} attempts)` 
                    : ''
                }`}
              />
            </ListItem>
            
            <ListItem>
              <ListItemIcon>
                {getStatusIcon(connections.alerts.connectionState)}
              </ListItemIcon>
              <ListItemText
                primary="Security Alerts"
                secondary={`${formatConnectionState(connections.alerts.connectionState)}${
                  connections.alerts.reconnectAttempts > 0 
                    ? ` (${connections.alerts.reconnectAttempts} attempts)` 
                    : ''
                }`}
              />
            </ListItem>
            
            <ListItem>
              <ListItemIcon>
                {getStatusIcon(connections.system.connectionState)}
              </ListItemIcon>
              <ListItemText
                primary="System Status"
                secondary={`${formatConnectionState(connections.system.connectionState)}${
                  connections.system.reconnectAttempts > 0 
                    ? ` (${connections.system.reconnectAttempts} attempts)` 
                    : ''
                }`}
              />
            </ListItem>
          </List>

          {/* Error Messages */}
          {(trafficError || alertsError || systemError) && (
            <>
              <Divider sx={{ my: 1 }} />
              <Typography variant="subtitle2" color="error" gutterBottom>
                Connection Errors:
              </Typography>
              
              {trafficError && (
                <Alert severity="error" size="small" sx={{ mb: 1 }}>
                  Traffic: {trafficError.message}
                </Alert>
              )}
              
              {alertsError && (
                <Alert severity="error" size="small" sx={{ mb: 1 }}>
                  Alerts: {alertsError.message}
                </Alert>
              )}
              
              {systemError && (
                <Alert severity="error" size="small" sx={{ mb: 1 }}>
                  System: {systemError.message}
                </Alert>
              )}
            </>
          )}

          {/* Connection Statistics */}
          {stats && (
            <>
              <Divider sx={{ my: 1 }} />
              <Typography variant="subtitle2" gutterBottom>
                Connection Statistics:
              </Typography>
              
              <Typography variant="body2" color="text.secondary">
                Total Connections: {stats.total_connections}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Authenticated: {stats.authenticated_connections}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Active Topics: {stats.active_topics}
              </Typography>
            </>
          )}

          <Divider sx={{ my: 1 }} />
          
          <Box display="flex" gap={1}>
            <Button
              size="small"
              variant="outlined"
              startIcon={<RefreshIcon />}
              onClick={handleReconnect}
              fullWidth
            >
              Reconnect All
            </Button>
          </Box>
        </Box>
      </Popover>
    </Box>
  );
};

export default WebSocketStatus;