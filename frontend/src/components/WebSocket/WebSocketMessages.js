import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Paper,
  Typography,
  List,
  ListItem,
  ListItemText,
  Chip,
  IconButton,
  Tooltip,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Switch,
  FormControlLabel,
  Badge
} from '@mui/material';
import {
  Clear as ClearIcon,
  Pause as PauseIcon,
  PlayArrow as PlayIcon,
  FilterList as FilterIcon
} from '@mui/icons-material';
import { useWebSocketContext } from '../../contexts/WebSocketContext';

const getMessageTypeColor = (type) => {
  switch (type) {
    case 'security_alert':
      return 'error';
    case 'threat_detection':
      return 'warning';
    case 'traffic_data':
      return 'info';
    case 'system_status_update':
      return 'success';
    case 'connection_established':
      return 'success';
    case 'error':
      return 'error';
    default:
      return 'default';
  }
};

const formatTimestamp = (timestamp) => {
  try {
    const date = new Date(timestamp);
    return date.toLocaleTimeString();
  } catch {
    return timestamp;
  }
};

const WebSocketMessages = ({ 
  messageType = 'general', 
  maxMessages = 50,
  showControls = true,
  height = 400 
}) => {
  const { messages, clearMessages } = useWebSocketContext();
  const [isPaused, setIsPaused] = useState(false);
  const [autoScroll, setAutoScroll] = useState(true);
  const [filterType, setFilterType] = useState('all');
  const [displayMessages, setDisplayMessages] = useState([]);
  
  const listRef = useRef(null);
  const messagesEndRef = useRef(null);

  const currentMessages = messages[messageType] || [];

  // Filter and update display messages
  useEffect(() => {
    if (!isPaused) {
      let filtered = currentMessages;
      
      if (filterType !== 'all') {
        filtered = currentMessages.filter(msg => msg.type === filterType);
      }
      
      setDisplayMessages(filtered.slice(-maxMessages));
    }
  }, [currentMessages, isPaused, filterType, maxMessages]);

  // Auto-scroll to bottom
  useEffect(() => {
    if (autoScroll && messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [displayMessages, autoScroll]);

  // Get unique message types for filter
  const messageTypes = [...new Set(currentMessages.map(msg => msg.type))];

  const handleClear = () => {
    clearMessages(messageType);
  };

  const handlePauseToggle = () => {
    setIsPaused(!isPaused);
  };

  const renderMessageContent = (message) => {
    const { type, data, timestamp, endpoint, severity, risk_level } = message;
    
    let primaryText = type || 'Unknown Message';
    let secondaryText = '';
    
    if (data) {
      if (typeof data === 'string') {
        secondaryText = data;
      } else if (typeof data === 'object') {
        // Handle different data types
        if (data.message) {
          secondaryText = data.message;
        } else if (data.alert_type) {
          secondaryText = `Alert: ${data.alert_type}`;
        } else if (data.bytes_sent !== undefined) {
          secondaryText = `Traffic: ${data.bytes_sent} bytes sent, ${data.bytes_received} bytes received`;
        } else {
          secondaryText = JSON.stringify(data, null, 2);
        }
      }
    }
    
    return (
      <ListItemText
        primary={
          <Box display="flex" alignItems="center" gap={1}>
            <Typography variant="body2" component="span">
              {primaryText}
            </Typography>
            {severity && (
              <Chip 
                label={severity} 
                size="small" 
                color={getMessageTypeColor(type)}
                variant="outlined"
              />
            )}
            {risk_level && (
              <Chip 
                label={`Risk: ${risk_level}`} 
                size="small" 
                color={getMessageTypeColor(type)}
                variant="outlined"
              />
            )}
            <Typography variant="caption" color="text.secondary">
              {formatTimestamp(timestamp)}
            </Typography>
          </Box>
        }
        secondary={
          <Typography 
            variant="body2" 
            color="text.secondary"
            sx={{ 
              wordBreak: 'break-word',
              whiteSpace: 'pre-wrap',
              maxHeight: '100px',
              overflow: 'auto'
            }}
          >
            {secondaryText}
          </Typography>
        }
      />
    );
  };

  return (
    <Paper sx={{ height, display: 'flex', flexDirection: 'column' }}>
      {showControls && (
        <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
          <Box display="flex" alignItems="center" justifyContent="space-between" mb={1}>
            <Typography variant="h6">
              WebSocket Messages
              <Badge 
                badgeContent={displayMessages.length} 
                color="primary" 
                sx={{ ml: 1 }}
              />
            </Typography>
            
            <Box display="flex" alignItems="center" gap={1}>
              <Tooltip title={isPaused ? "Resume updates" : "Pause updates"}>
                <IconButton size="small" onClick={handlePauseToggle}>
                  {isPaused ? <PlayIcon /> : <PauseIcon />}
                </IconButton>
              </Tooltip>
              
              <Tooltip title="Clear messages">
                <IconButton size="small" onClick={handleClear}>
                  <ClearIcon />
                </IconButton>
              </Tooltip>
            </Box>
          </Box>
          
          <Box display="flex" alignItems="center" gap={2}>
            <FormControl size="small" sx={{ minWidth: 120 }}>
              <InputLabel>Filter</InputLabel>
              <Select
                value={filterType}
                label="Filter"
                onChange={(e) => setFilterType(e.target.value)}
              >
                <MenuItem value="all">All Messages</MenuItem>
                {messageTypes.map(type => (
                  <MenuItem key={type} value={type}>
                    {type}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            
            <FormControlLabel
              control={
                <Switch
                  checked={autoScroll}
                  onChange={(e) => setAutoScroll(e.target.checked)}
                  size="small"
                />
              }
              label="Auto-scroll"
            />
            
            {isPaused && (
              <Chip 
                label="PAUSED" 
                color="warning" 
                size="small" 
                variant="outlined"
              />
            )}
          </Box>
        </Box>
      )}
      
      <Box sx={{ flex: 1, overflow: 'auto' }} ref={listRef}>
        {displayMessages.length === 0 ? (
          <Box 
            display="flex" 
            alignItems="center" 
            justifyContent="center" 
            height="100%"
            color="text.secondary"
          >
            <Typography variant="body2">
              {isPaused ? 'Updates paused' : 'No messages yet'}
            </Typography>
          </Box>
        ) : (
          <List dense>
            {displayMessages.map((message, index) => (
              <ListItem 
                key={message.id || index}
                sx={{ 
                  borderBottom: index < displayMessages.length - 1 ? 1 : 0,
                  borderColor: 'divider'
                }}
              >
                {renderMessageContent(message)}
              </ListItem>
            ))}
            <div ref={messagesEndRef} />
          </List>
        )}
      </Box>
    </Paper>
  );
};

export default WebSocketMessages;