#!/bin/bash

# Backend health check script for Docker
# This script checks if the FastAPI application is responding

set -e

# Configuration
HOST=${HEALTH_CHECK_HOST:-localhost}
PORT=${HEALTH_CHECK_PORT:-8000}
TIMEOUT=${HEALTH_CHECK_TIMEOUT:-10}

# Function to check HTTP endpoint
check_http() {
    local url="http://${HOST}:${PORT}/health"
    
    # Use curl to check the health endpoint
    if command -v curl >/dev/null 2>&1; then
        response=$(curl -f -s --max-time $TIMEOUT "$url" 2>/dev/null)
        if echo "$response" | grep -q '"status".*"healthy"'; then
            echo "Backend health check passed"
            exit 0
        else
            echo "Backend health check failed: Invalid response"
            exit 1
        fi
    else
        # Fallback to wget if curl is not available
        if command -v wget >/dev/null 2>&1; then
            if wget -q --timeout=$TIMEOUT --tries=1 -O - "$url" | grep -q '"status".*"healthy"'; then
                echo "Backend health check passed"
                exit 0
            else
                echo "Backend health check failed: Invalid response"
                exit 1
            fi
        else
            echo "Neither curl nor wget available for health check"
            exit 1
        fi
    fi
}

# Function to check if port is open
check_port() {
    if command -v nc >/dev/null 2>&1; then
        if nc -z "$HOST" "$PORT" 2>/dev/null; then
            echo "Port $PORT is open"
            return 0
        else
            echo "Port $PORT is not accessible"
            return 1
        fi
    else
        # Fallback using /dev/tcp
        if timeout $TIMEOUT bash -c "</dev/tcp/$HOST/$PORT" 2>/dev/null; then
            echo "Port $PORT is open"
            return 0
        else
            echo "Port $PORT is not accessible"
            return 1
        fi
    fi
}

# Main health check logic
echo "Starting backend health check..."

# First check if port is accessible
if ! check_port; then
    echo "Backend health check failed: Port not accessible"
    exit 1
fi

# Then check HTTP endpoint
check_http