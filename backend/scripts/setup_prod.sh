#!/bin/bash

# Exit on error
set -e

echo "Setting up production environment..."

# Install system dependencies
echo "Installing system dependencies..."
sudo apt-get update
sudo apt-get install -y \
    python3 \
    python3-pip \
    python3-venv \
    postgresql \
    postgresql-contrib \
    redis-server \
    nginx \
    supervisor \
    ufw \
    certbot \
    python3-certbot-nginx

# Create a non-root user for the application
echo "Creating application user..."
if ! id -u nsm >/dev/null 2>&1; then
    sudo useradd -m -s /bin/bash nsm
    sudo usermod -aG nsm $(whoami)
fi

# Create application directory
APP_DIR="/opt/nsm"
sudo mkdir -p $APP_DIR
sudo chown -R nsm:nsm $APP_DIR
sudo chmod -R 755 $APP_DIR

# Create log directory
LOG_DIR="/var/log/nsm"
sudo mkdir -p $LOG_DIR
sudo chown -R nsm:nsm $LOG_DIR
sudo chmod -R 755 $LOG_DIR

# Create virtual environment
echo "Creating virtual environment..."
sudo -u nsm bash -c "
    cd $APP_DIR
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    pip install gunicorn uvicorn[standard]
"

# Create .env file
if [ ! -f "$APP_DIR/.env" ]; then
    echo "Creating .env file..."
    sudo -u nsm cp $APP_DIR/.env.example $APP_DIR/.env
    
    # Generate a random secret key
    SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    sudo sed -i "s/SECRET_KEY=.*/SECRET_KEY=$SECRET_KEY/" $APP_DIR/.env
    
    # Set production environment
    sudo sed -i 's/DEBUG=.*/DEBUG=False/' $APP_DIR/.env
    sudo sed -i 's/ENVIRONMENT=.*/ENVIRONMENT=production/' $APP_DIR/.env
    
    echo "Please update the .env file with your production configuration."
    echo "File location: $APP_DIR/.env"
fi

# Configure PostgreSQL
echo "Configuring PostgreSQL..."
sudo -u postgres psql -c "CREATE USER nsm WITH PASSWORD 'nsm_password';" || true
sudo -u postgres psql -c "CREATE DATABASE nsm_db OWNER nsm;" || true
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE nsm_db TO nsm;"

# Configure Redis
echo "Configuring Redis..."
sudo sed -i 's/supervised no/supervised systemd/' /etc/redis/redis.conf
sudo systemctl restart redis

# Configure Nginx
echo "Configuring Nginx..."
sudo cp $APP_DIR/deployment/nginx/nsm /etc/nginx/sites-available/nsm
sudo ln -sf /etc/nginx/sites-available/nsm /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# Configure Supervisor
echo "Configuring Supervisor..."
sudo cp $APP_DIR/deployment/supervisor/nsm.conf /etc/supervisor/conf.d/nsm.conf
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start nsm

# Configure UFW (firewall)
echo "Configuring firewall..."
sudo ufw allow 'Nginx Full'
sudo ufw allow 'OpenSSH'
sudo ufw enable

# Set up Let's Encrypt SSL certificate
echo "Setting up SSL certificate..."
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Set up log rotation
echo "Configuring log rotation..."
sudo cp $APP_DIR/deployment/logrotate/nsm /etc/logrotate.d/nsm

# Set up backups
echo "Setting up backups..."
sudo mkdir -p /backup/nsm
sudo chown -R nsm:nsm /backup/nsm
sudo chmod -R 755 /backup/nsm

# Add backup script to crontab
(crontab -l 2>/dev/null; echo "0 2 * * * /bin/bash $APP_DIR/scripts/backup.sh") | crontab -

# Set permissions
echo "Setting permissions..."
sudo chown -R nsm:nsm $APP_DIR
sudo find $APP_DIR -type d -exec chmod 755 {} \;
sudo find $APP_DIR -type f -exec chmod 644 {} \;
sudo chmod +x $APP_DIR/scripts/*.sh

# Create systemd service
echo "Creating systemd service..."
sudo cp $APP_DIR/deployment/systemd/nsm.service /etc/systemd/system/nsm.service
sudo systemctl daemon-reload
sudo systemctl enable nsm
sudo systemctl start nsm

echo "Production environment setup complete!"
echo "Please review the configuration and restart the services:"
echo "  sudo systemctl restart nsm nginx redis postgresql"
