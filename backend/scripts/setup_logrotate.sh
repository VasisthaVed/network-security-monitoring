#!/bin/bash

# Exit on error
set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo -e "${RED}Error: This script must be run as root${NC}" >&2
    exit 1
fi

# Configuration
APP_NAME="nsm"
LOG_DIR="/var/log/${APP_NAME}"
LOG_ROTATE_CONFIG="/etc/logrotate.d/${APP_NAME}"

# Create log directory if it doesn't exist
mkdir -p "$LOG_DIR"
chown -R nsm:nsm "$LOG_DIR"
chmod 755 "$LOG_DIR"

# Create logrotate configuration
echo -e "${YELLOW}Creating logrotate configuration...${NC}"

cat > "$LOG_ROTATE_CONFIG" << EOL
${LOG_DIR}/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 nsm nsm
    sharedscripts
    postrotate
        # Restart the application to ensure logs are reopened
        if systemctl is-active --quiet ${APP_NAME}; then
            systemctl restart ${APP_NAME}
        fi
    endscript
}
EOL

# Set proper permissions for logrotate config
chmod 644 "$LOG_ROTATE_CONFIG"

# Test logrotate configuration
echo -e "${YELLOW}Testing logrotate configuration...${NC}"
logrotate -d "$LOG_ROTATE_CONFIG"

# Create a script to manually rotate logs
cat > "/usr/local/bin/rotate-${APP_NAME}-logs" << 'EOL'
#!/bin/bash

# Exit on error
set -e

# Colors
GREEN='\033[0;32m'
NC='\033[0m' # No Color

APP_NAME="nsm"
LOG_ROTATE_CONFIG="/etc/logrotate.d/${APP_NAME}"

# Force log rotation
logrotate -vf "$LOG_ROTATE_CONFIG"

echo -e "${GREEN}Log rotation completed successfully!${NC}"
EOL

# Make the script executable
chmod +x "/usr/local/bin/rotate-${APP_NAME}-logs"

# Create a cron job to rotate logs daily
echo -e "${YELLOW}Setting up daily log rotation...${NC}"
(crontab -l 2>/dev/null; echo "0 0 * * * /usr/sbin/logrotate -f $LOG_ROTATE_CONFIG") | crontab -

# Create a log cleanup script
cat > "/usr/local/bin/cleanup-${APP_NAME}-logs" << 'EOL'
#!/bin/bash

# Exit on error
set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

LOG_DIR="/var/log/nsm"
DAYS_TO_KEEP=30

if [ ! -d "$LOG_DIR" ]; then
    echo -e "${YELLOW}Log directory not found: $LOG_DIR${NC}"
    exit 1
fi

echo -e "Cleaning up logs older than $DAYS_TO_KEEP days in $LOG_DIR..."

# Find and delete logs older than DAYS_TO_KEEP
find "$LOG_DIR" -name "*.log.*" -type f -mtime +$DAYS_TO_KEEP -delete

echo -e "${GREEN}Log cleanup completed successfully!${NC}"
EOL

# Make the cleanup script executable
chmod +x "/usr/local/bin/cleanup-${APP_NAME}-logs"

# Add cleanup to weekly cron
(crontab -l 2>/dev/null; echo "0 1 * * 0 /usr/local/bin/cleanup-${APP_NAME}-logs") | crontab -

echo -e "\n${GREEN}Log rotation setup completed successfully!${NC}"
echo -e "\n${YELLOW}Logs location:${NC} $LOG_DIR"
echo -e "${YELLOW}Logrotate config:${NC} $LOG_ROTATE_CONFIG"
echo -e "\n${YELLOW}Available commands:${NC}"
echo -e "- Rotate logs manually: ${GREEN}rotate-${APP_NAME}-logs${NC}"
echo -e "- Clean up old logs:    ${GREEN}cleanup-${APP_NAME}-logs${NC}"

# Restart rsyslog to apply changes
if systemctl is-active --quiet rsyslog; then
    echo -e "\n${YELLOW}Restarting rsyslog...${NC}"
    systemctl restart rsyslog
fi

echo -e "\n${GREEN}Log rotation is now configured to run daily at midnight.${NC}"
