import React from 'react';
import { 
  Box, 
  Typography, 
  Button, 
  Paper, 
  Alert, 
  AlertTitle,
  CircularProgress
} from '@mui/material';
import { 
  CloudOff as CloudOffIcon,
  Refresh as RefreshIcon,
  Settings as SettingsIcon,
  Warning as WarningIcon
} from '@mui/icons-material';
import { checkApiHealth } from '../../api';

class ApiErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      isCheckingHealth: false,
      apiHealth: null,
      retryCount: 0,
    };
  }

  static getDerivedStateFromError(error) {
    // Check if this is an API-related error
    if (error.isNetworkError || error.code === 'NETWORK_ERROR' || error.status >= 500) {
      return { hasError: true };
    }
    
    // Let other error boundaries handle non-API errors
    throw error;
  }

  componentDidCatch(error, errorInfo) {
    console.error('ApiErrorBoundary caught an API error:', error, errorInfo);
    
    this.setState({ error });
    
    // Check API health when an error occurs
    this.checkApiHealth();
  }

  checkApiHealth = async () => {
    this.setState({ isCheckingHealth: true });
    
    try {
      const health = await checkApiHealth();
      this.setState({ 
        apiHealth: health,
        isCheckingHealth: false 
      });
    } catch (error) {
      this.setState({ 
        apiHealth: { isHealthy: false, error: error.message },
        isCheckingHealth: false 
      });
    }
  };

  handleRetry = () => {
    this.setState(prevState => ({
      hasError: false,
      error: null,
      apiHealth: null,
      retryCount: prevState.retryCount + 1,
    }));
  };

  handleCheckHealth = () => {
    this.checkApiHealth();
  };

  getErrorMessage = () => {
    const { error } = this.state;
    
    if (error?.isNetworkError) {
      return 'Unable to connect to the server. Please check your internet connection.';
    }
    
    if (error?.status >= 500) {
      return 'The server is experiencing issues. Please try again in a few moments.';
    }
    
    if (error?.status === 404) {
      return 'The requested resource was not found.';
    }
    
    if (error?.status === 403) {
      return 'You do not have permission to access this resource.';
    }
    
    if (error?.status === 401) {
      return 'Your session has expired. Please log in again.';
    }
    
    return error?.message || 'An unexpected error occurred while communicating with the server.';
  };

  getErrorSeverity = () => {
    const { error } = this.state;
    
    if (error?.isNetworkError || error?.status >= 500) {
      return 'error';
    }
    
    if (error?.status === 404 || error?.status === 403) {
      return 'warning';
    }
    
    return 'info';
  };

  render() {
    if (this.state.hasError) {
      const { error, isCheckingHealth, apiHealth, retryCount } = this.state;
      const errorMessage = this.getErrorMessage();
      const severity = this.getErrorSeverity();

      return (
        <Box
          display="flex"
          flexDirection="column"
          alignItems="center"
          justifyContent="center"
          minHeight="300px"
          p={3}
        >
          <Paper
            elevation={2}
            sx={{
              p: 4,
              maxWidth: 500,
              width: '100%',
              textAlign: 'center',
            }}
          >
            <CloudOffIcon
              color={severity}
              sx={{ fontSize: 48, mb: 2 }}
            />
            
            <Typography variant="h6" gutterBottom>
              Connection Problem
            </Typography>
            
            <Alert severity={severity} sx={{ mb: 3, textAlign: 'left' }}>
              <AlertTitle>
                {severity === 'error' ? 'Server Error' : 
                 severity === 'warning' ? 'Access Issue' : 'Request Failed'}
              </AlertTitle>
              {errorMessage}
            </Alert>

            {retryCount > 0 && (
              <Alert severity="info" sx={{ mb: 2 }}>
                Retry attempt #{retryCount}
              </Alert>
            )}

            {/* API Health Status */}
            {isCheckingHealth && (
              <Box display="flex" alignItems="center" justifyContent="center" mb={2}>
                <CircularProgress size={20} sx={{ mr: 1 }} />
                <Typography variant="body2">Checking server status...</Typography>
              </Box>
            )}

            {apiHealth && !isCheckingHealth && (
              <Alert 
                severity={apiHealth.isHealthy ? 'success' : 'error'} 
                sx={{ mb: 2 }}
              >
                <AlertTitle>Server Status</AlertTitle>
                {apiHealth.isHealthy 
                  ? 'Server is responding normally' 
                  : `Server is not responding: ${apiHealth.error}`
                }
              </Alert>
            )}

            <Box display="flex" gap={2} justifyContent="center" flexWrap="wrap">
              <Button
                variant="contained"
                startIcon={<RefreshIcon />}
                onClick={this.handleRetry}
                color="primary"
              >
                Try Again
              </Button>
              
              <Button
                variant="outlined"
                startIcon={<SettingsIcon />}
                onClick={this.handleCheckHealth}
                disabled={isCheckingHealth}
              >
                Check Status
              </Button>
            </Box>

            {/* Additional help for network errors */}
            {error?.isNetworkError && (
              <Box mt={3} p={2} bgcolor="grey.50" borderRadius={1}>
                <Typography variant="body2" color="text.secondary">
                  <strong>Troubleshooting tips:</strong>
                  <br />• Check your internet connection
                  <br />• Verify the server is running
                  <br />• Check if a firewall is blocking the connection
                  <br />• Try refreshing the page
                </Typography>
              </Box>
            )}
          </Paper>
        </Box>
      );
    }

    return this.props.children;
  }
}

export default ApiErrorBoundary;