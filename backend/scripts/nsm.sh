#!/bin/bash

# Exit on error
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="Network Security Monitor"
APP_DIR="/opt/nsm"
VENV_DIR="$APP_DIR/venv"
LOG_DIR="/var/log/nsm"
PID_FILE="$LOG_DIR/nsm.pid"

# Ensure log directory exists
mkdir -p "$LOG_DIR"
chown -R nsm:nsm "$LOG_DIR"
chmod 755 "$LOG_DIR"

# Function to display usage
usage() {
    echo -e "${BLUE}Usage: $0 {start|stop|restart|status|logs|update|backup|restore|help}${NC}"
    echo ""
    echo "Options:"
    echo "  start     Start the $APP_NAME application"
    echo "  stop      Stop the $APP_NAME application"
    echo "  restart   Restart the $APP_NAME application"
    echo "  status    Show the status of $APP_NAME"
    echo "  logs      Show the application logs"
    echo "  update    Update the application code"
    echo "  backup    Create a backup of the database"
    echo "  restore   Restore the database from a backup"
    echo "  help      Show this help message"
    echo ""
    exit 1
}

# Function to check if running as root
check_root() {
    if [ "$(id -u)" -ne 0 ]; then
        echo -e "${RED}Error: This script must be run as root${NC}" >&2
        exit 1
    fi
}

# Function to start the application
start() {
    echo -e "${GREEN}Starting $APP_NAME...${NC}"
    
    if [ -f "$PID_FILE" ]; then
        echo -e "${YELLOW}$APP_NAME is already running${NC}"
        return 1
    fi
    
    # Activate virtual environment
    source "$VENV_DIR/bin/activate"
    
    # Start the application
    nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$LOG_DIR/nsm.log" 2>&1 & echo $! > "$PID_FILE"
    
    # Check if started successfully
    sleep 2
    if [ -f "$PID_FILE" ] && ps -p "$(cat "$PID_FILE")" > /dev/null; then
        echo -e "${GREEN}$APP_NAME started successfully${NC}"
    else
        echo -e "${RED}Failed to start $APP_NAME${NC}"
        return 1
    fi
}

# Function to stop the application
stop() {
    echo -e "${YELLOW}Stopping $APP_NAME...${NC}"
    
    if [ ! -f "$PID_FILE" ]; then
        echo -e "${YELLOW}$APP_NAME is not running${NC}"
        return 0
    fi
    
    local pid=$(cat "$PID_FILE")
    
    if ps -p "$pid" > /dev/null; then
        kill -15 "$pid"
        sleep 2
        
        if ps -p "$pid" > /dev/null; then
            echo -e "${YELLOW}Graceful shutdown failed, forcing...${NC}"
            kill -9 "$pid"
        fi
        
        rm -f "$PID_FILE"
        echo -e "${GREEN}$APP_NAME stopped successfully${NC}"
    else
        echo -e "${YELLOW}$APP_NAME is not running (stale PID file)${NC}"
        rm -f "$PID_FILE"
    fi
}

# Function to restart the application
restart() {
    stop
    start
}

# Function to show application status
status() {
    if [ -f "$PID_FILE" ] && ps -p "$(cat "$PID_FILE")" > /dev/null; then
        echo -e "${GREEN}$APP_NAME is running (PID: $(cat "$PID_FILE"))${NC}"
    else
        echo -e "${YELLOW}$APP_NAME is not running${NC}"
    fi
    
    # Check if ports are in use
    echo -e "\n${BLUE}Port Status:${NC}"
    for port in 8000 5432 6379; do
        if netstat -tuln | grep ":$port " > /dev/null; then
            echo -e "${GREEN}✓ Port $port is in use${NC}"
        else
            echo -e "${YELLOW}✗ Port $port is not in use${NC}"
        fi
    done
}

# Function to show application logs
logs() {
    if [ ! -f "$LOG_DIR/nsm.log" ]; then
        echo -e "${YELLOW}No log file found${NC}"
        return 1
    fi
    
    tail -f "$LOG_DIR/nsm.log"
}

# Function to update the application
update() {
    echo -e "${BLUE}Updating $APP_NAME...${NC}"
    
    # Stop the application
    stop
    
    # Backup current version
    echo "Creating backup..."
    local backup_dir="/backup/nsm/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$backup_dir"
    cp -r "$APP_DIR" "$backup_dir/"
    
    # Update from Git
    cd "$APP_DIR" || exit 1
    git pull origin main
    
    # Update dependencies
    echo "Updating dependencies..."
    source "$VENV_DIR/bin/activate"
    pip install -r requirements.txt
    
    # Run migrations
    echo "Running migrations..."
    alembic upgrade head
    
    # Restart the application
    start
    
    echo -e "${GREEN}Update completed successfully${NC}"
}

# Function to create a backup
backup() {
    echo -e "${BLUE}Creating backup...${NC}"
    
    local timestamp=$(date +"%Y%m%d_%H%M%S")
    local backup_dir="/backup/nsm/$timestamp"
    
    mkdir -p "$backup_dir"
    
    # Backup database
    echo "Backing up database..."
    PGPASSWORD=$POSTGRES_PASSWORD pg_dump -h $POSTGRES_SERVER -U $POSTGRES_USER -d $POSTGRES_DB > "$backup_dir/nsm_db.sql"
    
    # Backup application files
    echo "Backing up application files..."
    cp -r "$APP_DIR" "$backup_dir/app"
    
    # Create archive
    echo "Creating archive..."
    cd "/backup/nsm" || exit 1
    tar -czf "nsm_backup_$timestamp.tar.gz" "$timestamp"
    
    # Cleanup
    rm -rf "$backup_dir"
    
    echo -e "${GREEN}Backup created: /backup/nsm/nsm_backup_$timestamp.tar.gz${NC}"
}

# Function to restore from backup
restore() {
    local backup_file=$1
    
    if [ -z "$backup_file" ]; then
        echo -e "${RED}Error: No backup file specified${NC}"
        echo "Usage: $0 restore /path/to/backup.tar.gz"
        return 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        echo -e "${RED}Error: Backup file not found: $backup_file${NC}"
        return 1
    fi
    
    echo -e "${BLUE}Restoring from backup: $backup_file${NC}"
    
    # Stop the application
    stop
    
    # Extract backup
    local restore_dir="/tmp/nsm_restore_$(date +%s)"
    mkdir -p "$restore_dir"
    
    echo "Extracting backup..."
    tar -xzf "$backup_file" -C "$restore_dir"
    
    # Restore database
    echo "Restoring database..."
    local db_file=$(find "$restore_dir" -name "*.sql" | head -1)
    
    if [ -f "$db_file" ]; then
        PGPASSWORD=$POSTGRES_PASSWORD psql -h $POSTGRES_SERVER -U $POSTGRES_USER -d $POSTGRES_DB -f "$db_file"
    else
        echo -e "${YELLOW}No database dump found in backup${NC}"
    fi
    
    # Cleanup
    rm -rf "$restore_dir"
    
    # Start the application
    start
    
    echo -e "${GREEN}Restore completed successfully${NC}"
}

# Main script
case "$1" in
    start)
        check_root
        start
        ;;
    stop)
        check_root
        stop
        ;;
    restart)
        check_root
        restart
        ;;
    status)
        status
        ;;
    logs)
        logs
        ;;
    update)
        check_root
        update
        ;;
    backup)
        check_root
        backup
        ;;
    restore)
        check_root
        restore "$2"
        ;;
    help|*)
        usage
        ;;
esac

exit 0
