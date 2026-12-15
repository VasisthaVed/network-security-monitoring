#!/usr/bin/env python3
"""
Configuration Validation Script

This script validates environment configuration files for the Network Security Monitor.
It can be run independently to check configuration before starting services.

Usage:
    python scripts/validate_config.py [--env-file .env] [--backend-env backend/.env] [--frontend-env frontend/.env]
    python scripts/validate_config.py --help
"""

import os
import sys
import argparse
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import re

class ConfigValidator:
    """Configuration validation utilities."""
    
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.info = []
    
    def validate_env_file(self, file_path: str, required_vars: List[str], 
                         optional_vars: Dict[str, Any] = None) -> Dict[str, Any]:
        """Validate a single environment file."""
        if not os.path.exists(file_path):
            return {
                'file': file_path,
                'status': 'error',
                'errors': [f"Environment file not found: {file_path}"],
                'warnings': [],
                'variables': {}
            }
        
        variables = {}
        errors = []
        warnings = []
        
        # Read environment file
        try:
            with open(file_path, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        variables[key.strip()] = value.strip()
        except Exception as e:
            errors.append(f"Error reading file {file_path}: {e}")
            return {
                'file': file_path,
                'status': 'error',
                'errors': errors,
                'warnings': warnings,
                'variables': variables
            }
        
        # Check required variables
        for var in required_vars:
            if var not in variables:
                errors.append(f"Missing required variable: {var}")
            elif not variables[var] or variables[var] in ['', '""', "''"]:
                errors.append(f"Required variable {var} is empty")
        
        # Validate specific variables
        self._validate_specific_variables(variables, errors, warnings)
        
        # Check for default/insecure values
        self._check_default_values(variables, warnings)
        
        status = 'error' if errors else ('warning' if warnings else 'valid')
        
        return {
            'file': file_path,
            'status': status,
            'errors': errors,
            'warnings': warnings,
            'variables': variables
        }
    
    def _validate_specific_variables(self, variables: Dict[str, str], 
                                   errors: List[str], warnings: List[str]):
        """Validate specific variable formats and values."""
        
        # Validate SECRET_KEY
        if 'SECRET_KEY' in variables:
            secret_key = variables['SECRET_KEY'].strip('"\'')
            if len(secret_key) < 32:
                errors.append("SECRET_KEY must be at least 32 characters long")
            if secret_key in ['your-secret-key-here', 'dev-secret-key-change-in-production-min-32-chars']:
                warnings.append("SECRET_KEY is using a default value - change it for security")
        
        # Validate JWT_SECRET_KEY
        if 'JWT_SECRET_KEY' in variables:
            jwt_key = variables['JWT_SECRET_KEY'].strip('"\'')
            if len(jwt_key) < 32:
                errors.append("JWT_SECRET_KEY must be at least 32 characters long")
            if jwt_key in ['CHANGE-THIS-JWT-SECRET-KEY-32-CHARS']:
                warnings.append("JWT_SECRET_KEY is using default value - change it for security")
        
        # Validate environment
        if 'ENVIRONMENT' in variables or 'APP_ENV' in variables:
            env_var = variables.get('ENVIRONMENT') or variables.get('APP_ENV')
            if env_var not in ['development', 'staging', 'production']:
                errors.append(f"Invalid environment value: {env_var}. Must be development, staging, or production")
        
        # Validate ports
        port_vars = ['POSTGRES_PORT', 'REDIS_PORT', 'RABBITMQ_PORT']
        for port_var in port_vars:
            if port_var in variables:
                try:
                    port = int(variables[port_var])
                    if not (1 <= port <= 65535):
                        errors.append(f"Invalid port {port_var}: {port}. Must be between 1 and 65535")
                except ValueError:
                    errors.append(f"Invalid port {port_var}: {variables[port_var]}. Must be a number")
        
        # Validate database configuration
        db_vars = ['POSTGRES_USER', 'POSTGRES_PASSWORD', 'POSTGRES_DB']
        db_present = any(var in variables for var in db_vars)
        if db_present:
            for var in db_vars:
                if var not in variables or not variables[var]:
                    errors.append(f"Database configuration incomplete: missing {var}")
        
        # Validate CORS origins format
        if 'CORS_ORIGINS' in variables:
            cors_origins = variables['CORS_ORIGINS']
            if cors_origins.startswith('[') and cors_origins.endswith(']'):
                try:
                    json.loads(cors_origins)
                except json.JSONDecodeError:
                    errors.append("CORS_ORIGINS must be valid JSON array format")
            elif ',' in cors_origins:
                # Legacy comma-separated format
                warnings.append("CORS_ORIGINS should use JSON array format: [\"url1\",\"url2\"]")
        
        # Validate log level
        if 'LOG_LEVEL' in variables:
            log_level = variables['LOG_LEVEL'].upper()
            valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
            if log_level not in valid_levels:
                errors.append(f"Invalid LOG_LEVEL: {log_level}. Must be one of {valid_levels}")
        
        # Validate boolean values
        bool_vars = ['DEBUG', 'ENABLE_ML_DETECTION', 'ENABLE_THREAT_INTEL', 'PACKET_CAPTURE_ENABLED']
        for bool_var in bool_vars:
            if bool_var in variables:
                value = variables[bool_var].lower()
                if value not in ['true', 'false', '1', '0', 'yes', 'no']:
                    warnings.append(f"{bool_var} should be true/false, got: {variables[bool_var]}")
        
        # Validate React app variables
        react_vars = [var for var in variables.keys() if var.startswith('REACT_APP_')]
        if react_vars:
            required_react_vars = ['REACT_APP_API_URL', 'REACT_APP_WS_URL', 'REACT_APP_ENVIRONMENT']
            for var in required_react_vars:
                if var not in variables:
                    warnings.append(f"Frontend configuration missing recommended variable: {var}")
    
    def _check_default_values(self, variables: Dict[str, str], warnings: List[str]):
        """Check for default/insecure values that should be changed."""
        
        default_values = {
            'SECRET_KEY': ['your-secret-key-here', 'dev-secret-key-change-in-production-min-32-chars'],
            'JWT_SECRET_KEY': ['CHANGE-THIS-JWT-SECRET-KEY-32-CHARS'],
            'POSTGRES_PASSWORD': ['postgres', 'password', '123456'],
            'RABBITMQ_DEFAULT_PASS': ['guest', 'password', 'rabbitmq'],
            'REDIS_PASSWORD': ['password', 'redis'],
            'GRAFANA_ADMIN_PASSWORD': ['admin', 'password', 'grafana']
        }
        
        for var, defaults in default_values.items():
            if var in variables and variables[var] in defaults:
                warnings.append(f"{var} is using a default/insecure value - change it for security")
        
        # Check for production-specific issues
        env = variables.get('ENVIRONMENT') or variables.get('APP_ENV', '').lower()
        if env == 'production':
            if variables.get('DEBUG', '').lower() in ['true', '1', 'yes']:
                warnings.append("DEBUG mode is enabled in production environment")
            
            if not variables.get('SENTRY_DSN'):
                warnings.append("SENTRY_DSN not configured for production error tracking")
    
    def validate_all_configs(self, root_env: str = '.env', 
                           backend_env: str = 'backend/.env', 
                           frontend_env: str = 'frontend/.env') -> Dict[str, Any]:
        """Validate all configuration files."""
        
        results = {
            'overall_status': 'valid',
            'files': {},
            'summary': {
                'total_errors': 0,
                'total_warnings': 0,
                'files_checked': 0,
                'files_missing': 0
            }
        }
        
        # Define required variables for each file
        config_specs = {
            root_env: {
                'required': [
                    'APP_ENV', 'SECRET_KEY', 'POSTGRES_USER', 'POSTGRES_PASSWORD', 
                    'POSTGRES_DB', 'JWT_SECRET_KEY'
                ],
                'description': 'Docker Compose configuration'
            },
            backend_env: {
                'required': [
                    'SECRET_KEY', 'POSTGRES_SERVER', 'POSTGRES_USER', 
                    'POSTGRES_PASSWORD', 'POSTGRES_DB'
                ],
                'description': 'Backend API configuration'
            },
            frontend_env: {
                'required': [
                    'REACT_APP_API_URL', 'REACT_APP_ENVIRONMENT'
                ],
                'description': 'Frontend application configuration'
            }
        }
        
        # Validate each configuration file
        for file_path, spec in config_specs.items():
            result = self.validate_env_file(file_path, spec['required'])
            result['description'] = spec['description']
            results['files'][file_path] = result
            results['summary']['files_checked'] += 1
            
            if result['status'] == 'error':
                results['overall_status'] = 'error'
                if 'not found' in str(result['errors']):
                    results['summary']['files_missing'] += 1
            elif result['status'] == 'warning' and results['overall_status'] == 'valid':
                results['overall_status'] = 'warning'
            
            results['summary']['total_errors'] += len(result['errors'])
            results['summary']['total_warnings'] += len(result['warnings'])
        
        return results
    
    def print_results(self, results: Dict[str, Any], verbose: bool = False):
        """Print validation results in a human-readable format."""
        
        print("=" * 80)
        print("CONFIGURATION VALIDATION RESULTS")
        print("=" * 80)
        
        # Overall status
        status = results['overall_status'].upper()
        status_colors = {
            'VALID': '\033[92m',    # Green
            'WARNING': '\033[93m',  # Yellow
            'ERROR': '\033[91m'     # Red
        }
        reset_color = '\033[0m'
        
        color = status_colors.get(status, '')
        print(f"\nOverall Status: {color}{status}{reset_color}")
        
        # Summary
        summary = results['summary']
        print(f"\nSummary:")
        print(f"  Files checked: {summary['files_checked']}")
        print(f"  Files missing: {summary['files_missing']}")
        print(f"  Total errors: {summary['total_errors']}")
        print(f"  Total warnings: {summary['total_warnings']}")
        
        # File details
        print(f"\nFile Details:")
        print("-" * 80)
        
        for file_path, result in results['files'].items():
            status_symbol = {
                'valid': '✓',
                'warning': '⚠',
                'error': '✗'
            }.get(result['status'], '?')
            
            print(f"\n{status_symbol} {file_path} ({result['description']})")
            print(f"   Status: {result['status'].upper()}")
            
            if result['errors']:
                print(f"   Errors ({len(result['errors'])}):")
                for error in result['errors']:
                    print(f"     • {error}")
            
            if result['warnings']:
                print(f"   Warnings ({len(result['warnings'])}):")
                for warning in result['warnings']:
                    print(f"     • {warning}")
            
            if verbose and result['variables']:
                print(f"   Variables ({len(result['variables'])}):")
                for var, value in sorted(result['variables'].items()):
                    # Mask sensitive values
                    if any(sensitive in var.upper() for sensitive in ['PASSWORD', 'SECRET', 'KEY', 'TOKEN']):
                        display_value = '*' * min(len(value), 8) if value else '(empty)'
                    else:
                        display_value = value[:50] + '...' if len(value) > 50 else value
                    print(f"     {var}={display_value}")
        
        # Recommendations
        if results['overall_status'] != 'valid':
            print(f"\nRecommendations:")
            print("-" * 80)
            
            if summary['files_missing'] > 0:
                print("• Copy .env.example files to create missing configuration files")
                print("  cp .env.example .env")
                print("  cp backend/.env.example backend/.env")
                print("  cp frontend/.env.example frontend/.env")
            
            if summary['total_errors'] > 0:
                print("• Fix all configuration errors before starting services")
                print("• Check the CONFIGURATION.md file for detailed guidance")
            
            if summary['total_warnings'] > 0:
                print("• Review and address configuration warnings")
                print("• Change default passwords and secret keys")
                print("• Configure production-specific settings")
        
        print("\n" + "=" * 80)


def main():
    """Main function for command-line usage."""
    parser = argparse.ArgumentParser(
        description="Validate Network Security Monitor configuration files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python scripts/validate_config.py
  python scripts/validate_config.py --verbose
  python scripts/validate_config.py --env-file .env.production
  python scripts/validate_config.py --backend-env backend/.env.staging
        """
    )
    
    parser.add_argument('--env-file', default='.env',
                       help='Root environment file (default: .env)')
    parser.add_argument('--backend-env', default='backend/.env',
                       help='Backend environment file (default: backend/.env)')
    parser.add_argument('--frontend-env', default='frontend/.env',
                       help='Frontend environment file (default: frontend/.env)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Show detailed variable information')
    parser.add_argument('--json', action='store_true',
                       help='Output results in JSON format')
    
    args = parser.parse_args()
    
    # Validate configuration
    validator = ConfigValidator()
    results = validator.validate_all_configs(
        root_env=args.env_file,
        backend_env=args.backend_env,
        frontend_env=args.frontend_env
    )
    
    # Output results
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        validator.print_results(results, verbose=args.verbose)
    
    # Exit with appropriate code
    if results['overall_status'] == 'error':
        sys.exit(1)
    elif results['overall_status'] == 'warning':
        sys.exit(2)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()