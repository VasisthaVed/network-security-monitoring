import React, { useState } from 'react';
import {
  Box,
  Typography,
  Paper,
  Tabs,
  Tab,
  TextField,
  FormControlLabel,
  Switch,
  Button,
  Grid,
  Divider,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
} from '@mui/material';
import {
  Save as SaveIcon,
  Add as AddIcon,
  Delete as DeleteIcon,
  Notifications as NotificationsIcon,
  Security as SecurityIcon,
  NetworkCheck as NetworkIcon,
  Storage as StorageIcon,
  Api as ApiIcon,
} from '@mui/icons-material';

function TabPanel(props) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`vertical-tabpanel-${index}`}
      aria-labelledby={`vertical-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          <Typography>{children}</Typography>
        </Box>
      )}
    </div>
  );
}

function a11yProps(index) {
  return {
    id: `vertical-tab-${index}`,
    'aria-controls': `vertical-tabpanel-${index}`,
  };
}

const SettingsPage = () => {
  const [value, setValue] = useState(0);
  const [notifications, setNotifications] = useState({
    emailAlerts: true,
    pushNotifications: true,
    criticalOnly: false,
  });

  const [apiKeys, setApiKeys] = useState([
    { id: 1, name: 'Main API Key', key: 'sk_*****abc123', created: '2023-10-01' },
    { id: 2, name: 'Backup Key', key: 'sk_*****xyz789', created: '2023-10-10' },
  ]);

  const handleChange = (event, newValue) => {
    setValue(newValue);
  };

  const handleNotificationChange = (event) => {
    setNotifications({
      ...notifications,
      [event.target.name]: event.target.checked,
    });
  };

  const handleDeleteApiKey = (id) => {
    setApiKeys(apiKeys.filter(key => key.id !== id));
  };

  const handleAddApiKey = () => {
    const newId = Math.max(0, ...apiKeys.map(k => k.id)) + 1;
    setApiKeys([
      ...apiKeys,
      {
        id: newId,
        name: `New Key ${newId}`,
        key: `sk_*****${Math.random().toString(36).substr(2, 6)}`,
        created: new Date().toISOString().split('T')[0],
      },
    ]);
  };

  return (
    <Box sx={{ display: 'flex', flexGrow: 1, bgcolor: 'background.paper' }}>
      <Tabs
        orientation="vertical"
        variant="scrollable"
        value={value}
        onChange={handleChange}
        aria-label="Settings tabs"
        sx={{ borderRight: 1, borderColor: 'divider', minWidth: 200 }}
      >
        <Tab
          icon={<NotificationsIcon />}
          iconPosition="start"
          label="Notifications"
          {...a11yProps(0)}
        />
        <Tab
          icon={<SecurityIcon />}
          iconPosition="start"
          label="Security"
          {...a11yProps(1)}
        />
        <Tab
          icon={<NetworkIcon />}
          iconPosition="start"
          label="Network"
          {...a11yProps(2)}
        />
        <Tab
          icon={<StorageIcon />}
          iconPosition="start"
          label="Storage"
          {...a11yProps(3)}
        />
        <Tab
          icon={<ApiIcon />}
          iconPosition="start"
          label="API Keys"
          {...a11yProps(4)}
        />
      </Tabs>

      <TabPanel value={value} index={0}>
        <Typography variant="h5" gutterBottom>
          Notification Settings
        </Typography>
        <Paper sx={{ p: 3, mb: 3 }}>
          <FormControlLabel
            control={
              <Switch
                checked={notifications.emailAlerts}
                onChange={handleNotificationChange}
                name="emailAlerts"
                color="primary"
              />
            }
            label="Email Alerts"
          />
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2, ml: 4 }}>
            Receive email notifications for important events
          </Typography>

          <FormControlLabel
            control={
              <Switch
                checked={notifications.pushNotifications}
                onChange={handleNotificationChange}
                name="pushNotifications"
                color="primary"
              />
            }
            label="Push Notifications"
          />
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2, ml: 4 }}>
            Enable browser push notifications
          </Typography>

          <FormControlLabel
            control={
              <Switch
                checked={notifications.criticalOnly}
                onChange={handleNotificationChange}
                name="criticalOnly"
                color="primary"
              />
            }
            label="Critical Alerts Only"
          />
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2, ml: 4 }}>
            Only receive notifications for critical security events
          </Typography>
        </Paper>

        <Button
          variant="contained"
          color="primary"
          startIcon={<SaveIcon />}
        >
          Save Changes
        </Button>
      </TabPanel>

      <TabPanel value={value} index={1}>
        <Typography variant="h5" gutterBottom>
          Security Settings
        </Typography>
        <Paper sx={{ p: 3, mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Two-Factor Authentication
          </Typography>
          <FormControlLabel
            control={<Switch color="primary" />}
            label="Enable Two-Factor Authentication"
            sx={{ mb: 2 }}
          />
          
          <Divider sx={{ my: 3 }} />
          
          <Typography variant="subtitle1" gutterBottom>
            Session Management
          </Typography>
          <FormControlLabel
            control={<Switch color="primary" defaultChecked />}
            label="Log out inactive sessions after 30 minutes"
            sx={{ mb: 2, display: 'block' }}
          />
          
          <Button variant="outlined" color="primary" sx={{ mt: 2 }}>
            View Active Sessions
          </Button>
        </Paper>
      </TabPanel>

      <TabPanel value={value} index={2}>
        <Typography variant="h5" gutterBottom>
          Network Settings
        </Typography>
        <Paper sx={{ p: 3, mb: 3 }}>
          <Grid container spacing={3}>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="API Endpoint"
                defaultValue="https://api.nsm.example.com/v1"
                margin="normal"
                variant="outlined"
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="WebSocket Endpoint"
                defaultValue="wss://ws.nsm.example.com"
                margin="normal"
                variant="outlined"
              />
            </Grid>
            <Grid item xs={12}>
              <FormControlLabel
                control={<Switch color="primary" defaultChecked />}
                label="Use SSL/TLS"
                sx={{ mb: 2 }}
              />
            </Grid>
          </Grid>
          
          <Button
            variant="contained"
            color="primary"
            startIcon={<SaveIcon />}
            sx={{ mt: 2 }}
          >
            Save Network Settings
          </Button>
        </Paper>
      </TabPanel>

      <TabPanel value={value} index={3}>
        <Typography variant="h5" gutterBottom>
          Storage Settings
        </Typography>
        <Paper sx={{ p: 3, mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Data Retention
          </Typography>
          <TextField
            select
            label="Retention Period"
            defaultValue="30"
            variant="outlined"
            margin="normal"
            fullWidth
            SelectProps={{
              native: true,
            }}
          >
            <option value="7">7 days</option>
            <option value="30">30 days</option>
            <option value="90">90 days</option>
            <option value="365">1 year</option>
            <option value="0">Forever</option>
          </TextField>
          
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1, mb: 3 }}>
            How long to keep logs and alerts before automatic deletion
          </Typography>
          
          <Button
            variant="contained"
            color="primary"
            startIcon={<SaveIcon />}
          >
            Save Storage Settings
          </Button>
        </Paper>
      </TabPanel>

      <TabPanel value={value} index={4}>
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
          <Typography variant="h5">API Keys</Typography>
          <Button
            variant="contained"
            color="primary"
            startIcon={<AddIcon />}
            onClick={handleAddApiKey}
          >
            Add API Key
          </Button>
        </Box>
        
        <Paper>
          <List>
            {apiKeys.map((apiKey) => (
              <React.Fragment key={apiKey.id}>
                <ListItem>
                  <ListItemText
                    primary={apiKey.name}
                    secondary={`Created: ${apiKey.created} • Key: ${apiKey.key}`}
                  />
                  <ListItemSecondaryAction>
                    <IconButton
                      edge="end"
                      aria-label="delete"
                      onClick={() => handleDeleteApiKey(apiKey.id)}
                      color="error"
                    >
                      <DeleteIcon />
                    </IconButton>
                  </ListItemSecondaryAction>
                </ListItem>
                <Divider component="li" />
              </React.Fragment>
            ))}
            
            {apiKeys.length === 0 && (
              <ListItem>
                <ListItemText
                  primary="No API keys found"
                  secondary="Create your first API key to get started"
                />
              </ListItem>
            )}
          </List>
        </Paper>
        
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          <strong>Note:</strong> Keep your API keys secure and never share them in client-side code or public repositories.
        </Typography>
      </TabPanel>
    </Box>
  );
};

export default SettingsPage;
