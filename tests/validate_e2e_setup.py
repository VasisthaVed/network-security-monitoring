#!/usr/bin/env python3
"""
Quick validation script to check if end-to-end test setup is working.
This script validates that the test infrastructure is properly configured.
"""
import subprocess
import sys
import os
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_test_files():
    """Check if all test files exist and are valid Python files."""
    logger.info("Checking test files...")
    
    test_files = [
        "tests/test_docker_compose_integration.py",
        "tests/test_frontend_backend_integration.py", 
        "tests/test_network_monitoring_workflow.py",
        "tests/run_e2e_tests.py"
    ]
    
    project_root = Path(__file__).parent.parent
    
    for test_file in test_files:
        file_path = project_root / test_file
        
        if not file_path.exists():
            logger.error(f"Test file not found: {test_file}")
            return False
        
        # Check if it's valid Python
        try:
            with open(file_path, 'r') as f:
                compile(f.read(), test_file, 'exec')
            logger.info(f"[PASS] {test_file} - Valid Python file")
        except SyntaxError as e:
            logger.error(f"[FAIL] {test_file} - Syntax error: {e}")
            return False
        except Exception as e:
            logger.error(f"[FAIL] {test_file} - Error: {e}")
            return False
    
    return True


def check_test_dependencies():
    """Check if test dependencies are available."""
    logger.info("Checking test dependencies...")
    
    dependencies = [
        "pytest",
        "requests", 
        "docker",
        "selenium",
        "psycopg2",
        "redis",
        "websocket-client"
    ]
    
    missing_deps = []
    
    for dep in dependencies:
        try:
            __import__(dep.replace('-', '_'))
            logger.info(f"[PASS] {dep} - Available")
        except ImportError:
            logger.warning(f"[WARN] {dep} - Not available (optional for some tests)")
            missing_deps.append(dep)
    
    if missing_deps:
        logger.info(f"Missing optional dependencies: {', '.join(missing_deps)}")
        logger.info("Some tests may be skipped if dependencies are not available")
    
    return True


def check_docker_setup():
    """Check if Docker and Docker Compose are available."""
    logger.info("Checking Docker setup...")
    
    # Check Docker
    try:
        result = subprocess.run(["docker", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            logger.info(f"[PASS] Docker - {result.stdout.strip()}")
        else:
            logger.error("[FAIL] Docker - Not working properly")
            return False
    except FileNotFoundError:
        logger.error("[FAIL] Docker - Command not found")
        return False
    
    # Check Docker Compose
    try:
        result = subprocess.run(["docker-compose", "--version"], capture_output=True, text=True)
        if result.returncode == 0:
            logger.info(f"[PASS] Docker Compose - {result.stdout.strip()}")
        else:
            logger.error("[FAIL] Docker Compose - Not working properly")
            return False
    except FileNotFoundError:
        logger.error("[FAIL] Docker Compose - Command not found")
        return False
    
    return True


def check_compose_files():
    """Check if Docker Compose files exist and are valid."""
    logger.info("Checking Docker Compose files...")
    
    project_root = Path(__file__).parent.parent
    compose_files = [
        "docker-compose.yml",
        "docker-compose.dev.yml",
        "docker-compose.prod.yml"
    ]
    
    for compose_file in compose_files:
        file_path = project_root / compose_file
        
        if not file_path.exists():
            logger.warning(f"[WARN] {compose_file} - Not found")
            continue
        
        # Validate YAML syntax
        try:
            result = subprocess.run(
                ["docker-compose", "-f", str(file_path), "config"],
                capture_output=True,
                text=True,
                cwd=project_root
            )
            
            if result.returncode == 0:
                logger.info(f"[PASS] {compose_file} - Valid")
            else:
                logger.error(f"[FAIL] {compose_file} - Invalid: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"[FAIL] {compose_file} - Error validating: {e}")
            return False
    
    return True


def run_syntax_check():
    """Run pytest syntax check on test files."""
    logger.info("Running pytest syntax check...")
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        if result.returncode == 0:
            logger.info("[PASS] All test files have valid pytest syntax")
            return True
        else:
            if "No module named pytest" in result.stderr:
                logger.warning("[WARN] Pytest not installed - skipping syntax check")
                logger.info("To install test dependencies: pip install -r tests/requirements.txt")
                return True  # Don't fail validation if pytest is not installed
            else:
                logger.error(f"[FAIL] Pytest syntax check failed: {result.stderr}")
                return False
            
    except Exception as e:
        logger.error(f"[FAIL] Error running pytest syntax check: {e}")
        return False


def main():
    """Main validation function."""
    logger.info("=" * 60)
    logger.info("END-TO-END TEST SETUP VALIDATION")
    logger.info("=" * 60)
    
    checks = [
        ("Test Files", check_test_files),
        ("Test Dependencies", check_test_dependencies),
        ("Docker Setup", check_docker_setup),
        ("Docker Compose Files", check_compose_files),
        ("Pytest Syntax", run_syntax_check)
    ]
    
    results = {}
    
    for check_name, check_func in checks:
        logger.info(f"\n{'-' * 40}")
        logger.info(f"Running: {check_name}")
        logger.info(f"{'-' * 40}")
        
        try:
            success = check_func()
            results[check_name] = success
        except Exception as e:
            logger.error(f"[FAIL] {check_name} - Exception: {e}")
            results[check_name] = False
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("VALIDATION SUMMARY")
    logger.info("=" * 60)
    
    passed = sum(1 for success in results.values() if success)
    total = len(results)
    
    for check_name, success in results.items():
        status = "PASSED" if success else "FAILED"
        icon = "[PASS]" if success else "[FAIL]"
        logger.info(f"{icon} {check_name}: {status}")
    
    logger.info(f"\nOverall: {passed}/{total} checks passed")
    
    if passed == total:
        logger.info("SUCCESS: End-to-end test setup is ready!")
        logger.info("\nYou can now run the tests with:")
        logger.info("  python tests/run_e2e_tests.py")
        return True
    else:
        logger.error(f"FAILURE: {total - passed} check(s) failed")
        logger.error("Please fix the issues before running end-to-end tests")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)