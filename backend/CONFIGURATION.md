# Configuration Guide

This document provides comprehensive information about configuring the Network Security Monitor backend application.

## Overview

The application uses environment variables for configuration, with validation performed at startup to ensure all required settings are properly configured.

## Configuration Files

- `backend/.env.example` - Backend-specific configuration template
- `.env.example` - Docker Compose configuration template
- Copy these files to `.env` and update values for your environment

## Required Configuration

### Critical Security Settings

These settings **MUST** be changed from their default values:

```bash
# REQUIRED: Change from default value
SECRET_KEY=your-secure-32-character-secret-key

# REQUIRED: Database credentials
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_secure_db_password
POSTGRES_DB=your_database_name
POSTGRES_SERVER=your_db_host

# RECOMMENDED: Change default passwords
REDIS_PASSWORD=your_redis_password
RABBITMQ_USER=your_rabbitmq_user
RABBITMQ_PASSWORD=your_rabbitmq_password
```

### Environment-Specific Settings

#### Development Environment
```bash
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG
```

#### Production Environment
```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
SENTRY_DSN=your_sentry_dsn_for_error_tracking
```

## Configuration Validation

The application performs comprehensive validation at startup:

### Database Configuration
- Validates all required database connection parameters
- Checks port ranges (1-65535)
- Constructs and validates connection URLs

### Security Configuration
- Ensures SECRET_KEY is changed from default
- Validates SECRET_KEY length (minimum 32 characters)
- Checks production security settings

### Service Configuration
- Validates Redis connection parameters
- Validates RabbitMQ connection parameters
- Checks file system permissions for logs and data directories

## Configuration Categories

### 1. Application Settings
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `APP_NAME` | No | "Network Security Monitor" | Application name |
| `DEBUG` | No | false | Enable debug mode |
| `ENVIRONMENT` | Yes | production | Environment: development/staging/production |

### 2. API Configuration
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `API_V1_STR` | No | "/api/v1" | API version prefix |
| `SECRET_KEY` | Yes | - | JWT secret key (min 32 chars) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | 1440 | JWT expiration (minutes) |

### 3. Database Configuration
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `POSTGRES_SERVER` | Yes | - | PostgreSQL hostname |
| `POSTGRES_USER` | Yes | - | PostgreSQL username |
| `POSTGRES_PASSWORD` | Yes | - | PostgreSQL password |
| `POSTGRES_DB` | Yes | - | PostgreSQL database name |
| `POSTGRES_PORT` | No | 5432 | PostgreSQL port |
| `DATABASE_URL` | No | - | Complete database URL (overrides above) |

### 4. Redis Configuration
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `REDIS_HOST` | No | localhost | Redis hostname |
| `REDIS_PORT` | No | 6379 | Redis port |
| `REDIS_DB` | No | 0 | Redis database number (0-15) |
| `REDIS_PASSWORD` | No | - | Redis password (if auth enabled) |
| `REDIS_URL` | No | - | Complete Redis URL (overrides above) |

### 5. Message Queue Configuration
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `RABBITMQ_HOST` | No | localhost | RabbitMQ hostname |
| `RABBITMQ_PORT` | No | 5672 | RabbitMQ port |
| `RABBITMQ_USER` | No | guest | RabbitMQ username |
| `RABBITMQ_PASSWORD` | No | guest | RabbitMQ password |
| `RABBITMQ_VHOST` | No | / | RabbitMQ virtual host |
| `RABBITMQ_URL` | No | - | Complete RabbitMQ URL (overrides above) |

### 6. Security Settings
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `SECURITY_BCRYPT_ROUNDS` | No | 12 | BCrypt hashing rounds (4-20) |
| `CORS_ORIGINS` | No | ["http://localhost:3000"] | Allowed CORS origins |

### 7. Monitoring & Logging
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `LOG_LEVEL` | No | INFO | Logging level |
| `SENTRY_DSN` | No | - | Sentry DSN for error tracking |

### 8. Rate Limiting
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `RATE_LIMIT_ENABLED` | No | true | Enable rate limiting |
| `RATE_LIMIT` | No | "100/minute" | Rate limit format |

### 9. Network Monitoring
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `NETWORK_INTERFACE` | No | - | Network interface for monitoring |
| `PACKET_CAPTURE_ENABLED` | No | true | Enable packet capture |

### 10. Machine Learning
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `THREAT_DETECTION_ENABLED` | No | true | Enable ML threat detection |
| `ML_MODEL_PATH` | No | - | Custom ML model path |

## Validation Endpoints

The application provides endpoints to check configuration status:

- `GET /config/status` - Get configuration validation results
- `GET /health/detailed` - Get system health including configuration

## Error Handling

### Configuration Errors
- **Development**: Application continues with warnings
- **Production**: Application fails to start with configuration errors

### Common Issues

1. **SECRET_KEY not changed**
   ```
   Error: SECRET_KEY must be changed from default value
   Solution: Set a unique 32+ character secret key
   ```

2. **Database connection failed**
   ```
   Error: Database configuration missing required field: POSTGRES_PASSWORD
   Solution: Set all required database environment variables
   ```

3. **Invalid port numbers**
   ```
   Error: Invalid PostgreSQL port: 99999
   Solution: Use valid port numbers (1-65535)
   ```

## Best Practices

### Security
1. Always change default passwords and secret keys
2. Use strong, unique passwords for all services
3. Enable Sentry error tracking in production
4. Disable debug mode in production

### Performance
1. Configure appropriate connection pool sizes
2. Set reasonable rate limits
3. Use appropriate log levels (INFO or WARNING in production)

### Monitoring
1. Configure Sentry DSN for error tracking
2. Set up proper log rotation
3. Monitor configuration validation status

## Environment-Specific Examples

### Local Development
```bash
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=nsm_db
```

### Docker Development
```bash
ENVIRONMENT=development
DEBUG=true
SECRET_KEY=dev-secret-key-change-in-production-min-32-chars
POSTGRES_SERVER=db
REDIS_HOST=redis
RABBITMQ_HOST=rabbitmq
```

### Production
```bash
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=your-production-secret-key-32-chars-minimum
POSTGRES_SERVER=prod-db.example.com
POSTGRES_USER=nsm_prod_user
POSTGRES_PASSWORD=secure_production_password
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project
```

## Troubleshooting

### Configuration Validation Failed
1. Check the application logs for specific validation errors
2. Use the `/config/status` endpoint to get detailed validation results
3. Ensure all required environment variables are set
4. Verify that secret keys are changed from default values

### Service Connection Issues
1. Verify service hostnames and ports
2. Check network connectivity between services
3. Ensure services are running and accessible
4. Review firewall and security group settings

For additional help, check the application logs or use the configuration status endpoint for detailed validation information.