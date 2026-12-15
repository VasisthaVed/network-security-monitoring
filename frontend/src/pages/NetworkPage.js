import React, { useState, useEffect } from 'react';
import { 
  Box, 
  Typography, 
  Paper, 
  Grid, 
  Card, 
  CardContent, 
  Divider, 
  ToggleButton, 
  ToggleButtonGroup,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  CircularProgress,
  IconButton,
  Tooltip,
  useTheme,
} from '@mui/material';
import { 
  Refresh as RefreshIcon,
  Pause as PauseIcon,
  PlayArrow as PlayArrowIcon,
  ArrowUpward as ArrowUpwardIcon,
  ArrowDownward as ArrowDownwardIcon,
  SwapHoriz as SwapHorizIcon,
  Security as SecurityIcon,
  Warning as WarningIcon,
  NetworkCheck as NetworkCheckIcon,
  Timeline as TimelineIcon,
  Storage as StorageIcon,
  Dns as DnsIcon,
} from '@mui/icons-material';
import { Line } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip as ChartTooltip, Legend, Filler } from 'chart.js';
import { Doughnut } from 'react-chartjs-2';

// Register ChartJS components
ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, ChartTooltip, Legend, Filler);

// Mock data generators
const generateTrafficData = () => {
  const labels = [];
  const now = new Date();
  
  for (let i = 29; i >= 0; i--) {
    const time = new Date(now);
    time.setSeconds(now.getSeconds() - i);
    labels.push(time.toLocaleTimeString());
  }

  return {
    labels,
    datasets: [
      {
        label: 'Inbound (KB/s)',
        data: labels.map(() => Math.floor(Math.random() * 1000) + 100),
        borderColor: 'rgb(75, 192, 192)',
        backgroundColor: 'rgba(75, 192, 192, 0.5)',
        tension: 0.4,
        fill: true,
      },
      {
        label: 'Outbound (KB/s)',
        data: labels.map(() => Math.floor(Math.random() * 800) + 50),
        borderColor: 'rgb(53, 162, 235)',
        backgroundColor: 'rgba(53, 162, 235, 0.5)',
        tension: 0.4,
      },
    ],
  };
};

const generateProtocolData = () => ({
  labels: ['HTTP', 'HTTPS', 'DNS', 'SSH', 'FTP', 'Other'],
  datasets: [
    {
      data: [35, 45, 10, 5, 3, 2],
      backgroundColor: [
        'rgba(255, 99, 132, 0.7)',
        'rgba(54, 162, 235, 0.7)',
        'rgba(255, 206, 86, 0.7)',
        'rgba(75, 192, 192, 0.7)',
        'rgba(153, 102, 255, 0.7)',
        'rgba(255, 159, 64, 0.7)',
      ],
      borderColor: [
        'rgba(255, 99, 132, 1)',
        'rgba(54, 162, 235, 1)',
        'rgba(255, 206, 86, 1)',
        'rgba(75, 192, 192, 1)',
        'rgba(153, 102, 255, 1)',
        'rgba(255, 159, 64, 1)',
      ],
      borderWidth: 1,
    },
  ],
});

const generateConnections = () => {
  const statuses = ['ESTABLISHED', 'TIME_WAIT', 'CLOSE_WAIT', 'SYN_SENT'];
  const protocols = ['TCP', 'UDP'];
  const apps = ['chrome', 'firefox', 'vscode', 'node', 'python', 'mysqld'];
  
  return Array.from({ length: 10 }, (_, i) => ({
    id: i,
    local: `192.168.1.${Math.floor(Math.random() * 10)}:${Math.floor(1000 + Math.random() * 50000)}`,
    remote: `${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}.${Math.floor(Math.random() * 255)}:${Math.floor(1 + Math.random() * 65535)}`,
    status: statuses[Math.floor(Math.random() * statuses.length)],
    protocol: protocols[Math.floor(Math.random() * protocols.length)],
    app: apps[Math.floor(Math.random() * apps.length)],
    sent: Math.floor(Math.random() * 1000000),
    received: Math.floor(Math.random() * 500000),
  }));
};

const NetworkPage = () => {
  const theme = useTheme();
  const [isLive, setIsLive] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const [trafficData, setTrafficData] = useState(generateTrafficData());
  const [protocolData] = useState(generateProtocolData());
  const [connections, setConnections] = useState(generateConnections());
  const [timeRange, setTimeRange] = useState('5m');

  const refreshData = () => {
    setIsLoading(true);
    // Simulate API call
    setTimeout(() => {
      setTrafficData(generateTrafficData());
      setConnections(generateConnections());
      setIsLoading(false);
    }, 500);
  };

  useEffect(() => {
    let interval;
    if (isLive) {
      interval = setInterval(() => {
        setTrafficData(prevData => {
          const newLabels = [...prevData.labels];
          newLabels.shift();
          newLabels.push(new Date().toLocaleTimeString());
          
          return {
            ...prevData,
            labels: newLabels,
            datasets: prevData.datasets.map(dataset => ({
              ...dataset,
              data: [...dataset.data.slice(1), Math.floor(Math.random() * (dataset.label.includes('Inbound') ? 1000 : 800) + 50)],
            })),
          };
        });
      }, 2000);
    }
    
    return () => clearInterval(interval);
  }, [isLive]);

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    animation: {
      duration: 0,
    },
    scales: {
      x: {
        grid: {
          display: false,
        },
        ticks: {
          maxRotation: 45,
          minRotation: 45,
          maxTicksLimit: 10,
        },
      },
      y: {
        beginAtZero: true,
        title: {
          display: true,
          text: 'KB/s',
        },
      },
    },
    plugins: {
      legend: {
        position: 'top',
      },
      tooltip: {
        mode: 'index',
        intersect: false,
      },
    },
    interaction: {
      mode: 'nearest',
      axis: 'x',
      intersect: false,
    },
  };

  const protocolOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: 'right',
      },
    },
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'ESTABLISHED':
        return 'success';
      case 'TIME_WAIT':
      case 'CLOSE_WAIT':
        return 'warning';
      case 'SYN_SENT':
        return 'info';
      default:
        return 'default';
    }
  };

  const formatBytes = (bytes, decimals = 2) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
  };

  return (
    <Box>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4">Network Monitoring</Typography>
        <Box>
          <ToggleButtonGroup
            value={timeRange}
            exclusive
            onChange={(e, newRange) => newRange && setTimeRange(newRange)}
            size="small"
            sx={{ mr: 2 }}
          >
            <ToggleButton value="1m">1m</ToggleButton>
            <ToggleButton value="5m">5m</ToggleButton>
            <ToggleButton value="15m">15m</ToggleButton>
            <ToggleButton value="1h">1h</ToggleButton>
          </ToggleButtonGroup>
          
          <Tooltip title={isLive ? 'Pause updates' : 'Resume updates'}>
            <IconButton onClick={() => setIsLive(!isLive)} color="primary">
              {isLive ? <PauseIcon /> : <PlayArrowIcon />}
            </IconButton>
          </Tooltip>
          
          <Tooltip title="Refresh data">
            <span>
              <IconButton 
                onClick={refreshData} 
                disabled={isLoading}
                color="primary"
              >
                <RefreshIcon className={isLoading ? 'spin' : ''} />
              </IconButton>
            </span>
          </Tooltip>
        </Box>
      </Box>

      <Grid container spacing={3}>
        {/* Traffic Summary Cards */}
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <ArrowDownwardIcon color="primary" sx={{ mr: 1 }} />
                <Typography color="textSecondary" variant="body2">Inbound</Typography>
              </Box>
              <Typography variant="h5" component="div">
                {formatBytes(trafficData.datasets[0].data[trafficData.datasets[0].data.length - 1] * 1024)}/s
              </Typography>
              <Typography variant="caption" color="textSecondary">Peak: {formatBytes(1100 * 1024)}/s</Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <ArrowUpwardIcon color="secondary" sx={{ mr: 1 }} />
                <Typography color="textSecondary" variant="body2">Outbound</Typography>
              </Box>
              <Typography variant="h5" component="div">
                {formatBytes(trafficData.datasets[1].data[trafficData.datasets[1].data.length - 1] * 1024)}/s
              </Typography>
              <Typography variant="caption" color="textSecondary">Peak: {formatBytes(900 * 1024)}/s</Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <SwapHorizIcon color="info" sx={{ mr: 1 }} />
                <Typography color="textSecondary" variant="body2">Connections</Typography>
              </Box>
              <Typography variant="h5" component="div">
                {connections.length}
              </Typography>
              <Typography variant="caption" color="textSecondary">Active: {connections.filter(c => c.status === 'ESTABLISHED').length}</Typography>
            </CardContent>
          </Card>
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" mb={1}>
                <WarningIcon color="warning" sx={{ mr: 1 }} />
                <Typography color="textSecondary" variant="body2">Threats Blocked</Typography>
              </Box>
              <Typography variant="h5" component="div">
                24
              </Typography>
              <Typography variant="caption" color="textSecondary">Last 24 hours</Typography>
            </CardContent>
          </Card>
        </Grid>

        {/* Traffic Chart */}
        <Grid item xs={12} lg={8}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
              <Typography variant="h6">Network Traffic</Typography>
              <Chip 
                icon={<TimelineIcon />} 
                label={isLive ? 'LIVE' : 'PAUSED'} 
                color={isLive ? 'success' : 'default'}
                size="small"
                variant="outlined"
              />
            </Box>
            <Box sx={{ height: 300, position: 'relative' }}>
              {isLoading ? (
                <Box display="flex" justifyContent="center" alignItems="center" height="100%">
                  <CircularProgress />
                </Box>
              ) : (
                <Line options={chartOptions} data={trafficData} />
              )}
            </Box>
          </Paper>
        </Grid>

        {/* Protocol Distribution */}
        <Grid item xs={12} lg={4}>
          <Paper sx={{ p: 2, height: '100%' }}>
            <Typography variant="h6" gutterBottom>Protocol Distribution</Typography>
            <Box sx={{ height: 300, position: 'relative' }}>
              <Doughnut options={protocolOptions} data={protocolData} />
            </Box>
          </Paper>
        </Grid>

        {/* Active Connections */}
        <Grid item xs={12}>
          <Paper sx={{ p: 2 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
              <Typography variant="h6">Active Connections</Typography>
              <Chip 
                label={`${connections.filter(c => c.status === 'ESTABLISHED').length} Active`} 
                color="primary"
                size="small"
                variant="outlined"
              />
            </Box>
            <TableContainer sx={{ maxHeight: 440 }}>
              <Table stickyHeader size="small">
                <TableHead>
                  <TableRow>
                    <TableCell>Local Address</TableCell>
                    <TableCell>Remote Address</TableCell>
                    <TableCell>Status</TableCell>
                    <TableCell>Protocol</TableCell>
                    <TableCell>Application</TableCell>
                    <TableCell align="right">Sent</TableCell>
                    <TableCell align="right">Received</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {connections.map((conn) => (
                    <TableRow 
                      key={conn.id} 
                      hover
                      sx={{ '&:last-child td, &:last-child th': { border: 0 } }}
                    >
                      <TableCell>
                        <Typography variant="body2" noWrap>{conn.local}</Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" noWrap>{conn.remote}</Typography>
                      </TableCell>
                      <TableCell>
                        <Chip 
                          label={conn.status} 
                          size="small" 
                          color={getStatusColor(conn.status)}
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell>{conn.protocol}</TableCell>
                      <TableCell>
                        <Chip 
                          label={conn.app} 
                          size="small" 
                          variant="outlined"
                        />
                      </TableCell>
                      <TableCell align="right">{formatBytes(conn.sent)}</TableCell>
                      <TableCell align="right">{formatBytes(conn.received)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Grid>
      </Grid>

      <style jsx global>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .spin {
          animation: spin 1s linear infinite;
        }
      `}</style>
    </Box>
  );
};

export default NetworkPage;
