#!/bin/bash

# Configuration
LOG_FILE="/var/log/nsm/resource_monitor.log"
ALERT_THRESHOLD_CPU=90
ALERT_THRESHOLD_MEMORY=90
ALERT_THRESHOLD_DISK=90
ALERT_EMAIL="admin@example.com"

# Create log directory if it doesn't exist
mkdir -p "$(dirname "$LOG_FILE")"

# Function to log messages
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Function to send alert
send_alert() {
    local subject="[ALERT] $1"
    local message="$2"
    
    # Log the alert
    log "ALERT: $subject - $message"
    
    # Send email (requires mailutils or similar)
    echo "$message" | mail -s "$subject" "$ALERT_EMAIL"
    
    # Optional: Send Slack/Discord notification
    # curl -X POST -H 'Content-type: application/json' --data "{\"text\":\"$subject - $message\"}" YOUR_WEBHOOK_URL
}

# Get system metrics
cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2 + $4}' | cut -d. -f1)
mem_usage=$(free | grep Mem | awk '{print $3/$2 * 100}' | cut -d. -f1)
disk_usage=$(df -h / | tail -1 | awk '{print $5}' | tr -d '%')

# Get process metrics
nsm_processes=$(pgrep -f "python.*nsm" | wc -l)
postgres_processes=$(pgrep -f postgres | wc -l)
redis_processes=$(pgrep -f redis | wc -l)

# Log metrics
log "CPU Usage: ${cpu_usage}%"
log "Memory Usage: ${mem_usage}%"
log "Disk Usage: ${disk_usage}%"
log "NSM Processes: $nsm_processes"
log "PostgreSQL Processes: $postgres_processes"
log "Redis Processes: $redis_processes"

# Check CPU usage
if [ "$cpu_usage" -gt "$ALERT_THRESHOLD_CPU" ]; then
    send_alert "High CPU Usage" "CPU usage is at ${cpu_usage}%, which is above the threshold of ${ALERT_THRESHOLD_CPU}%"
fi

# Check Memory usage
if [ "$mem_usage" -gt "$ALERT_THRESHOLD_MEMORY" ]; then
    send_alert "High Memory Usage" "Memory usage is at ${mem_usage}%, which is above the threshold of ${ALERT_THRESHOLD_MEMORY}%"
fi

# Check Disk usage
if [ "$disk_usage" -gt "$ALERT_THRESHOLD_DISK" ]; then
    send_alert "High Disk Usage" "Disk usage is at ${disk_usage}%, which is above the threshold of ${ALERT_THRESHOLD_DISK}%"
fi

# Check if processes are running
if [ "$nsm_processes" -eq 0 ]; then
    send_alert "NSM Process Not Running" "No NSM processes detected"
fi

if [ "$postgres_processes" -eq 0 ]; then
    send_alert "PostgreSQL Not Running" "No PostgreSQL processes detected"
fi

if [ "$redis_processes" -eq 0 ]; then
    send_alert "Redis Not Running" "No Redis processes detected"
fi

# Optional: Log to database
# psql -U postgres -d nsm_db -c "INSERT INTO system_metrics (timestamp, cpu_usage, memory_usage, disk_usage) VALUES (NOW(), $cpu_usage, $mem_usage, $disk_usage);"

exit 0
