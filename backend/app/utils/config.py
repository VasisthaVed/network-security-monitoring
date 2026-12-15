from pydantic_settings import BaseSettings
from functools import lru_cache
import os
import sys
import logging
from pathlib import Path
from typing import List, Optional, Union, Dict, Any
from pydantic import AnyHttpUrl, validator, PostgresDsn, Field, ValidationError
from pydantic.types import SecretStr

class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = Field(default="Network Security Monitor", description="Application name")
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    ENVIRONMENT: str = Field(default="production", pattern="^(development|staging|production)$", 
                           description="Application environment")
    
    # API settings
    API_V1_STR: str = Field(default="/api/v1", description="API version prefix")
    SECRET_KEY: SecretStr = Field(..., min_length=32, description="Secret key for JWT tokens (min 32 chars)")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, gt=0, le=43200, 
                                           description="JWT token expiration in minutes")
    
    # CORS settings
    CORS_ORIGINS: List[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://frontend:3000",
            "http://localhost:8080",
            "http://127.0.0.1:8080"
        ], 
        description="Allowed CORS origins"
    )
    
    # Database settings (all required for production)
    POSTGRES_SERVER: str = Field(..., description="PostgreSQL server hostname")
    POSTGRES_USER: str = Field(..., description="PostgreSQL username")
    POSTGRES_PASSWORD: SecretStr = Field(..., description="PostgreSQL password")
    POSTGRES_DB: str = Field(..., description="PostgreSQL database name")
    POSTGRES_PORT: int = Field(default=5432, ge=1, le=65535, description="PostgreSQL port")
    DATABASE_URL: Optional[str] = Field(None, description="Complete database URL (optional)")
    
    @validator("DATABASE_URL", pre=True, always=True)
    def assemble_db_connection(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        if isinstance(v, str) and v:
            return v
        
        # Build URL from components
        password = values.get("POSTGRES_PASSWORD")
        if hasattr(password, 'get_secret_value'):
            password = password.get_secret_value()
        
        return (
            f"postgresql://{values.get('POSTGRES_USER')}:{password}@"
            f"{values.get('POSTGRES_SERVER')}:{values.get('POSTGRES_PORT', 5432)}/"
            f"{values.get('POSTGRES_DB')}"
        )
    
    # Redis settings
    REDIS_HOST: str = Field(default="localhost", description="Redis server hostname")
    REDIS_PORT: int = Field(default=6379, ge=1, le=65535, description="Redis port")
    REDIS_DB: int = Field(default=0, ge=0, le=15, description="Redis database number")
    REDIS_PASSWORD: Optional[SecretStr] = Field(None, description="Redis password (optional)")
    
    @validator("REDIS_URL", pre=True, always=True)
    def assemble_redis_url(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        if isinstance(v, str) and v:
            return v
        
        password = values.get("REDIS_PASSWORD")
        if password and hasattr(password, 'get_secret_value'):
            password = password.get_secret_value()
            auth_part = f":{password}@"
        else:
            auth_part = ""
        
        return (
            f"redis://{auth_part}{values.get('REDIS_HOST', 'localhost')}:"
            f"{values.get('REDIS_PORT', 6379)}/{values.get('REDIS_DB', 0)}"
        )
    
    REDIS_URL: str = Field(default="redis://localhost:6379/0", description="Complete Redis URL")
    
    # Message Queue settings
    RABBITMQ_HOST: str = Field(default="localhost", description="RabbitMQ server hostname")
    RABBITMQ_PORT: int = Field(default=5672, ge=1, le=65535, description="RabbitMQ port")
    RABBITMQ_USER: str = Field(default="guest", description="RabbitMQ username")
    RABBITMQ_PASSWORD: SecretStr = Field(default="guest", description="RabbitMQ password")
    RABBITMQ_VHOST: str = Field(default="/", description="RabbitMQ virtual host")
    RABBITMQ_URL: Optional[str] = Field(None, description="Complete RabbitMQ URL (optional)")
    
    @validator("RABBITMQ_URL", pre=True, always=True)
    def assemble_rabbitmq_url(cls, v: Optional[str], values: Dict[str, Any]) -> str:
        if isinstance(v, str) and v:
            return v
        
        password = values.get("RABBITMQ_PASSWORD")
        if hasattr(password, 'get_secret_value'):
            password = password.get_secret_value()
        
        vhost = values.get("RABBITMQ_VHOST", "/")
        if vhost != "/":
            vhost = f"/{vhost}"
        
        return (
            f"amqp://{values.get('RABBITMQ_USER', 'guest')}:{password}@"
            f"{values.get('RABBITMQ_HOST', 'localhost')}:{values.get('RABBITMQ_PORT', 5672)}{vhost}"
        )
    
    # Paths
    BASE_DIR: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent)
    LOGS_DIR: Optional[Path] = Field(None, description="Logs directory path")
    ML_MODELS_DIR: Optional[Path] = Field(None, description="ML models directory path")
    
    @validator("LOGS_DIR", pre=True, always=True)
    def set_logs_dir(cls, v: Optional[Path], values: Dict[str, Any]) -> Path:
        if v:
            return Path(v)
        return values.get("BASE_DIR", Path.cwd()) / "logs"
    
    @validator("ML_MODELS_DIR", pre=True, always=True)
    def set_ml_models_dir(cls, v: Optional[Path], values: Dict[str, Any]) -> Path:
        if v:
            return Path(v)
        return values.get("BASE_DIR", Path.cwd()) / "ml_models"
    
    # Monitoring
    SENTRY_DSN: Optional[str] = Field(None, description="Sentry DSN for error tracking")
    LOG_LEVEL: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$",
                          description="Logging level")
    LOG_FORMAT: str = Field(default="standard", pattern="^(standard|json)$",
                           description="Log format (standard or json)")
    ENABLE_FILE_LOGGING: bool = Field(default=True, description="Enable file logging")
    ENABLE_SQL_LOGGING: bool = Field(default=False, description="Enable SQL query logging")
    ENABLE_REQUEST_LOGGING: bool = Field(default=True, description="Enable request/response logging")
    
    # Security
    SECURITY_BCRYPT_ROUNDS: int = Field(default=12, ge=4, le=20, 
                                      description="BCrypt hashing rounds")
    
    # Rate limiting
    RATE_LIMIT_ENABLED: bool = Field(default=True, description="Enable rate limiting")
    RATE_LIMIT: str = Field(default="100/minute", pattern=r"^\d+/(second|minute|hour|day)$",
                           description="Rate limit format: number/timeunit")
    
    # Network monitoring
    NETWORK_INTERFACE: Optional[str] = Field(None, description="Network interface for monitoring")
    PACKET_CAPTURE_ENABLED: bool = Field(default=True, description="Enable packet capture")
    
    # ML/AI settings
    ML_MODEL_PATH: Optional[str] = Field(None, description="Path to ML model file")
    THREAT_DETECTION_ENABLED: bool = Field(default=True, description="Enable threat detection")
    
    @validator("CORS_ORIGINS", pre=True, always=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            if v.startswith('[') and v.endswith(']'):
                # JSON array format
                try:
                    import json
                    return json.loads(v)
                except json.JSONDecodeError:
                    raise ValueError("CORS_ORIGINS must be valid JSON array")
            else:
                # Comma-separated format (legacy)
                return [origin.strip() for origin in v.split(',') if origin.strip()]
        return v
    
    @validator("SECRET_KEY")
    def validate_secret_key(cls, v):
        if isinstance(v, SecretStr):
            secret_value = v.get_secret_value()
        else:
            secret_value = v
        
        if secret_value == "your-secret-key-here":
            raise ValueError("SECRET_KEY must be changed from default value")
        
        if len(secret_value) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        
        return v
    
    @validator("ENVIRONMENT")
    def validate_environment(cls, v):
        if v == "production":
            # Additional validation for production environment
            pass
        return v
    
    class Config:
        case_sensitive = True
        env_file = ".env"
        env_file_encoding = "utf-8"
        validate_assignment = True
        extra = "ignore"  # Allow extra fields from .env

# Import ConfigurationError from exceptions module
from ..core.exceptions import ConfigurationError


class ConfigValidator:
    """Configuration validation utilities."""
    
    @staticmethod
    def validate_database_connection(settings: Settings) -> Dict[str, Any]:
        """Validate database connection settings."""
        errors = []
        warnings = []
        
        # Check required fields
        required_fields = ['POSTGRES_SERVER', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB']
        for field in required_fields:
            value = getattr(settings, field, None)
            if not value or (hasattr(value, 'get_secret_value') and not value.get_secret_value()):
                errors.append(f"Database configuration missing required field: {field}")
        
        # Validate port range
        if not (1 <= settings.POSTGRES_PORT <= 65535):
            errors.append(f"Invalid PostgreSQL port: {settings.POSTGRES_PORT}")
        
        return {
            'component': 'database',
            'status': 'error' if errors else 'valid',
            'errors': errors,
            'warnings': warnings
        }
    
    @staticmethod
    def validate_redis_connection(settings: Settings) -> Dict[str, Any]:
        """Validate Redis connection settings."""
        errors = []
        warnings = []
        
        # Validate port range
        if not (1 <= settings.REDIS_PORT <= 65535):
            errors.append(f"Invalid Redis port: {settings.REDIS_PORT}")
        
        # Validate database number
        if not (0 <= settings.REDIS_DB <= 15):
            errors.append(f"Invalid Redis database number: {settings.REDIS_DB}")
        
        return {
            'component': 'redis',
            'status': 'error' if errors else 'valid',
            'errors': errors,
            'warnings': warnings
        }
    
    @staticmethod
    def validate_security_settings(settings: Settings) -> Dict[str, Any]:
        """Validate security-related settings."""
        errors = []
        warnings = []
        
        # Check secret key
        secret_key = settings.SECRET_KEY.get_secret_value()
        if secret_key == "your-secret-key-here":
            errors.append("SECRET_KEY is using default value - change it for security")
        elif len(secret_key) < 32:
            errors.append("SECRET_KEY should be at least 32 characters long")
        
        # Check production settings
        if settings.ENVIRONMENT == "production":
            if settings.DEBUG:
                warnings.append("DEBUG mode is enabled in production environment")
            
            if not settings.SENTRY_DSN:
                warnings.append("SENTRY_DSN not configured for production error tracking")
        
        return {
            'component': 'security',
            'status': 'error' if errors else ('warning' if warnings else 'valid'),
            'errors': errors,
            'warnings': warnings
        }
    
    @staticmethod
    def validate_paths(settings: Settings) -> Dict[str, Any]:
        """Validate file system paths."""
        errors = []
        warnings = []
        
        # Check if directories can be created
        try:
            os.makedirs(settings.LOGS_DIR, exist_ok=True)
        except Exception as e:
            errors.append(f"Cannot create logs directory {settings.LOGS_DIR}: {e}")
        
        try:
            os.makedirs(settings.ML_MODELS_DIR, exist_ok=True)
        except Exception as e:
            errors.append(f"Cannot create ML models directory {settings.ML_MODELS_DIR}: {e}")
        
        return {
            'component': 'paths',
            'status': 'error' if errors else 'valid',
            'errors': errors,
            'warnings': warnings
        }
    
    @classmethod
    def validate_all(cls, settings: Settings) -> Dict[str, Any]:
        """Run all validation checks."""
        results = {
            'overall_status': 'valid',
            'components': {},
            'summary': {
                'total_errors': 0,
                'total_warnings': 0,
                'components_checked': 0
            }
        }
        
        # Run all validation checks
        validators = [
            cls.validate_database_connection,
            cls.validate_redis_connection,
            cls.validate_security_settings,
            cls.validate_paths
        ]
        
        for validator in validators:
            try:
                result = validator(settings)
                component = result['component']
                results['components'][component] = result
                results['summary']['components_checked'] += 1
                
                # Count errors and warnings
                results['summary']['total_errors'] += len(result.get('errors', []))
                results['summary']['total_warnings'] += len(result.get('warnings', []))
                
                # Update overall status
                if result['status'] == 'error':
                    results['overall_status'] = 'error'
                elif result['status'] == 'warning' and results['overall_status'] == 'valid':
                    results['overall_status'] = 'warning'
                    
            except Exception as e:
                results['components'][f'validator_error'] = {
                    'component': 'validation_system',
                    'status': 'error',
                    'errors': [f"Validation system error: {e}"],
                    'warnings': []
                }
                results['overall_status'] = 'error'
                results['summary']['total_errors'] += 1
        
        return results


def create_settings_with_validation() -> Settings:
    """Create settings instance with comprehensive validation."""
    logger = logging.getLogger(__name__)
    
    try:
        # Try to create settings instance
        settings = Settings()
        
        # Run validation
        validation_results = ConfigValidator.validate_all(settings)
        
        # Log validation results
        if validation_results['overall_status'] == 'error':
            logger.error("Configuration validation failed:")
            for component, result in validation_results['components'].items():
                for error in result.get('errors', []):
                    logger.error(f"  {component}: {error}")
            
            # In production, fail fast on configuration errors
            if settings.ENVIRONMENT == "production":
                raise ConfigurationError(
                    f"Configuration validation failed with {validation_results['summary']['total_errors']} errors"
                )
        
        elif validation_results['overall_status'] == 'warning':
            logger.warning("Configuration validation completed with warnings:")
            for component, result in validation_results['components'].items():
                for warning in result.get('warnings', []):
                    logger.warning(f"  {component}: {warning}")
        
        else:
            logger.info("Configuration validation passed successfully")
        
        # Ensure directories exist
        os.makedirs(settings.LOGS_DIR, exist_ok=True)
        os.makedirs(settings.ML_MODELS_DIR, exist_ok=True)
        
        return settings
        
    except ValidationError as e:
        logger.error("Configuration validation error:")
        for error in e.errors():
            field = error.get('loc', ['unknown'])[0]
            message = error.get('msg', 'Unknown error')
            logger.error(f"  {field}: {message}")
        
        raise ConfigurationError(f"Configuration validation failed: {e}")
    
    except Exception as e:
        logger.error(f"Unexpected error during configuration setup: {e}")
        raise ConfigurationError(f"Configuration setup failed: {e}")


def validate_startup_configuration() -> bool:
    """Validate configuration at application startup."""
    logger = logging.getLogger(__name__)
    
    try:
        settings = create_settings_with_validation()
        logger.info("Startup configuration validation completed successfully")
        return True
    except ConfigurationError as e:
        logger.error(f"Startup configuration validation failed: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error during startup validation: {e}")
        return False


# Create settings instance with validation
try:
    settings = create_settings_with_validation()
except ConfigurationError as e:
    # Log error and create minimal settings for development
    logging.error(f"Configuration error: {e}")
    if os.getenv("ENVIRONMENT", "development") == "development":
        logging.warning("Using minimal configuration for development")
        # Create minimal settings for development
        os.environ.setdefault("SECRET_KEY", "dev-secret-key-change-in-production-min-32-chars")
        os.environ.setdefault("POSTGRES_SERVER", "localhost")
        os.environ.setdefault("POSTGRES_USER", "postgres")
        os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
        os.environ.setdefault("POSTGRES_DB", "nsm_db")
        settings = Settings()
    else:
        # Re-raise in production
        raise


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return settings


def get_configuration_status() -> Dict[str, Any]:
    """Get current configuration validation status."""
    return ConfigValidator.validate_all(settings)
