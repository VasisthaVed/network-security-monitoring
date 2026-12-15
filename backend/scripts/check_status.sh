#!/bin/bash

# Exit on error
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="Network Security Monitor"
API_URL="http://localhost:8000/health"
LOG_FILE="/var/log/nsm/status_check.log"

# Create log directory if it doesn't exist
mkdir -p "$(dirname "$LOG_FILE")"

# Function to log messages
log() {
    local level=$1
    local message=$2
    local timestamp=$(date +'%Y-%m-%d %H:%M:%S')
    echo -e "[${timestamp}] [${level}] ${message}" | tee -a "$LOG_FILE"
}

# Function to check if a service is running
check_service() {
    local service_name=$1
    local process_name=$2
    
    if pgrep -f "$process_name" > /dev/null; then
        log "INFO" "${GREEN}✓${NC} $service_name is running"
        return 0
    else
        log "ERROR" "${RED}✗${NC} $service_name is not running"
        return 1
    fi
}

# Function to check if a port is listening
check_port() {
    local port=$1
    local service_name=$2
    
    if netstat -tuln | grep ":$port " > /dev/null; then
        log "INFO" "${GREEN}✓${NC} $service_name is listening on port $port"
        return 0
    else
        log "ERROR" "${RED}✗${NC} $service_name is not listening on port $port"
        return 1
    fi
}

# Function to check API health
check_api_health() {
    log "INFO" "Checking $APP_NAME API health..."
    
    if ! command -v curl &> /dev/null; then
        log "WARNING" "${YELLOW}curl is not installed. Cannot check API health.${NC}"
        return 1
    fi
    
    local response
    local status_code
    
    response=$(curl -s -o /dev/null -w "%{http_code}" "$API_URL" 2>&1) || {
        log "ERROR" "${RED}Failed to connect to $APP_NAME API: $response${NC}"
        return 1
    }
    
    status_code=$response
    
    if [ "$status_code" -eq 200 ]; then
        log "INFO" "${GREEN}✓${NC} $APP_NAME API is healthy (Status: $status_code)"
        return 0
    else
        log "ERROR" "${RED}✗${NC} $APP_NAME API returned status code: $status_code"
        return 1
    fi
}

# Main function
main() {
    log "INFO" "=== $APP_NAME Status Check ==="
    
    # Check required services
    check_service "PostgreSQL" "postgres"
    check_service "Redis" "redis"
    check_service "NSM Application" "python.*nsm"
    
    # Check ports
    check_port 5432 "PostgreSQL"
    check_port 6379 "Redis"
    check_port 8000 "NSM API"
    
    # Check API health
    check_api_health
    
    log "INFO" "=== Status check completed ===\n"
}

# Run main function
main
