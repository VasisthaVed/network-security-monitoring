import React from 'react';
import { Box, Typography, Paper } from '@mui/material';

const ThreatsPage = () => {
  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Threats
      </Typography>
      <Paper sx={{ p: 3 }}>
        <Typography variant="body1">
          Threats dashboard will be implemented here. This will display detected threats and their details.
        </Typography>
      </Paper>
    </Box>
  );
};

export default ThreatsPage;
