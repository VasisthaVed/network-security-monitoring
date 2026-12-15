import React from 'react';
import { List, ListItem, ListItemIcon, ListItemText, Typography, Box, Chip } from '@mui/material';
import { styled } from '@mui/material/styles';
import { Warning, Security, Info } from '@mui/icons-material';

const StyledChip = styled(Chip)(({ theme, severity }) => ({
  marginLeft: 'auto',
  ...(severity === 'high' && {
    backgroundColor: theme.palette.error.light,
    color: theme.palette.error.contrastText,
  }),
  ...(severity === 'medium' && {
    backgroundColor: theme.palette.warning.light,
    color: theme.palette.warning.contrastText,
  }),
  ...(severity === 'low' && {
    backgroundColor: theme.palette.info.light,
    color: theme.palette.info.contrastText,
  }),
}));

const getSeverityIcon = (severity) => {
  switch (severity) {
    case 'high':
      return <Warning color="error" />;
    case 'medium':
      return <Warning color="warning" />;
    case 'low':
    default:
      return <Info color="info" />;
  }
};

const AlertSummary = ({ alerts }) => {
  if (!alerts || alerts.length === 0) {
    return (
      <Box textAlign="center" py={2}>
        <Typography variant="body2" color="textSecondary">
          No recent alerts
        </Typography>
      </Box>
    );
  }

  return (
    <List disablePadding>
      {alerts.map((alert) => (
        <ListItem key={alert.id} disableGutters disablePadding sx={{ py: 1 }}>
          <ListItemIcon sx={{ minWidth: 32 }}>
            {getSeverityIcon(alert.severity)}
          </ListItemIcon>
          <ListItemText
            primary={
              <Typography variant="body2" noWrap>
                {alert.title}
              </Typography>
            }
            secondary={
              <Typography variant="caption" color="textSecondary">
                {new Date(alert.time).toLocaleString()}
              </Typography>
            }
          />
          <StyledChip
            label={alert.severity.toUpperCase()}
            size="small"
            severity={alert.severity}
          />
        </ListItem>
      ))}
    </List>
  );
};

export default AlertSummary;
