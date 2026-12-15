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

# Create directories for monitoring
MONITORING_DIR="/opt/monitoring"
PROMETHEUS_DIR="$MONITORING_DIR/prometheus"
GRAFANA_DIR="$MONITORING_DIR/grafana"

mkdir -p "$PROMETHEUS_DIR"
mkdir -p "$GRAFANA_DIR"

# Install Docker if not installed
if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}Docker is not installed. Installing...${NC}"
    
    # Install Docker based on the distribution
    if [ -f /etc/debian_version ]; then
        # Debian/Ubuntu
        apt-get update
        apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release
        curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
        echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
        apt-get update
        apt-get install -y docker-ce docker-ce-cli containerd.io
    elif [ -f /etc/redhat-release ]; then
        # RHEL/CentOS
        yum install -y yum-utils
        yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
        yum install -y docker-ce docker-ce-cli containerd.io
    else
        echo -e "${RED}Unsupported Linux distribution${NC}"
        exit 1
    fi
    
    # Start and enable Docker
    systemctl start docker
    systemctl enable docker
    
    # Add current user to docker group
    usermod -aG docker $SUDO_USER
    
    echo -e "${GREEN}Docker installed successfully${NC}"
fi

# Create Prometheus configuration
cat > "$PROMETHEUS_DIR/prometheus.yml" << EOL
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'node_exporter'
    static_configs:
      - targets: ['node_exporter:9100']

  - job_name: 'nsm_api'
    metrics_path: '/metrics'
    static_configs:
      - targets: ['host.docker.internal:8000']
    
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:9121']
EOL

# Create Grafana provisioning directories
mkdir -p "$GRAFANA_DIR/provisioning/datasources"
mkdir -p "$GRAFANA_DIR/provisioning/dashboards"

# Create Grafana datasource configuration
cat > "$GRAFANA_DIR/provisioning/datasources/datasource.yml" << EOL
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOL

# Create docker-compose file for monitoring stack
cat > "$MONITORING_DIR/docker-compose.yml" << EOL
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus
    restart: unless-stopped
    ports:
      - "9090:9090"
    volumes:
      - $PROMETHEUS_DIR:/etc/prometheus
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/usr/share/prometheus/console_libraries'
      - '--web.console.templates=/usr/share/prometheus/consoles'
    networks:
      - monitoring

  node_exporter:
    image: prom/node-exporter:latest
    container_name: node_exporter
    restart: unless-stopped
    command:
      - '--path.rootfs=/host'
    network_mode: host
    pid: host
    volumes:
      - '/:/host:ro,rslave'
    deploy:
      mode: global

  grafana:
    image: grafana/grafana:latest
    container_name: grafana
    restart: unless-stopped
    ports:
      - "3000:3000"
    volumes:
      - $GRAFANA_DIR:/var/lib/grafana
      - $GRAFANA_DIR/provisioning:/etc/grafana/provisioning
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=admin
      - GF_USERS_ALLOW_SIGN_UP=false
    networks:
      - monitoring

  postgres_exporter:
    image: prometheuscommunity/postgres-exporter:latest
    container_name: postgres_exporter
    restart: unless-stopped
    environment:
      - DATA_SOURCE_NAME=postgresql://postgres:postgres@postgres:5432/postgres?sslmode=disable
    ports:
      - "9187:9187"
    networks:
      - monitoring

  redis_exporter:
    image: oliver006/redis_exporter:latest
    container_name: redis_exporter
    restart: unless-stopped
    command:
      - '--redis.addr=redis://redis:6379'
    ports:
      - "9121:9121"
    networks:
      - monitoring

networks:
  monitoring:
    driver: bridge

volumes:
  prometheus_data:
  grafana_data:
EOL

# Start the monitoring stack
echo -e "${YELLOW}Starting monitoring stack...${NC}"
cd "$MONITORING_DIR"
docker-compose up -d

# Create a script to import Grafana dashboards
cat > "$MONITORING_DIR/import_dashboards.sh" << 'EOL'
#!/bin/bash

# Wait for Grafana to be ready
until curl -s http://localhost:3000/api/health; do
    echo "Waiting for Grafana to be ready..."
    sleep 5
done

# Import dashboards
for dashboard in /etc/grafana/provisioning/dashboards/*.json; do
    echo "Importing dashboard: $dashboard"
    curl -X POST \
        -H "Content-Type: application/json" \
        -H "Accept: application/json" \
        -d @"$dashboard" \
        "http://admin:admin@localhost:3000/api/dashboards/db"
done

echo "Dashboards imported successfully!"
EOL

chmod +x "$MONITORING_DIR/import_dashboards.sh"

# Create a systemd service for the monitoring stack
cat > /etc/systemd/system/monitoring.service << EOL
[Unit]
Description=Monitoring Stack (Prometheus + Grafana)
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=$MONITORING_DIR
ExecStart=/usr/bin/docker-compose up -d
ExecStop=/usr/bin/docker-compose down
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOL

# Enable and start the monitoring service
systemctl daemon-reload
systemctl enable monitoring.service
systemctl start monitoring.service

echo -e "\n${GREEN}Monitoring stack has been set up successfully!${NC}"
echo -e "\n${YELLOW}Access the monitoring tools at:${NC}"
echo -e "- Prometheus: http://localhost:9090"
echo -e "- Grafana:    http://localhost:3000 (username: admin, password: admin)"
echo -e "\n${YELLOW}To import Grafana dashboards, run:${NC}"
echo "$MONITORING_DIR/import_dashboards.sh"

# Add monitoring to the application's .env file
if [ -f "/opt/nsm/.env" ]; then
    echo -e "\n${YELLOW}Adding monitoring configuration to the application...${NC}"
    echo "" >> /opt/nsm/.env
    echo "# Monitoring" >> /opt/nsm/.env
    echo "PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus_multiproc_dir" >> /opt/nsm/.env
    echo "METRICS_ENABLED=True" >> /opt/nsm/.env
    
    # Restart the application to apply changes
    if systemctl is-active --quiet nsm; then
        systemctl restart nsm
        echo -e "${GREEN}Application has been restarted with monitoring enabled.${NC}"
    fi
fi

echo -e "\n${GREEN}Monitoring setup completed!${NC}"
