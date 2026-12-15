import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { Box } from '@mui/material';

// Error Boundaries
import ErrorBoundary from './components/ErrorBoundary/ErrorBoundary';
import ApiErrorBoundary from './components/ErrorBoundary/ApiErrorBoundary';

// Notifications
import NotificationProvider from './components/Notifications/NotificationProvider';

// WebSocket
import { WebSocketProvider } from './components/WebSocket';

// Layouts
import MainLayout from './layouts/MainLayout';

// Pages
import DashboardPage from './pages/DashboardPage';
import AlertsPage from './pages/AlertsPage';
import ThreatsPage from './pages/ThreatsPage';
import NetworkPage from './pages/NetworkPage';
import SimulationPage from './pages/SimulationPage';
import SettingsPage from './pages/SettingsPage';

// Theme
const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#121212',
      paper: '#1e1e1e',
    },
  },
  typography: {
    fontFamily: '"Roboto", "Helvetica", "Arial", sans-serif',
    h5: {
      fontWeight: 600,
    },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          minHeight: '100vh',
        },
      },
    },
  },
});

function App() {
  return (
    <ErrorBoundary
      title="Application Error"
      message="The application encountered an unexpected error. Please refresh the page or contact support if the problem persists."
    >
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <NotificationProvider>
          <WebSocketProvider>
            <Router>
              <Box sx={{ display: 'flex', minHeight: '100vh' }}>
                <MainLayout>
                <ApiErrorBoundary>
                  <Routes>
                    <Route path="/" element={
                      <ErrorBoundary title="Dashboard Error">
                        <DashboardPage />
                      </ErrorBoundary>
                    } />
                    <Route path="/alerts" element={
                      <ErrorBoundary title="Alerts Error">
                        <AlertsPage />
                      </ErrorBoundary>
                    } />
                    <Route path="/threats" element={
                      <ErrorBoundary title="Threats Error">
                        <ThreatsPage />
                      </ErrorBoundary>
                    } />
                    <Route path="/network" element={
                      <ErrorBoundary title="Network Error">
                        <NetworkPage />
                      </ErrorBoundary>
                    } />
                    <Route path="/simulation" element={
                      <ErrorBoundary title="Simulation Error">
                        <SimulationPage />
                      </ErrorBoundary>
                    } />
                    <Route path="/settings" element={
                      <ErrorBoundary title="Settings Error">
                        <SettingsPage />
                      </ErrorBoundary>
                    } />
                  </Routes>
                </ApiErrorBoundary>
                </MainLayout>
              </Box>
            </Router>
          </WebSocketProvider>
        </NotificationProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}

export default App;
