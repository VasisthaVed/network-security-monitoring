# Docker Configuration and Deployment Guide

This document provides comprehensive information about the Docker setup for the Network Security Monitor system.

## Overview

The system uses Docker containers for all components:
- **Backend**: FastAPI application with Python 3.11
- **Frontend**: React application served by Nginx
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **Message Queue**: RabbitMQ 3.11
- **IDS/IPS**: Suricata

## Docker Compose Files

### 1. `docker-compose.yml` (Main/Default)
- Production-ready configuration
- Uses standard Dockerfiles
- Suitable for most deployments

### 2. `docker-compose.dev.yml` (Development)
- Development-optimized configuration
- Includes debugging features
- Hot-reload enabled for development

### 3. `docker-compose.prod.yml` (Production)
- Production-optimized configuration
- Uses multi-stage builds
- Resource limits and security hardening
- Non-root users for security

## Dockerfile Configurations

### Backend Dockerfiles

#### `backend/Dockerfile` (Standard)
- Python 3.11 slim base image
- Multi-stage build for smaller image size
- Non-root user for security
- Health checks included

#### `backend/Dockerfile.prod` (Production)
- Optimized for production deployment
- Uses Gunicorn with Uvicorn workers
- Excludes development dependencies
- Enhanced security configurations

### Frontend Dockerfiles

#### `frontend/Dockerfile` (Standard)
- Node.js 18 Alpine for building
- Nginx Alpine for serving
- Non-root user configuration
- Health checks included

#### `frontend/Dockerfile.prod` (Production)
- Production-optimized build
- Advanced Nginx configuration
- Security headers and optimizations
- Compressed assets

## Quick Start

### Development Environment

```bash
# Using PowerShell script (Windows)
.\scripts\docker-build.ps1 -Environment dev -Action up

# Using Bash script (Linux/Mac)
./scripts/docker-build.sh --env dev --action up

# Manual Docker Compose
docker-compose -f docker-compose.dev.yml up -d
```

### Production Environment

```bash
# Using PowerShell script (Windows)
.\scripts\docker-build.ps1 -Environment prod -Action up

# Using Bash script (Linux/Mac)
./scripts/docker-build.sh --env prod --action up

# Manual Docker Compose
docker-compose -f docker-compose.prod.yml up -d
```

## Environment Configuration

### Required Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Database
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=nsm_db

# Redis
REDIS_PASSWORD=your_redis_password

# RabbitMQ
RABBITMQ_DEFAULT_USER=your_rabbitmq_user
RABBITMQ_DEFAULT_PASS=your_rabbitmq_password

# Security
SECRET_KEY=your-32-character-secret-key
JWT_SECRET_KEY=your-jwt-secret-key

# Frontend URLs (for production)
REACT_APP_API_URL=https://yourdomain.com
REACT_APP_WS_URL=wss://yourdomain.com/ws
```

## Service Dependencies

The services start in the following order:
1. **Database** (PostgreSQL)
2. **Redis** (Cache)
3. **RabbitMQ** (Message Queue)
4. **Backend** (API Server)
5. **Frontend** (Web Interface)
6. **Suricata** (IDS/IPS)

Each service waits for its dependencies to be healthy before starting.

## Health Checks

All services include health checks:

- **Backend**: HTTP endpoint `/health`
- **Frontend**: HTTP response check
- **Database**: `pg_isready` command
- **Redis**: `PING` command
- **RabbitMQ**: `rabbitmq-diagnostics check_running`
- **Suricata**: Process check

## Volume Management

### Persistent Volumes

- `postgres_data`: Database data
- `redis_data`: Redis persistence
- `rabbitmq_data`: RabbitMQ data
- `suricata_logs`: IDS/IPS logs
- `suricata_config`: IDS/IPS configuration

### Log Volumes

- `backend_logs`: Application logs
- `frontend_logs`: Nginx access/error logs

## Networking

### Development
- Uses default bridge network
- Services communicate via container names

### Production
- Custom bridge network with subnet `172.20.0.0/16`
- Enhanced security and isolation

## Port Mappings

| Service | Internal Port | External Port |
|---------|---------------|---------------|
| Backend | 8000 | 8000 |
| Frontend | 8080 | 3000 |
| Database | 5432 | 5432* |
| Redis | 6379 | 6379* |
| RabbitMQ | 5672, 15672 | 5672*, 15672* |

*Only exposed in development environment

## Security Features

### Production Security
- Non-root users in all containers
- Security headers in Nginx
- Resource limits
- Network isolation
- Secrets management via environment variables

### Development Security
- Basic security measures
- Debug access enabled
- Port exposure for development tools

## Troubleshooting

### Common Issues

1. **Port Conflicts**
   ```bash
   # Check what's using the port
   netstat -ano | findstr :8000
   
   # Stop conflicting services or change ports
   ```

2. **Permission Issues**
   ```bash
   # Ensure proper file permissions
   # On Linux/Mac: chmod +x scripts/*.sh
   ```

3. **Build Failures**
   ```bash
   # Clean build with no cache
   docker-compose build --no-cache --pull
   ```

4. **Database Connection Issues**
   ```bash
   # Check database logs
   docker-compose logs db
   
   # Verify environment variables
   docker-compose config
   ```

### Useful Commands

```bash
# View all container status
docker-compose ps

# View logs for all services
docker-compose logs -f

# View logs for specific service
docker-compose logs -f backend

# Execute command in running container
docker-compose exec backend bash

# Restart specific service
docker-compose restart backend

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v

# Clean up unused Docker resources
docker system prune -f
```

## Performance Optimization

### Production Optimizations
- Multi-stage builds reduce image size
- Gunicorn with multiple workers
- Nginx with gzip compression
- Resource limits prevent resource exhaustion
- Health checks ensure service reliability

### Development Optimizations
- Volume mounts for hot-reload
- Debug mode enabled
- Simplified configurations
- Direct port access for debugging

## Monitoring and Logging

### Log Aggregation
- All services log to stdout/stderr
- Docker handles log collection
- Logs available via `docker-compose logs`

### Health Monitoring
- Built-in health checks for all services
- Automatic restart on health check failure
- Service dependency management

## Backup and Recovery

### Database Backup
```bash
# Create backup
docker-compose exec db pg_dump -U $POSTGRES_USER $POSTGRES_DB > backup.sql

# Restore backup
docker-compose exec -T db psql -U $POSTGRES_USER $POSTGRES_DB < backup.sql
```

### Volume Backup
```bash
# Backup volumes
docker run --rm -v nsm_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz -C /data .
```

## Scaling

### Horizontal Scaling
```bash
# Scale backend service
docker-compose up -d --scale backend=3

# Use load balancer for multiple instances
```

### Resource Scaling
- Adjust resource limits in production compose file
- Monitor resource usage with `docker stats`
- Scale based on application metrics

## CI/CD Integration

### Build Pipeline
1. Run tests in containers
2. Build production images
3. Push to registry
4. Deploy to target environment

### Example GitHub Actions
```yaml
- name: Build and test
  run: |
    docker-compose -f docker-compose.dev.yml build
    docker-compose -f docker-compose.dev.yml run --rm backend pytest
```

## Support

For issues related to Docker configuration:
1. Check this documentation
2. Review Docker Compose logs
3. Verify environment configuration
4. Check service health status
5. Consult application-specific documentation