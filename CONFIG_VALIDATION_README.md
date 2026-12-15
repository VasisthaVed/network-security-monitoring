# Configuration Validation

This document explains how to use the configuration validation tools included with the Network Security Monitor.

## Overview

The system includes comprehensive configuration validation to help identify and fix configuration issues before they cause runtime problems. Validation tools are available in multiple formats:

- **Python script**: `scripts/validate_config.py` - Cross-platform validation
- **PowerShell script**: `scripts/validate_config.ps1` - Windows-native validation  
- **API endpoints**: Built-in validation via REST API
- **Startup validation**: Automatic validation during application startup

## Quick Validation

### Using Python Script

```bash
# Basic validation
python scripts/validate_config.py

# Verbose output with variable details
python scripts/validate_config.py --verbose

# JSON output for automation
python scripts/validate_config.py --json

# Custom environment files
python scripts/validate_config.py --env-file .env.production --backend-env backend/.env.prod
```

### Using PowerShell Script (Windows)

```powershell
# Basic validation
.\scripts\validate_config.ps1

# Verbose output
.\scripts\validate_config.ps1 -Verbose

# JSON output
.\scripts\validate_config.ps1 -Json

# Custom environment files
.\scripts\validate_config.ps1 -EnvFile ".env.production" -BackendEnv "backend\.env.prod"
```

### Using API Endpoints

```bash
# Quick status check
curl http://localhost:8000/config/status

# Detailed validation
curl http://localhost:8000/config/validate

# Health check with configuration
curl http://localhost:8000/health/detailed
```

## Validation Levels

### Error Level Issues

These issues will prevent the application from starting:

- **Missing required variables**: Critical configuration values not set
- **Invalid formats**: Malformed URLs, invalid JSON, incorrect data types
- **Security violations**: Default passwords in production, weak secret keys
- **Dependency conflicts**: Incompatible configuration between services

### Warning Level Issues

These issues may cause problems but won't prevent startup:

- **Default values**: Using example/default passwords or keys
- **Suboptimal settings**: Debug mode in production, missing monitoring
- **Deprecated formats**: Old configuration formats that still work
- **Missing optional features**: Recommended but not required settings

### Information Level

These are informational messages about the configuration:

- **Configuration summary**: Overview of detected settings
- **Environment detection**: Detected environment and mode
- **Feature flags**: Enabled/disabled features
- **Service endpoints**: Detected service URLs and connections

## Common Validation Errors

### Missing Environment Files

**Error**: `Environment file not found: .env`

**Solution**:
```bash
cp .env.example .env
cp backend/.env.example backend/.env  
cp frontend/.env.example frontend/.env
```

### Default Secret Keys

**Error**: `SECRET_KEY is using a default value - change it for security`

**Solution**: Generate secure random keys:
```bash
# Generate 32-character secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Or use OpenSSL
openssl rand -base64 32
```

### Database Configuration Issues

**Error**: `Database configuration incomplete: missing POSTGRES_PASSWORD`

**Solution**: Ensure all database variables are set:
```bash
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=nsm_db
POSTGRES_SERVER=localhost  # or 'db' for Docker
```

### CORS Configuration Problems

**Error**: `CORS_ORIGINS must be valid JSON array format`

**Solution**: Use proper JSON array format:
```bash
# Correct format
CORS_ORIGINS=["http://localhost:3000","https://yourdomain.com"]

# Incorrect format (legacy)
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
```

### Port Configuration Issues

**Error**: `Invalid port POSTGRES_PORT: 99999. Must be between 1 and 65535`

**Solution**: Use valid port numbers:
```bash
POSTGRES_PORT=5432
REDIS_PORT=6379
RABBITMQ_PORT=5672
```

## Automated Validation

### CI/CD Integration

Add validation to your CI/CD pipeline:

```yaml
# GitHub Actions example
- name: Validate Configuration
  run: |
    python scripts/validate_config.py --json > config_validation.json
    if [ $? -ne 0 ]; then
      echo "Configuration validation failed"
      cat config_validation.json
      exit 1
    fi
```

### Docker Health Checks

The validation is integrated into Docker health checks:

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/config/validate || exit 1
```

### Pre-commit Hooks

Add validation as a pre-commit hook:

```bash
#!/bin/sh
# .git/hooks/pre-commit
python scripts/validate_config.py
if [ $? -ne 0 ]; then
  echo "Configuration validation failed. Please fix errors before committing."
  exit 1
fi
```

## Environment-Specific Validation

### Development Environment

Development validation is more lenient:
- Allows default values for non-security settings
- Permits debug mode and verbose logging
- Accepts localhost URLs and simple passwords

### Production Environment

Production validation is strict:
- Requires all security settings to be changed from defaults
- Enforces strong password requirements
- Validates SSL/TLS configuration
- Requires monitoring and error tracking setup

### Staging Environment

Staging validation balances development and production:
- Requires production-like security settings
- Allows some debugging features
- Validates integration endpoints

## Troubleshooting Validation

### Script Execution Issues

**Python script won't run**:
```bash
# Check Python version (requires 3.7+)
python --version

# Install required modules if needed
pip install pathlib typing
```

**PowerShell script blocked**:
```powershell
# Check execution policy
Get-ExecutionPolicy

# Allow script execution (if needed)
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### API Validation Issues

**Endpoint not accessible**:
- Ensure backend service is running
- Check if port 8000 is accessible
- Verify no firewall blocking

**Validation returns errors**:
- Check application logs for detailed error messages
- Verify environment files are readable
- Ensure all required services are available

### Docker Validation Issues

**Container health checks failing**:
```bash
# Check container logs
docker logs nsm-backend

# Check health status
docker inspect nsm-backend | grep Health

# Manual health check
docker exec nsm-backend curl -f http://localhost:8000/config/validate
```

## Best Practices

### Regular Validation

1. **Before deployment**: Always validate configuration before deploying
2. **After changes**: Re-validate after any configuration changes
3. **Scheduled checks**: Set up automated validation in monitoring
4. **Team reviews**: Include configuration in code review process

### Security Validation

1. **Rotate secrets**: Regularly change passwords and keys
2. **Audit access**: Review who has access to configuration files
3. **Encrypt secrets**: Use secret management tools in production
4. **Monitor changes**: Log and alert on configuration changes

### Documentation

1. **Document changes**: Keep configuration changes in version control
2. **Update examples**: Keep .env.example files current
3. **Share knowledge**: Ensure team knows validation procedures
4. **Maintain guides**: Keep this documentation updated

## Integration Examples

### Makefile Integration

```makefile
.PHONY: validate-config
validate-config:
	@echo "Validating configuration..."
	@python scripts/validate_config.py
	@echo "Configuration validation completed"

.PHONY: start-dev
start-dev: validate-config
	docker-compose -f docker-compose.dev.yml up -d
```

### NPM Scripts Integration

```json
{
  "scripts": {
    "validate": "python scripts/validate_config.py",
    "start": "npm run validate && docker-compose up -d",
    "test": "npm run validate && npm run test:unit"
  }
}
```

### Monitoring Integration

```bash
# Prometheus metrics endpoint
curl http://localhost:8000/metrics | grep config_validation

# Grafana dashboard query
config_validation_status{environment="production"}
```

This validation system helps ensure your Network Security Monitor is properly configured and ready for reliable operation.