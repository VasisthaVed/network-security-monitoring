#!/usr/bin/env python3
"""
Configuration Validation Script

This script validates the application configuration without starting the full application.
Useful for deployment validation and troubleshooting configuration issues.

Usage:
    python scripts/validate_config.py [--env-file .env] [--verbose]
"""

import sys
import os
import argparse
import logging
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from app.utils.config import ConfigValidator, Settings, ConfigurationError
    from pydantic import ValidationError
except ImportError as e:
    print(f"Error importing required modules: {e}")
    print("Make sure you're running this from the backend directory and dependencies are installed.")
    sys.exit(1)


def setup_logging(verbose: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler()]
    )


def print_validation_results(results: dict, verbose: bool = False):
    """Print validation results in a human-readable format."""
    print("\n" + "="*60)
    print("CONFIGURATION VALIDATION RESULTS")
    print("="*60)
    
    # Overall status
    status = results['overall_status']
    status_color = {
        'valid': '\033[92m',      # Green
        'warning': '\033[93m',    # Yellow
        'error': '\033[91m'       # Red
    }
    reset_color = '\033[0m'
    
    print(f"\nOverall Status: {status_color.get(status, '')}{status.upper()}{reset_color}")
    
    # Summary
    summary = results['summary']
    print(f"\nSummary:")
    print(f"  Components Checked: {summary['components_checked']}")
    print(f"  Total Errors: {summary['total_errors']}")
    print(f"  Total Warnings: {summary['total_warnings']}")
    
    # Component details
    print(f"\nComponent Details:")
    print("-" * 40)
    
    for component_name, component_result in results['components'].items():
        status = component_result['status']
        status_symbol = {
            'valid': '✓',
            'warning': '⚠',
            'error': '✗'
        }
        
        print(f"\n{status_symbol.get(status, '?')} {component_name.upper()}: {status}")
        
        # Show errors
        if component_result.get('errors'):
            print("  Errors:")
            for error in component_result['errors']:
                print(f"    - {error}")
        
        # Show warnings
        if component_result.get('warnings'):
            print("  Warnings:")
            for warning in component_result['warnings']:
                print(f"    - {warning}")
        
        # Show additional details in verbose mode
        if verbose and not component_result.get('errors') and not component_result.get('warnings'):
            print("    No issues found")


def validate_environment_file(env_file: str) -> bool:
    """Validate that the environment file exists and is readable."""
    if not os.path.exists(env_file):
        print(f"Error: Environment file '{env_file}' not found.")
        print(f"Copy from .env.example: cp .env.example {env_file}")
        return False
    
    try:
        with open(env_file, 'r') as f:
            content = f.read()
            if not content.strip():
                print(f"Warning: Environment file '{env_file}' is empty.")
                return False
    except Exception as e:
        print(f"Error reading environment file '{env_file}': {e}")
        return False
    
    return True


def main():
    """Main validation function."""
    parser = argparse.ArgumentParser(
        description="Validate Network Security Monitor configuration"
    )
    parser.add_argument(
        '--env-file',
        default='.env',
        help='Path to environment file (default: .env)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    parser.add_argument(
        '--check-env-file',
        action='store_true',
        help='Check if environment file exists and is readable'
    )
    
    args = parser.parse_args()
    
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    print("Network Security Monitor - Configuration Validator")
    print("=" * 50)
    
    # Check environment file if requested
    if args.check_env_file:
        print(f"\nChecking environment file: {args.env_file}")
        if not validate_environment_file(args.env_file):
            sys.exit(1)
        print("✓ Environment file exists and is readable")
    
    # Set environment file path
    if args.env_file != '.env':
        os.environ['ENV_FILE'] = args.env_file
    
    try:
        # Create settings instance
        logger.info(f"Loading configuration from {args.env_file}")
        settings = Settings(_env_file=args.env_file)
        logger.info("Configuration loaded successfully")
        
        # Run validation
        logger.info("Running configuration validation...")
        validation_results = ConfigValidator.validate_all(settings)
        
        # Print results
        print_validation_results(validation_results, args.verbose)
        
        # Exit with appropriate code
        if validation_results['overall_status'] == 'error':
            print(f"\n❌ Configuration validation failed!")
            print("Please fix the errors above before starting the application.")
            sys.exit(1)
        elif validation_results['overall_status'] == 'warning':
            print(f"\n⚠️  Configuration validation completed with warnings.")
            print("Consider addressing the warnings above for optimal operation.")
            sys.exit(0)
        else:
            print(f"\n✅ Configuration validation passed!")
            print("Your configuration is ready for use.")
            sys.exit(0)
            
    except ValidationError as e:
        print(f"\n❌ Configuration validation failed with Pydantic errors:")
        for error in e.errors():
            field = '.'.join(str(loc) for loc in error.get('loc', ['unknown']))
            message = error.get('msg', 'Unknown error')
            print(f"  {field}: {message}")
        
        print(f"\nPlease check your environment file: {args.env_file}")
        sys.exit(1)
        
    except ConfigurationError as e:
        print(f"\n❌ Configuration error: {e}")
        sys.exit(1)
        
    except Exception as e:
        logger.error(f"Unexpected error during validation: {e}", exc_info=args.verbose)
        print(f"\n❌ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()