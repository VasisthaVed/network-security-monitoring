import React from 'react';
import { Box, Typography, Paper, Button, Grid } from '@mui/material';

const SimulationPage = () => {
  const handleRunSimulation = (type) => {
    console.log(`Running ${type} simulation`);
    // Will be implemented to trigger simulation
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Threat Simulation
      </Typography>
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="body1" paragraph>
          Run simulated network attacks to test the detection capabilities of the system.
        </Typography>
        
        <Grid container spacing={3}>
          <Grid item xs={12} md={6} lg={4}>
            <Paper sx={{ p: 2, height: '100%' }}>
              <Typography variant="h6" gutterBottom>Port Scan</Typography>
              <Typography variant="body2" color="text.secondary" paragraph>
                Simulates a network port scanning attack to test intrusion detection.
              </Typography>
              <Button 
                variant="contained" 
                color="primary"
                onClick={() => handleRunSimulation('port_scan')}
                fullWidth
              >
                Run Port Scan
              </Button>
            </Paper>
          </Grid>
          
          <Grid item xs={12} md={6} lg={4}>
            <Paper sx={{ p: 2, height: '100%' }}>
              <Typography variant="h6" gutterBottom>DDoS Attack</Typography>
              <Typography variant="body2" color="text.secondary" paragraph>
                Simulates a distributed denial of service attack.
              </Typography>
              <Button 
                variant="contained" 
                color="secondary"
                onClick={() => handleRunSimulation('ddos')}
                fullWidth
              >
                Run DDoS Simulation
              </Button>
            </Paper>
          </Grid>
          
          <Grid item xs={12} md={6} lg={4}>
            <Paper sx={{ p: 2, height: '100%' }}>
              <Typography variant="h6" gutterBottom>Malware Traffic</Typography>
              <Typography variant="body2" color="text.secondary" paragraph>
                Simulates malware communication patterns.
              </Typography>
              <Button 
                variant="contained" 
                color="warning"
                onClick={() => handleRunSimulation('malware')}
                fullWidth
              >
                Run Malware Simulation
              </Button>
            </Paper>
          </Grid>
        </Grid>
      </Paper>
      
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" gutterBottom>Simulation Logs</Typography>
        <Box 
          sx={{ 
            backgroundColor: 'background.paper', 
            p: 2, 
            borderRadius: 1,
            fontFamily: 'monospace',
            height: 200,
            overflowY: 'auto'
          }}
        >
          <div>Waiting for simulation to start...</div>
        </Box>
      </Paper>
    </Box>
  );
};

export default SimulationPage;
