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

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to get the default network interface
get_default_interface() {
    ip route | grep '^default' | awk '{print $5}'
}

# Function to detect the Linux distribution
get_linux_distribution() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        echo "$ID"
    elif [ -f /etc/redhat-release ]; then
        echo "rhel"
    elif [ -f /etc/debian_version ]; then
        echo "debian"
    else
        echo "unknown"
    fi
}

# Function to install UFW (Uncomplicated Firewall)
install_ufw() {
    local distro=$1
    
    echo -e "${YELLOW}Installing UFW...${NC}"
    
    case $distro in
        ubuntu|debian)
            apt-get update
            apt-get install -y ufw
            ;;
        centos|rhel|fedora)
            yum install -y ufw
            systemctl enable ufw
            systemctl start ufw
            ;;
        *)
            echo -e "${RED}Unsupported distribution for UFW installation${NC}"
            return 1
            ;;
    esac
}

# Function to install firewalld
install_firewalld() {
    local distro=$1
    
    echo -e "${YELLOW}Installing firewalld...${NC}"
    
    case $distro in
        ubuntu|debian)
            apt-get update
            apt-get install -y firewalld
            ;;
        centos|rhel|fedora)
            yum install -y firewalld
            ;;
        *)
            echo -e "${RED}Unsupported distribution for firewalld installation${NC}"
            return 1
            ;;
    esac
    
    systemctl enable firewalld
    systemctl start firewalld
}

# Function to configure UFW
configure_ufw() {
    echo -e "${YELLOW}Configuring UFW...${NC}"
    
    # Reset UFW to default settings
    echo -e "${YELLOW}Resetting UFW to default settings...${NC}"
    ufw --force reset
    
    # Set default policies
    echo -e "${YELLOW}Setting default policies...${NC}"
    ufw default deny incoming
    ufw default allow outgoing
    
    # Allow SSH (customize the port if needed)
    echo -e "${YELLOW}Configuring allowed services...${NC}"
    ufw allow 22/tcp comment 'SSH'
    
    # Allow HTTP/HTTPS
    ufw allow 80/tcp comment 'HTTP'
    ufw allow 443/tcp comment 'HTTPS'
    
    # Allow application ports
    ufw allow 8000/tcp comment 'NSM API'
    
    # Allow database access (only from localhost)
    ufw allow from 127.0.0.1 to any port 5432 proto tcp comment 'PostgreSQL'
    ufw allow from ::1 to any port 5432 proto tcp comment 'PostgreSQL IPv6'
    
    # Allow Redis (only from localhost)
    ufw allow from 127.0.0.1 to any port 6379 proto tcp comment 'Redis'
    ufw allow from ::1 to any port 6379 proto tcp comment 'Redis IPv6'
    
    # Allow monitoring ports (only from localhost)
    ufw allow from 127.0.0.1 to any port 9090 proto tcp comment 'Prometheus'
    ufw allow from 127.0.0.1 to any port 3000 proto tcp comment 'Grafana'
    ufw allow from 127.0.0.1 to any port 9100 proto tcp comment 'Node Exporter'
    
    # Enable UFW
    echo -e "${YELLOW}Enabling UFW...${NC}"
    ufw --force enable
    
    # Show status
    echo -e "${YELLOW}Firewall status:${NC}"
    ufw status verbose
}

# Function to configure firewalld
configure_firewalld() {
    echo -e "${YELLOW}Configuring firewalld...${NC}"
    
    # Start and enable firewalld if not running
    if ! systemctl is-active --quiet firewalld; then
        systemctl start firewalld
        systemctl enable firewalld
    fi
    
    # Set default zone to public
    firewall-cmd --set-default-zone=public
    
    # Reset firewalld to default settings
    echo -e "${YELLOW}Resetting firewalld to default settings...${NC}"
    firewall-cmd --reload
    
    # Add services
    echo -e "${YELLOW}Configuring allowed services...${NC}"
    firewall-cmd --permanent --add-service=ssh
    firewall-cmd --permanent --add-service=http
    firewall-cmd --permanent --add-service=https
    
    # Add application ports
    firewall-cmd --permanent --add-port=8000/tcp
    
    # Add monitoring ports (restricted to localhost)
    firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="127.0.0.1" port protocol="tcp" port="9090" accept'
    firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="127.0.0.1" port protocol="tcp" port="3000" accept'
    firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="127.0.0.1" port protocol="tcp" port="9100" accept'
    
    # Reload firewalld
    echo -e "${YELLOW}Reloading firewalld...${NC}"
    firewall-cmd --reload
    
    # Show status
    echo -e "${YELLOW}Firewall status:${NC}"
    firewall-cmd --list-all
}

# Main function
main() {
    echo -e "${GREEN}=== Network Security Monitor Firewall Setup ===${NC}\n"
    
    # Detect Linux distribution
    DISTRO=$(get_linux_distribution)
    echo -e "Detected distribution: ${YELLOW}$DISTRO${NC}"
    
    # Check if UFW or firewalld is installed
    if command_exists ufw; then
        echo -e "${GREEN}UFW is already installed.${NC}"
        configure_ufw
    elif command_exists firewall-cmd; then
        echo -e "${GREEN}firewalld is already installed.${NC}"
        configure_firewalld
    else
        # Ask user which firewall to install
        echo -e "${YELLOW}No firewall detected. Which firewall would you like to install?${NC}"
        echo "1. UFW (Uncomplicated Firewall) - Recommended for Ubuntu/Debian"
        echo "2. firewalld - Recommended for CentOS/RHEL/Fedora"
        echo -n "Enter your choice (1 or 2): "
        read -r choice
        
        case $choice in
            1)
                install_ufw "$DISTRO"
                configure_ufw
                ;;
            2)
                install_firewalld "$DISTRO"
                configure_firewalld
                ;;
            *)
                echo -e "${RED}Invalid choice. Exiting...${NC}"
                exit 1
                ;;
        esac
    fi
    
    echo -e "\n${GREEN}Firewall setup completed successfully!${NC}"
    echo -e "\n${YELLOW}Note:${NC} Make sure SSH access is properly configured before disconnecting your current session."
}

# Run main function
main
