#!/bin/bash
# Docker Build and Management Script for Network Security Monitor
# This script helps build, manage, and deploy Docker containers

set -e

# Configuration
PROJECT_NAME="nsm"
ENVIRONMENT="dev"
ACTION="build"
NO_BUILD=false
FORCE=false

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_color() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTIONS]"
    echo "Options:"
    echo "  -e, --env ENVIRONMENT    Environment (dev|prod|all) [default: dev]"
    echo "  -a, --action ACTION      Action (build|up|down|restart|logs|clean) [default: build]"
    echo "  -n, --no-build          Skip build step when starting containers"
    echo "  -f, --force             Force rebuild/cleanup"
    echo "  -h, --help              Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --env dev --action up"
    echo "  $0 --env prod --action build --force"
    echo "  $0 --action logs"
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -e|--env)
            ENVIRONMENT="$2"
            shift 2
            ;;
        -a|--action)
            ACTION="$2"
            shift 2
            ;;
        -n|--no-build)
            NO_BUILD=true
            shift
            ;;
        -f|--force)
            FORCE=true
            shift
            ;;
        -h|--help)
            show_usage
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            show_usage
            exit 1
            ;;
    esac
done

# Validate environment
case $ENVIRONMENT in
    dev|prod|all)
        ;;
    *)
        print_color $RED "Error: Invalid environment '$ENVIRONMENT'. Must be dev, prod, or all"
        exit 1
        ;;
esac

# Validate action
case $ACTION in
    build|up|down|restart|logs|clean)
        ;;
    *)
        print_color $RED "Error: Invalid action '$ACTION'. Must be build, up, down, restart, logs, or clean"
        exit 1
        ;;
esac

# Function to check if Docker is running
check_docker() {
    if ! docker info >/dev/null 2>&1; then
        print_color $RED "Error: Docker is not running or not accessible"
        exit 1
    fi
}

# Function to get compose file
get_compose_file() {
    case $ENVIRONMENT in
        dev)
            echo "docker-compose.dev.yml"
            ;;
        prod)
            echo "docker-compose.prod.yml"
            ;;
        all)
            echo "docker-compose.yml"
            ;;
    esac
}

# Function to check if compose file exists
check_compose_file() {
    local file=$1
    if [[ ! -f "$file" ]]; then
        print_color $RED "Error: Docker Compose file '$file' not found"
        exit 1
    fi
}

# Function to build containers
build_containers() {
    local compose_file=$1
    
    print_color $BLUE "Building containers using $compose_file..."
    
    if [[ "$FORCE" == "true" ]]; then
        docker-compose -f "$compose_file" build --no-cache --pull
    else
        docker-compose -f "$compose_file" build
    fi
    
    print_color $GREEN "Build completed successfully"
}

# Function to start containers
start_containers() {
    local compose_file=$1
    
    print_color $BLUE "Starting containers using $compose_file..."
    
    if [[ "$NO_BUILD" != "true" ]]; then
        build_containers "$compose_file"
    fi
    
    docker-compose -f "$compose_file" up -d
    
    print_color $GREEN "Containers started successfully"
    docker-compose -f "$compose_file" ps
}

# Function to stop containers
stop_containers() {
    local compose_file=$1
    
    print_color $BLUE "Stopping containers using $compose_file..."
    docker-compose -f "$compose_file" down
    
    print_color $GREEN "Containers stopped successfully"
}

# Function to restart containers
restart_containers() {
    local compose_file=$1
    
    print_color $BLUE "Restarting containers using $compose_file..."
    stop_containers "$compose_file"
    start_containers "$compose_file"
}

# Function to show logs
show_logs() {
    local compose_file=$1
    
    print_color $BLUE "Showing logs for $compose_file..."
    docker-compose -f "$compose_file" logs -f --tail=100
}

# Function to clean Docker resources
clean_docker() {
    print_color $YELLOW "Cleaning up Docker resources..."
    
    if [[ "$FORCE" == "true" ]]; then
        print_color $YELLOW "Performing aggressive cleanup..."
        docker system prune -af --volumes
        docker network prune -f
        docker volume prune -f
    else
        docker system prune -f
    fi
    
    print_color $GREEN "Cleanup completed"
}

# Main execution
print_color $BLUE "Network Security Monitor - Docker Management Script"
print_color $BLUE "Environment: $ENVIRONMENT | Action: $ACTION"

# Check if Docker is running
check_docker

# Get compose file
COMPOSE_FILE=$(get_compose_file)

# Check if compose file exists
check_compose_file "$COMPOSE_FILE"

# Execute the requested action
case $ACTION in
    build)
        build_containers "$COMPOSE_FILE"
        ;;
    up)
        start_containers "$COMPOSE_FILE"
        ;;
    down)
        stop_containers "$COMPOSE_FILE"
        ;;
    restart)
        restart_containers "$COMPOSE_FILE"
        ;;
    logs)
        show_logs "$COMPOSE_FILE"
        ;;
    clean)
        clean_docker
        ;;
esac

print_color $GREEN "Script completed successfully"