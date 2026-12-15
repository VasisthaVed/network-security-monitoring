import React from 'react';
import { Grid, Paper, Typography, Box } from '@mui/material';
import { styled } from '@mui/material/styles';
import {
  Timeline,
  TimelineItem,
  TimelineSeparator,
  TimelineConnector,
  TimelineContent,
  TimelineDot,
  TimelineOppositeContent,
} from '@mui/lab';
import {
  Security as SecurityIcon,
  Warning as WarningIcon,
  NetworkCheck as NetworkIcon,
  Timeline as TimelineIcon,
} from '@mui/icons-material';

// Components
import TrafficChart from '../components/Dashboard/TrafficChart';
import ThreatMap from '../components/ThreatMap/ThreatMap';
import AlertSummary from '../components/Dashboard/AlertSummary';
import SystemStatus from '../components/Dashboard/SystemStatus';

const Item = styled(Paper)(({ theme }) => ({
  backgroundColor: theme.palette.background.paper,
  ...theme.typography.body2,
  padding: theme.spacing(2),
  color: theme.palette.text.secondary,
  height: '100%',
  borderRadius: theme.shape.borderRadius,
  boxShadow: theme.shadows[1],
}));

const DashboardPage = () => {
  // Mock data - will be replaced with real data from API
  const recentAlerts = [
    {
      id: 1,
      title: 'Port Scan Detected',
      time: '2023-10-15T14:30:00Z',
      severity: 'high',
    },
    {
      id: 2,
      title: 'Suspicious Login Attempt',
      time: '2023-10-15T14:25:00Z',
      severity: 'medium',
    },
    {
      id: 3,
      title: 'New Device Detected',
      time: '2023-10-15T14:15:00Z',
      severity: 'low',
    },
  ];

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Dashboard
      </Typography>
      
      {/* Summary Cards */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Item>
            <Box display="flex" alignItems="center">
              <Box
                sx={{
                  backgroundColor: 'rgba(25, 118, 210, 0.1)',
                  borderRadius: '50%',
                  width: 48,
                  height: 48,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  mr: 2,
                }}
              >
                <NetworkIcon color="primary" />
              </Box>
              <Box>
                <Typography variant="body2" color="textSecondary">
                  Traffic Today
                </Typography>
                <Typography variant="h5">24.5 GB</Typography>
              </Box>
            </Box>
          </Item>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Item>
            <Box display="flex" alignItems="center">
              <Box
                sx={{
                  backgroundColor: 'rgba(211, 47, 47, 0.1)',
                  borderRadius: '50%',
                  width: 48,
                  height: 48,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  mr: 2,
                }}
              >
                <WarningIcon color="error" />
              </Box>
              <Box>
                <Typography variant="body2" color="textSecondary">
                  Active Alerts
                </Typography>
                <Typography variant="h5">12</Typography>
              </Box>
            </Box>
          </Item>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Item>
            <Box display="flex" alignItems="center">
              <Box
                sx={{
                  backgroundColor: 'rgba(0, 200, 83, 0.1)',
                  borderRadius: '50%',
                  width: 48,
                  height: 48,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  mr: 2,
                }}
              >
                <SecurityIcon color="success" />
              </Box>
              <Box>
                <Typography variant="body2" color="textSecondary">
                  Threats Blocked
                </Typography>
                <Typography variant="h5">47</Typography>
              </Box>
            </Box>
          </Item>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Item>
            <Box display="flex" alignItems="center">
              <Box
                sx={{
                  backgroundColor: 'rgba(255, 171, 0, 0.1)',
                  borderRadius: '50%',
                  width: 48,
                  height: 48,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  mr: 2,
                }}
              >
                <TimelineIcon color="warning" />
              </Box>
              <Box>
                <Typography variant="body2" color="textSecondary">
                  Uptime
                </Typography>
                <Typography variant="h5">99.9%</Typography>
              </Box>
            </Box>
          </Item>
        </Grid>
      </Grid>

      {/* Main Content */}
      <Grid container spacing={3}>
        {/* Left Column */}
        <Grid item xs={12} lg={8}>
          <Grid container spacing={3}>
            <Grid item xs={12}>
              <Item sx={{ height: 400 }}>
                <Typography variant="h6" gutterBottom>
                  Network Traffic
                </Typography>
                <TrafficChart />
              </Item>
            </Grid>
            <Grid item xs={12} md={6}>
              <Item sx={{ height: '100%' }}>
                <Typography variant="h6" gutterBottom>
                  Threat Map
                </Typography>
                <ThreatMap />
              </Item>
            </Grid>
            <Grid item xs={12} md={6}>
              <Item sx={{ height: '100%' }}>
                <Typography variant="h6" gutterBottom>
                  System Status
                </Typography>
                <SystemStatus />
              </Item>
            </Grid>
          </Grid>
        </Grid>

        {/* Right Column */}
        <Grid item xs={12} lg={4}>
          <Item sx={{ mb: 3 }}>
            <Typography variant="h6" gutterBottom>
              Recent Alerts
            </Typography>
            <AlertSummary alerts={recentAlerts} />
          </Item>
          <Item>
            <Typography variant="h6" gutterBottom>
              Activity Timeline
            </Typography>
            <Timeline position="right" sx={{ p: 0, m: 0 }}>
              {recentAlerts.map((alert, index) => (
                <TimelineItem key={alert.id}>
                  <TimelineOppositeContent
                    sx={{ m: 'auto 0' }}
                    variant="body2"
                    color="text.secondary"
                  >
                    {new Date(alert.time).toLocaleTimeString()}
                  </TimelineOppositeContent>
                  <TimelineSeparator>
                    <TimelineDot color={
                      alert.severity === 'high' ? 'error' :
                      alert.severity === 'medium' ? 'warning' : 'success'
                    } />
                    {index < recentAlerts.length - 1 && <TimelineConnector />}
                  </TimelineSeparator>
                  <TimelineContent sx={{ py: '12px', px: 2 }}>
                    <Typography variant="body2">{alert.title}</Typography>
                    <Typography variant="caption" color="text.secondary">
                      {new Date(alert.time).toLocaleDateString()}
                    </Typography>
                  </TimelineContent>
                </TimelineItem>
              ))}
            </Timeline>
          </Item>
        </Grid>
      </Grid>
    </Box>
  );
};

export default DashboardPage;
