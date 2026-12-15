#!/bin/bash

# System-wide health check script
# This script checks the health of all services in the NSM system

set -e

# Configuration
COMPOSE_FILE=${1:-docker-compose.yml}
TIMEOUT=${HEALTH_CHECK_TIMEOUT:-30}
VERBOSE=${VERBOSE:-false}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if Docker Compose is available
check_docker_compose() {
    if ! command -v docker-compose >/dev/null 2>&1 && ! command -v docker >/dev/null 2>&1; then
        log_error "Docker Compose is not available"
        exit 1
    fi
    
    # Use docker compose (new) or docker-compose (legacy)
    if docker compose version >/dev/null 2>&1; then
        DOCKER_COMPOSE="docker compose"
    elif docker-compose version >/dev/null 2>&1; then
        DOCKER_COMPOSE="docker-compose"
    else
        log_error "Neither 'docker compose' nor 'docker-compose' is available"
        exit 1
    fi
    
    log_info "Using: $DOCKER_COMPOSE"
}

# Function to get service health status
get_service_health() {
    local service_name=$1
    local container_name=$($DOCKER_COMPOSE -f "$COMPOSE_FILE" ps -q "$service_name" 2>/dev/null)
    
    if [ -z "$container_name" ]; then
        echo "not_running"
        return
    fi
    
    local health_status=$(docker inspect --format='{{.State.Health.Status}}' "$container_name" 2>/dev/null || echo "no_healthcheck")
    echo "$health_status"
}

# Function to wait for service to be healthy
wait_for_service() {
    local service_name=$1
    local max_attempts=$((TIMEOUT / 5))
    local attempt=1
    
    log_info "Waiting for $service_name to be healthy..."
    
    while [ $attempt -le $max_attempts ]; do
        local status=$(get_service_health "$service_name")
        
        case "$status" in
            "healthy")
                log_info "$service_name is healthy"
                return 0
                ;;
            "unhealthy")
                log_error "$service_name is unhealthy"
                return 1
                ;;
            "starting")
                log_info "$service_name is starting... (attempt $attempt/$max_attempts)"
                ;;
            "not_running")
                log_error "$service_name is not running"
                return 1
                ;;
            "no_healthcheck")
                log_warn "$service_name has no health check configured"
                return 0
                ;;
            *)
                log_warn "$service_name status unknown: $status"
                ;;
        esac
        
        sleep 5
        attempt=$((attempt + 1))
    done
    
    log_error "Timeout waiting for $service_name to be healthy"
    return 1
}

# Function to check all services
check_all_services() {
    local services=("db" "redis" "rabbitmq" "backend" "frontend")
    local failed_services=()
    
    log_info "Checking health of all services..."
    
    for service in "${services[@]}"; do
        if wait_for_service "$service"; then
            log_info "✓ $service is healthy"
        else
            log_error "✗ $service failed health check"
            failed_services+=("$service")
        fi
    done
    
    if [ ${#failed_services[@]} -eq 0 ]; then
        log_info "All services are healthy!"
        return 0
    else
        log_error "Failed services: ${failed_services[*]}"
        return 1
    fi
}

# Function to show service logs for debugging
show_service_logs() {
    local service_name=$1
    local lines=${2:-50}
    
    log_info "Last $lines lines of logs for $service_name:"
    $DOCKER_COMPOSE -f "$COMPOSE_FILE" logs --tail="$lines" "$service_name" || true
}

# Function to show detailed health information
show_detailed_health() {
    local services=("db" "redis" "rabbitmq" "backend" "frontend")
    
    echo
    log_info "Detailed health status:"
    echo "----------------------------------------"
    
    for service in "${services[@]}"; do
        local status=$(get_service_health "$service")
        local container_name=$($DOCKER_COMPOSE -f "$COMPOSE_FILE" ps -q "$service" 2>/dev/null)
        
        printf "%-12s: %s" "$service" "$status"
        
        if [ -n "$container_name" ]; then
            local uptime=$(docker inspect --format='{{.State.StartedAt}}' "$container_name" 2>/dev/null || echo "unknown")
            printf " (started: %s)" "$uptime"
        fi
        
        echo
        
        # Show logs for unhealthy services
        if [ "$status" = "unhealthy" ] && [ "$VERBOSE" = "true" ]; then
            show_service_logs "$service" 20
        fi
    done
    
    echo "----------------------------------------"
}

# Function to test API endpoints
test_api_endpoints() {
    log_info "Testing API endpoints..."
    
    # Wait a bit for services to be fully ready
    sleep 5
    
    # Test backend health endpoint
    if curl -f -s --max-time 10 "http://localhost:8000/health" >/dev/null 2>&1; then
        log_info "✓ Backend API is responding"
    else
        log_error "✗ Backend API is not responding"
        return 1
    fi
    
    # Test detailed health endpoint
    if curl -f -s --max-time 10 "http://localhost:8000/api/v1/health/" >/dev/null 2>&1; then
        log_info "✓ Backend health API is responding"
    else
        log_warn "Backend health API is not responding (may be normal during startup)"
    fi
    
    # Test frontend
    if curl -f -s --max-time 10 "http://localhost:3000/" >/dev/null 2>&1; then
        log_info "✓ Frontend is responding"
    else
        log_error "✗ Frontend is not responding"
        return 1
    fi
    
    return 0
}

# Main execution
main() {
    log_info "Starting system health check..."
    log_info "Using compose file: $COMPOSE_FILE"
    
    check_docker_compose
    
    # Check if services are running
    if ! $DOCKER_COMPOSE -f "$COMPOSE_FILE" ps >/dev/null 2>&1; then
        log_error "Docker Compose services are not running"
        log_info "Try running: $DOCKER_COMPOSE -f $COMPOSE_FILE up -d"
        exit 1
    fi
    
    # Check service health
    if check_all_services; then
        log_info "All services passed health checks"
        
        # Test API endpoints if requested
        if [ "$1" = "--test-apis" ] || [ "$2" = "--test-apis" ]; then
            test_api_endpoints
        fi
        
        exit 0
    else
        log_error "Some services failed health checks"
        
        # Show detailed information
        show_detailed_health
        
        exit 1
    fi
}

# Handle command line arguments
case "$1" in
    --help|-h)
        echo "Usage: $0 [compose-file] [--test-apis] [--verbose]"
        echo "  compose-file: Docker Compose file to use (default: docker-compose.yml)"
        echo "  --test-apis: Also test API endpoints"
        echo "  --verbose: Show detailed logs for failed services"
        exit 0
        ;;
    --verbose|-v)
        VERBOSE=true
        shift
        ;;
esac

# Run main function
main "$@"