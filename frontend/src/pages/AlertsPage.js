import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Button,
  TextField,
  MenuItem,
  Grid,
  Alert,
  Pagination,
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Search as SearchIcon,
} from '@mui/icons-material';
import { usePaginatedApiWithNotifications } from '../hooks/useApiWithNotifications';
import { alertsService } from '../api';
import LoadingSpinner, { LoadingCard } from '../components/Loading/LoadingSpinner';
import { useWebSocketContext } from '../contexts/WebSocketContext';
import { WebSocketMessages } from '../components/WebSocket';

const AlertsPage = () => {
  const [filters, setFilters] = useState({
    severity: '',
    status: '',
    search: '',
  });

  const { isAlertsConnected, messages } = useWebSocketContext();

  const {
    data: alerts,
    loading,
    error,
    page,
    hasMore,
    total,
    refresh,
    loadPage,
  } = usePaginatedApiWithNotifications(
    (params) => alertsService.getAlerts({ ...params, ...filters }),
    {
      pageSize: 10,
      dependencies: [filters],
      showErrorNotifications: true,
    }
  );

  const handleFilterChange = (field, value) => {
    setFilters(prev => ({
      ...prev,
      [field]: value,
    }));
  };

  const getSeverityColor = (severity) => {
    switch (severity?.toLowerCase()) {
      case 'critical':
        return 'error';
      case 'high':
        return 'error';
      case 'medium':
        return 'warning';
      case 'low':
        return 'info';
      default:
        return 'default';
    }
  };

  const getStatusColor = (status) => {
    switch (status?.toLowerCase()) {
      case 'resolved':
        return 'success';
      case 'investigating':
        return 'warning';
      case 'open':
        return 'error';
      default:
        return 'default';
    }
  };

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">
          Security Alerts
        </Typography>
        <Button
          variant="outlined"
          startIcon={loading ? <LoadingSpinner size={20} /> : <RefreshIcon />}
          onClick={refresh}
          disabled={loading}
        >
          Refresh
        </Button>
      </Box>

      {/* Filters */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              label="Search"
              value={filters.search}
              onChange={(e) => handleFilterChange('search', e.target.value)}
              placeholder="Search alerts..."
              InputProps={{
                startAdornment: <SearchIcon color="action" sx={{ mr: 1 }} />,
              }}
            />
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              select
              label="Severity"
              value={filters.severity}
              onChange={(e) => handleFilterChange('severity', e.target.value)}
            >
              <MenuItem value="">All Severities</MenuItem>
              <MenuItem value="critical">Critical</MenuItem>
              <MenuItem value="high">High</MenuItem>
              <MenuItem value="medium">Medium</MenuItem>
              <MenuItem value="low">Low</MenuItem>
            </TextField>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <TextField
              fullWidth
              select
              label="Status"
              value={filters.status}
              onChange={(e) => handleFilterChange('status', e.target.value)}
            >
              <MenuItem value="">All Statuses</MenuItem>
              <MenuItem value="open">Open</MenuItem>
              <MenuItem value="investigating">Investigating</MenuItem>
              <MenuItem value="resolved">Resolved</MenuItem>
            </TextField>
          </Grid>
        </Grid>
      </Paper>

      {/* Real-time Alerts */}
      <Grid container spacing={3} mb={3}>
        <Grid item xs={12} lg={8}>
          {/* Alerts Table will go here */}
        </Grid>
        <Grid item xs={12} lg={4}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6" gutterBottom>
              Real-time Alerts
              <Chip 
                label={isAlertsConnected ? "Connected" : "Disconnected"} 
                color={isAlertsConnected ? "success" : "error"}
                size="small"
                sx={{ ml: 1 }}
              />
            </Typography>
            <WebSocketMessages 
              messageType="alerts" 
              height={300}
              showControls={false}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* Alerts Table */}
      <Paper>
        {loading && !alerts.length ? (
          <LoadingCard message="Loading alerts..." height={400} />
        ) : error && !alerts.length ? (
          <Alert severity="error" sx={{ mb: 3 }}>
            Failed to load alerts: {error.message}
          </Alert>
        ) : (
          <Box>
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Alert ID</TableCell>
                  <TableCell>Title</TableCell>
                  <TableCell>Severity</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Created</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {alerts.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} align="center">
                      <Typography variant="body2" color="text.secondary" py={4}>
                        No alerts found matching your criteria
                      </Typography>
                    </TableCell>
                  </TableRow>
                ) : (
                  alerts.map((alert) => (
                    <TableRow key={alert.id} hover>
                      <TableCell>
                        <Typography variant="body2" fontFamily="monospace">
                          #{alert.id}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {alert.title || 'Untitled Alert'}
                        </Typography>
                        {alert.description && (
                          <Typography variant="caption" color="text.secondary" display="block">
                            {alert.description.substring(0, 100)}
                            {alert.description.length > 100 && '...'}
                          </Typography>
                        )}
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={alert.severity?.toUpperCase() || 'UNKNOWN'}
                          color={getSeverityColor(alert.severity)}
                          size="small"
                        />
                      </TableCell>
                      <TableCell>
                        <Chip
                          label={alert.status?.toUpperCase() || 'UNKNOWN'}
                          color={getStatusColor(alert.status)}
                          size="small"
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">
                          {alert.created_at 
                            ? new Date(alert.created_at).toLocaleDateString()
                            : 'Unknown'
                          }
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          {alert.created_at 
                            ? new Date(alert.created_at).toLocaleTimeString()
                            : ''
                          }
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Button size="small" variant="outlined">
                          View Details
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </TableContainer>

          {/* Pagination */}
          {total > 10 && (
            <Box display="flex" justifyContent="center" p={2}>
              <Pagination
                count={Math.ceil(total / 10)}
                page={page}
                onChange={(event, newPage) => loadPage(newPage)}
                color="primary"
                disabled={loading}
              />
            </Box>
          )}
          </Box>
        )}
      </Paper>
    </Box>
  );
};

export default AlertsPage;
