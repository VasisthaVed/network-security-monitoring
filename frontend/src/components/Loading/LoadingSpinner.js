import React from 'react';
import { 
  Box, 
  CircularProgress, 
  Typography, 
  Backdrop,
  Paper,
  LinearProgress
} from '@mui/material';

export const LoadingSpinner = ({ 
  size = 40, 
  message = 'Loading...', 
  color = 'primary',
  variant = 'inline' // 'inline', 'overlay', 'fullscreen'
}) => {
  const content = (
    <Box
      display="flex"
      flexDirection="column"
      alignItems="center"
      justifyContent="center"
      gap={2}
      p={variant === 'inline' ? 2 : 4}
    >
      <CircularProgress size={size} color={color} />
      {message && (
        <Typography variant="body2" color="text.secondary" textAlign="center">
          {message}
        </Typography>
      )}
    </Box>
  );

  if (variant === 'fullscreen') {
    return (
      <Backdrop
        sx={{ 
          color: '#fff', 
          zIndex: (theme) => theme.zIndex.drawer + 1,
          backgroundColor: 'rgba(0, 0, 0, 0.7)'
        }}
        open={true}
      >
        {content}
      </Backdrop>
    );
  }

  if (variant === 'overlay') {
    return (
      <Box
        position="absolute"
        top={0}
        left={0}
        right={0}
        bottom={0}
        display="flex"
        alignItems="center"
        justifyContent="center"
        bgcolor="rgba(255, 255, 255, 0.8)"
        zIndex={1}
      >
        <Paper elevation={2} sx={{ borderRadius: 2 }}>
          {content}
        </Paper>
      </Box>
    );
  }

  return content;
};

export const LoadingBar = ({ 
  message = 'Loading...', 
  progress = null,
  color = 'primary'
}) => {
  return (
    <Box width="100%" p={2}>
      <Box display="flex" alignItems="center" mb={1}>
        <Typography variant="body2" color="text.secondary" flexGrow={1}>
          {message}
        </Typography>
        {progress !== null && (
          <Typography variant="body2" color="text.secondary">
            {Math.round(progress)}%
          </Typography>
        )}
      </Box>
      <LinearProgress 
        variant={progress !== null ? 'determinate' : 'indeterminate'}
        value={progress}
        color={color}
      />
    </Box>
  );
};

export const LoadingSkeleton = ({ 
  lines = 3, 
  height = 20, 
  spacing = 1 
}) => {
  return (
    <Box>
      {Array.from({ length: lines }).map((_, index) => (
        <Box
          key={index}
          height={height}
          bgcolor="grey.200"
          borderRadius={1}
          mb={spacing}
          sx={{
            animation: 'pulse 1.5s ease-in-out infinite',
            '@keyframes pulse': {
              '0%': { opacity: 1 },
              '50%': { opacity: 0.4 },
              '100%': { opacity: 1 },
            },
          }}
        />
      ))}
    </Box>
  );
};

export const LoadingCard = ({ 
  message = 'Loading...', 
  height = 200,
  showSkeleton = false 
}) => {
  return (
    <Paper
      elevation={1}
      sx={{
        height,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        p: 3,
      }}
    >
      {showSkeleton ? (
        <Box width="100%">
          <LoadingSkeleton lines={4} />
        </Box>
      ) : (
        <LoadingSpinner message={message} />
      )}
    </Paper>
  );
};

export default LoadingSpinner;