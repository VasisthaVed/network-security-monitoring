#!/bin/bash

# Exit on error
set -e

# Configuration
BACKUP_DIR="/backup/nsm"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/nsm_backup_${TIMESTAMP}.sql"
KEEP_DAYS=30

# Load environment variables
if [ -f "/opt/nsm/.env" ]; then
    export $(grep -v '^#' /opt/nsm/.env | xargs)
fi

# Ensure backup directory exists
mkdir -p "$BACKUP_DIR"
chmod 755 "$BACKUP_DIR"

# Create database backup
echo "Creating database backup: $BACKUP_FILE"
PGPASSWORD=$POSTGRES_PASSWORD pg_dump -h $POSTGRES_SERVER -U $POSTGRES_USER -d $POSTGRES_DB -F c -f "$BACKUP_FILE"

# Compress the backup
gzip -f "$BACKUP_FILE"
BACKUP_FILE="${BACKUP_FILE}.gz"

# Set permissions
chmod 600 "$BACKUP_FILE"
chown nsm:nsm "$BACKUP_FILE"

# Remove old backups
echo "Removing backups older than $KEEP_DAYS days..."
find "$BACKUP_DIR" -name "nsm_backup_*.sql.gz" -type f -mtime +$KEEP_DAYS -delete

# Verify the backup
if [ -f "$BACKUP_FILE" ]; then
    echo "Backup created successfully: $BACKUP_FILE"
    
    # Get backup size
    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "Backup size: $BACKUP_SIZE"
    
    # Log the backup
    echo "$(date) - Backup created: $BACKUP_FILE ($BACKUP_SIZE)" >> "$BACKUP_DIR/backup.log"
    
    # Optional: Upload to cloud storage
    # echo "Uploading backup to cloud storage..."
    # rclone copy "$BACKUP_FILE" remote:nsm-backups/
    
    exit 0
else
    echo "Error: Backup file not created!"
    echo "$(date) - ERROR: Backup failed" >> "$BACKUP_DIR/backup.log"
    exit 1
fi
