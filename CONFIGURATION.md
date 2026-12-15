# Configuration Guide

This document provides comprehensive information about configuring the Network Security Monitoring and Threat Detection System.

## Overview

The system uses environment variables for configuration across all services. Configuration files are organized as follows:

- **Root `.env.example`**: Docker Compose orchestration variables
- **Backend `backend/.env.example`**: Backend API service configuration
- **Frontend `frontend/.env.example`**: React frontend application configuration

## Quick Start

1. Copy the example files to create your configuration:
   ```bash
   cp .env.example .env
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```

2. Update the required variables marked with `[REQUIRED]` in each file
3. Change all default passwords and secret keys
4. Validate your configuration using the built-in validation tools

## Configuration Files

### Root Environment File (`.env`)

Used by Docker Compose for container orchestration and shared variables.

#### Required Variables

| Variable | Description | Example | Notes |
|----------|-------------|---------|-------|
| `APP_ENV` | Application environment | `production` | Options: development, staging, production |
| `SECRET_KEY` | Application secret key | `your-32-char-secret-key-here` | Min 32 characters, change from default |
| `POSTGRES_USER` | Database username | `postgres` | Database user account |
| `POSTGRES_PASSWORD` | Database password | `secure_postgres_password` | **CHANGE THIS** |
| `POSTGRES_DB` | Database name | `nsm_db` | Database name to create |
| `RABBITMQ_DEFAULT_USER` | RabbitMQ username | `nsm_user` | **CHANGE THIS** |
| `RABBITMQ_DEFAULT_PASS` | RabbitMQ password | `secure_rabbitmq_pass` | **CHANGE THIS** |
| `JWT_SECRET_KEY` | JWT signing key | `your-jwt-secret-32-chars` | **CHANGE THIS** |

#### Optional Variables

| Variable | Description | Default | Notes |
|----------|-------------|---------|-------|
| `DEBUG` | Debug mode | `false` | Set to `true` only for development |
| `REDIS_PASSWORD` | Redis password | `secure_redis_password` | Recommended for security |
| `LOG_LEVEL` | Logging level | `INFO` | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `ENABLE_ML_DETECTION` | ML threat detection | `true` | Enable/disable ML features |
| `GRAFANA_ADMIN_PASSWORD` | Grafana admin password | `secure_grafana_pass` | **CHANGE THIS** |

### Backend Configuration (`backend/.env`)

Backend-specific configuration for the FastAPI application.

#### Required Variables

| Variable | Description | Example | Notes |
|----------|-------------|---------|-------|
| `SECRET_KEY` | JWT secret key | `your-32-char-secret-key` | Min 32 characters |
| `POSTGRES_SERVER` | Database hostname | `localhost` | Use `db` for Docker |
| `POSTGRES_USER` | Database username | `postgres` | Must match root config |
| `POSTGRES_PASSWORD` | Database password | `secure_password` | Must match root config |
| `POSTGRES_DB` | Database name | `nsm_db` | Must match root config |

#### Optional Variables

| Variable | Description | Default | Notes |
|----------|-------------|---------|-------|
| `ENVIRONMENT` | Application environment | `production` | development, staging, production |
| `DEBUG` | Debug mode | `false` | Enable detailed error messages |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:3000"]` | JSON array format |
| `REDIS_HOST` | Redis hostname | `localhost` | Use `redis` for Docker |
| `RABBITMQ_HOST` | RabbitMQ hostname | `localhost` | Use `rabbitmq` for Docker |
| `LOG_LEVEL` | Logging level | `INFO` | DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `SENTRY_DSN` | Error tracking DSN | `` | Optional but recommended for production |

### Frontend Configuration (`frontend/.env`)

React application configuration (all variables must start with `REACT_APP_`).

#### Required Variables

| Variable | Description | Example | Notes |
|----------|-------------|---------|-------|
| `REACT_APP_API_URL` | Backend API URL | `http://localhost:8000/api/v1` | Must match backend URL |
| `REACT_APP_WS_URL` | WebSocket URL | `ws://localhost:8000/ws` | For real-time features |
| `REACT_APP_ENVIRONMENT` | Frontend environment | `production` | development, staging, production |

#### Optional Variables

| Variable | Description | Default | Notes |
|----------|-------------|---------|-------|
| `REACT_APP_THEME` | UI theme | `dark` | light, dark, auto |
| `REACT_APP_ENABLE_DEBUG` | Debug mode | `false` | Development only |
| `REACT_APP_DEFAULT_REFRESH_INTERVAL` | Data refresh interval | `30000` | Milliseconds |
| `REACT_APP_SENTRY_DSN` | Error tracking DSN | `` | Optional error tracking |

## Environment-Specific Configuration

### Development Environment

For local development, use these settings:

```bash
# Root .env
APP_ENV=development
DEBUG=true
LOG_LEVEL=DEBUG

# Backend .env
ENVIRONMENT=development
DEBUG=true
POSTGRES_SERVER=localhost
REDIS_HOST=localhost
RABBITMQ_HOST=localhost

# Frontend .env
REACT_APP_ENVIRONMENT=development
REACT_APP_ENABLE_DEBUG=true
REACT_APP_API_URL=http://localhost:8000/api/v1
```

### Docker/Container Environment

For containerized deployment:

```bash
# Root .env (Docker Compose uses these)
POSTGRES_HOST=db
REDIS_HOST=redis
RABBITMQ_HOST=rabbitmq

# Backend .env
POSTGRES_SERVER=db
REDIS_HOST=redis
RABBITMQ_HOST=rabbitmq

# Frontend .env
REACT_APP_API_URL=http://backend:8000/api/v1
REACT_APP_WS_URL=ws://backend:8000/ws
```

### Production Environment

For production deployment:

```bash
# Root .env
APP_ENV=production
DEBUG=false
LOG_LEVEL=INFO

# Backend .env
ENVIRONMENT=production
DEBUG=false
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project

# Frontend .env
REACT_APP_ENVIRONMENT=production
REACT_APP_ENABLE_DEBUG=false
```

## Security Considerations

### Required Security Changes

**⚠️ CRITICAL: Change these default values before deployment:**

1. `SECRET_KEY` - Application secret key (min 32 characters)
2. `JWT_SECRET_KEY` - JWT signing key (min 32 characters)
3. `POSTGRES_PASSWORD` - Database password
4. `RABBITMQ_DEFAULT_USER` and `RABBITMQ_DEFAULT_PASS` - Message queue credentials
5. `REDIS_PASSWORD` - Redis password (recommended)
6. `GRAFANA_ADMIN_PASSWORD` - Grafana admin password

### Security Best Practices

1. **Use strong passwords**: Minimum 16 characters with mixed case, numbers, and symbols
2. **Rotate secrets regularly**: Change passwords and keys periodically
3. **Limit CORS origins**: Only allow necessary frontend domains
4. **Enable authentication**: Set passwords for Redis and other services
5. **Use HTTPS in production**: Configure SSL/TLS certificates
6. **Monitor access**: Enable logging and monitoring for security events

## Configuration Validation

The system includes built-in configuration validation:

### Automatic Validation

- **Startup validation**: Configuration is validated when the application starts
- **Type checking**: Environment variables are validated for correct types and formats
- **Required field checking**: Missing required variables will cause startup failure
- **Security validation**: Warns about default passwords and insecure settings

### Manual Validation

Check configuration status using the API endpoint:

```bash
curl http://localhost:8000/config/status
```

### Validation Errors

Common validation errors and solutions:

| Error | Cause | Solution |
|-------|-------|----------|
| `SECRET_KEY must be at least 32 characters` | Short secret key | Generate a longer secret key |
| `SECRET_KEY must be changed from default` | Using default value | Change to a unique value |
| `Database configuration missing required field` | Missing database config | Set all required database variables |
| `Invalid PostgreSQL port` | Port out of range | Use port 1-65535 |
| `Configuration validation failed` | Multiple errors | Check logs for specific issues |

## Troubleshooting

### Common Issues

1. **Database connection failed**
   - Check `POSTGRES_*` variables match between files
   - Verify database service is running
   - Check network connectivity in Docker

2. **Redis connection failed**
   - Verify `REDIS_HOST` and `REDIS_PORT`
   - Check if Redis password is required
   - Ensure Redis service is healthy

3. **Frontend can't connect to backend**
   - Verify `REACT_APP_API_URL` matches backend URL
   - Check CORS configuration in backend
   - Ensure backend service is running

4. **WebSocket connection failed**
   - Check `REACT_APP_WS_URL` configuration
   - Verify WebSocket endpoint is available
   - Check firewall and proxy settings

### Debug Mode

Enable debug mode for detailed error information:

```bash
# Backend debug
DEBUG=true
LOG_LEVEL=DEBUG

# Frontend debug
REACT_APP_ENABLE_DEBUG=true
```

### Health Checks

Monitor service health:

```bash
# Simple health check
curl http://localhost:8000/health

# Detailed health check
curl http://localhost:8000/health/detailed

# Configuration status
curl http://localhost:8000/config/status
```

## Configuration Templates

### Minimal Development Setup

```bash
# .env
APP_ENV=development
SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=nsm_db

# backend/.env
ENVIRONMENT=development
SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=nsm_db

# frontend/.env
REACT_APP_ENVIRONMENT=development
REACT_APP_API_URL=http://localhost:8000/api/v1
REACT_APP_WS_URL=ws://localhost:8000/ws
```

### Production-Ready Setup

```bash
# .env
APP_ENV=production
SECRET_KEY=your-production-secret-key-32-chars-minimum
POSTGRES_USER=nsm_prod_user
POSTGRES_PASSWORD=your-secure-database-password-here
POSTGRES_DB=nsm_production
RABBITMQ_DEFAULT_USER=nsm_prod_user
RABBITMQ_DEFAULT_PASS=your-secure-rabbitmq-password
REDIS_PASSWORD=your-secure-redis-password
JWT_SECRET_KEY=your-jwt-secret-key-32-chars-minimum

# backend/.env
ENVIRONMENT=production
SECRET_KEY=your-production-secret-key-32-chars-minimum
POSTGRES_SERVER=db
POSTGRES_USER=nsm_prod_user
POSTGRES_PASSWORD=your-secure-database-password-here
POSTGRES_DB=nsm_production
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project
CORS_ORIGINS=["https://your-domain.com","https://www.your-domain.com"]

# frontend/.env
REACT_APP_ENVIRONMENT=production
REACT_APP_API_URL=https://api.your-domain.com/api/v1
REACT_APP_WS_URL=wss://api.your-domain.com/ws
```

## Support

For configuration issues:

1. Check this documentation
2. Review the validation error messages
3. Check application logs
4. Use the health check endpoints
5. Consult the troubleshooting section

Remember to never commit actual `.env` files to version control - only commit the `.env.example` templates.