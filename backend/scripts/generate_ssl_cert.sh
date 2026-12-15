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
CERT_DIR="/etc/ssl/nsm"
DAYS=3650
KEY_SIZE=4096
COUNTRY="US"
STATE="California"
LOCALITY="San Francisco"
ORGANIZATION="Network Security Monitor"
ORG_UNIT="Development"
EMAIL="admin@example.com"

# Create SSL directory if it doesn't exist
mkdir -p "$CERT_DIR"
chmod 700 "$CERT_DIR"

# Generate private key
echo -e "${YELLOW}Generating private key...${NC}"
openssl genrsa -out "$CERT_DIR/nsm.key" $KEY_SIZE
chmod 600 "$CERT_DIR/nsm.key"

# Generate certificate signing request (CSR)
echo -e "${YELLOW}Generating certificate signing request...${NC}"
openssl req -new -key "$CERT_DIR/nsm.key" -out "$CERT_DIR/nsm.csr" \
    -subj "/C=$COUNTRY/ST=$STATE/L=$LOCALITY/O=$ORGANIZATION/OU=$ORG_UNIT/emailAddress=$EMAIL/CN=localhost"

# Generate self-signed certificate
echo -e "${YELLOW}Generating self-signed certificate...${NC}"
openssl x509 -req -days $DAYS -in "$CERT_DIR/nsm.csr" -signkey "$CERT_DIR/nsm.key" -out "$CERT_DIR/nsm.crt"

# Set proper permissions
chmod 644 "$CERT_DIR/nsm.crt"
chmod 644 "$CERT_DIR/nsm.csr"

# Create combined PEM file (required by some applications)
cat "$CERT_DIR/nsm.crt" "$CERT_DIR/nsm.key" > "$CERT_DIR/nsm.pem"
chmod 600 "$CERT_DIR/nsm.pem"

# Create DH parameters (for perfect forward secrecy)
echo -e "${YELLOW}Generating DH parameters (this may take a while)...${NC}"
openssl dhparam -out "$CERT_DIR/dhparam.pem" 4096
chmod 600 "$CERT_DIR/dhparam.pem"

# Create a script to view certificate details
cat > "/usr/local/bin/view-cert" << 'EOL'
#!/bin/bash

CERT_FILE="$1"

if [ -z "$CERT_FILE" ]; then
    echo "Usage: view-cert <certificate_file>"
    exit 1
fi

if [ ! -f "$CERT_FILE" ]; then
    echo "Error: Certificate file not found: $CERT_FILE"
    exit 1
fi

echo "=== Certificate Details ==="
openssl x509 -in "$CERT_FILE" -noout -text

echo -e "\n=== Certificate Validity ==="
openssl x509 -in "$CERT_FILE" -noout -dates

echo -e "\n=== Certificate Subject ==="
openssl x509 -in "$CERT_FILE" -noout -subject

echo -e "\n=== Certificate Issuer ==="
openssl x509 -in "$CERT_FILE" -noout -issuer

echo -e "\n=== Certificate Fingerprint ==="
openssl x509 -in "$CERT_FILE" -noout -fingerprint -sha256
EOL

chmod +x "/usr/local/bin/view-cert"

# Create a script to renew the certificate
cat > "/usr/local/bin/renew-ssl-cert" << EOL
#!/bin/bash

# Exit on error
set -e

# Colors
GREEN='\\033[0;32m'
YELLOW='\\033[1;33m'
NC='\\033[0m' # No Color

CERT_DIR="/etc/ssl/nsm"
DAYS=3650

echo -e "${YELLOW}Renewing SSL certificate...${NC}"

# Backup old certificate
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "${CERT_DIR}/backup"
cp "${CERT_DIR}/nsm.crt" "${CERT_DIR}/backup/nsm.crt.${TIMESTAMP}"
cp "${CERT_DIR}/nsm.key" "${CERT_DIR}/backup/nsm.key.${TIMESTAMP}"

# Generate new certificate
openssl x509 -x509toreq -in "${CERT_DIR}/nsm.crt" -signkey "${CERT_DIR}/nsm.key" -out "${CERT_DIR}/nsm.csr"
openssl x509 -req -days ${DAYS} -in "${CERT_DIR}/nsm.csr" -signkey "${CERT_DIR}/nsm.key" -out "${CERT_DIR}/nsm.crt"

# Recreate combined PEM file
cat "${CERT_DIR}/nsm.crt" "${CERT_DIR}/nsm.key" > "${CERT_DIR}/nsm.pem"

echo -e "${GREEN}SSL certificate has been renewed successfully!${NC}"
echo -e "Old certificates have been backed up to ${CERT_DIR}/backup/"

# Restart services that use the certificate
if systemctl is-active --quiet nginx; then
    echo -e "${YELLOW}Restarting Nginx...${NC}"
    systemctl restart nginx
fi

if systemctl is-active --quiet nsm; then
    echo -e "${YELLOW}Restarting NSM service...${NC}"
    systemctl restart nsm
fi

echo -e "${GREEN}Certificate renewal completed!${NC}"
EOL

chmod +x "/usr/local/bin/renew-ssl-cert"

# Create a cron job to automatically renew the certificate before it expires
(crontab -l 2>/dev/null; echo "0 0 1 * * /usr/local/bin/renew-ssl-cert") | crontab -

echo -e "\n${GREEN}SSL certificate generation completed successfully!${NC}"
echo -e "\n${YELLOW}Certificate files:${NC}"
echo -e "- Private key:        ${CERT_DIR}/nsm.key"
echo -e "- Certificate:        ${CERT_DIR}/nsm.crt"
echo -e "- Combined PEM:       ${CERT_DIR}/nsm.pem"
echo -e "- DH parameters:      ${CERT_DIR}/dhparam.pem"

echo -e "\n${YELLOW}Available commands:${NC}"
echo -e "- View certificate:   ${GREEN}view-cert ${CERT_DIR}/nsm.crt${NC}"
echo -e "- Renew certificate:  ${GREEN}renew-ssl-cert${NC}"

echo -e "\n${YELLOW}Note:${NC} For production use, please obtain a certificate from a trusted Certificate Authority (CA) like Let's Encrypt."
