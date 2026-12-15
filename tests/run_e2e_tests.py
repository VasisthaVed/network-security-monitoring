"""
End-to-end test runner for the Network Security Monitoring system.
"""
import subprocess
import sys
import os
import time
import requests
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class E2ETestRunner:
    """Manages end-to-end test execution."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.backend_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:3000"
        self.services_ready = False
        
    def check_prerequisites(self):
        """Check if required tools and dependencies are available."""
        logger.info("Checking prerequisites...")
        
        # Check if Docker is available
        try:
            result = subprocess.run(["docker", "--version"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error("Docker is not available")
                return False
            logger.info(f"Docker available: {result.stdout.strip()}")
        except FileNotFoundError:
            logger.error("Docker command not found")
            return False
        
        # Check if Docker Compose is available
        try:
            result = subprocess.run(["docker-compose", "--version"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error("Docker Compose is not available")
                return False
            logger.info(f"Docker Compose available: {result.stdout.strip()}")
        except FileNotFoundError:
            logger.error("Docker Compose command not found")
            return False
        
        # Check if pytest is available
        try:
            result = subprocess.run([sys.executable, "-m", "pytest", "--version"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error("pytest is not available")
                return False
            logger.info(f"pytest available: {result.stdout.strip()}")
        except Exception as e:
            logger.error(f"Error checking pytest: {e}")
            return False
        
        return True
    
    def wait_for_services(self, timeout: int = 300):
        """Wait for services to be ready."""
        logger.info("Waiting for services to be ready...")
        
        start_time = time.time()
        backend_ready = False
        frontend_ready = False
        
        while time.time() - start_time < timeout:
            # Check backend
            if not backend_ready:
                try:
                    response = requests.get(f"{self.backend_url}/health", timeout=5)
                    if response.status_code == 200:
                        backend_ready = True
                        logger.info("Backend is ready")
                except requests.exceptions.RequestException:
                    pass
            
            # Check frontend
            if not frontend_ready:
                try:
                    response = requests.get(self.frontend_url, timeout=5)
                    if response.status_code == 200:
                        frontend_ready = True
                        logger.info("Frontend is ready")
                except requests.exceptions.RequestException:
                    pass
            
            if backend_ready and frontend_ready:
                self.services_ready = True
                logger.info("All services are ready")
                return True
            
            time.sleep(10)
        
        logger.error(f"Services not ready after {timeout} seconds")
        logger.error(f"Backend ready: {backend_ready}, Frontend ready: {frontend_ready}")
        return False
    
    def start_services(self):
        """Start services using Docker Compose."""
        logger.info("Starting services with Docker Compose...")
        
        try:
            # Start services
            cmd = ["docker-compose", "up", "-d"]
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                logger.error(f"Failed to start services: {result.stderr}")
                return False
            
            logger.info("Services started successfully")
            
            # Wait for services to be ready
            return self.wait_for_services()
            
        except subprocess.TimeoutExpired:
            logger.error("Service startup timed out")
            return False
        except Exception as e:
            logger.error(f"Error starting services: {e}")
            return False
    
    def stop_services(self):
        """Stop services using Docker Compose."""
        logger.info("Stopping services...")
        
        try:
            cmd = ["docker-compose", "down", "-v"]
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode != 0:
                logger.warning(f"Service stop had issues: {result.stderr}")
            else:
                logger.info("Services stopped successfully")
                
        except Exception as e:
            logger.error(f"Error stopping services: {e}")
    
    def run_test_suite(self, test_file: str, markers: str = None):
        """Run a specific test suite."""
        logger.info(f"Running test suite: {test_file}")
        
        cmd = [sys.executable, "-m", "pytest", test_file, "-v", "--tb=short"]
        
        if markers:
            cmd.extend(["-m", markers])
        
        # Add timeout for long-running tests
        cmd.extend(["--timeout=300"])
        
        try:
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                capture_output=False,  # Show output in real-time
                text=True
            )
            
            return result.returncode == 0
            
        except Exception as e:
            logger.error(f"Error running test suite {test_file}: {e}")
            return False
    
    def run_all_tests(self):
        """Run all end-to-end tests."""
        logger.info("Starting comprehensive end-to-end test run")
        logger.info("=" * 80)
        
        # Test suites to run
        test_suites = [
            {
                "name": "Docker Compose Integration Tests",
                "file": "tests/test_docker_compose_integration.py",
                "markers": "integration and slow",
                "description": "Tests Docker Compose startup, health validation, and service orchestration"
            },
            {
                "name": "Frontend-Backend Integration Tests", 
                "file": "tests/test_frontend_backend_integration.py",
                "markers": "integration and slow",
                "description": "Tests API communication, CORS, WebSocket integration, and UI functionality"
            },
            {
                "name": "Network Monitoring Workflow Tests",
                "file": "tests/test_network_monitoring_workflow.py", 
                "markers": "integration and slow",
                "description": "Tests network traffic capture, threat detection, and alert management workflows"
            }
        ]
        
        results = {}
        
        for suite in test_suites:
            logger.info(f"\n{'-' * 60}")
            logger.info(f"Running: {suite['name']}")
            logger.info(f"Description: {suite['description']}")
            logger.info(f"File: {suite['file']}")
            logger.info(f"{'-' * 60}")
            
            success = self.run_test_suite(suite["file"], suite.get("markers"))
            results[suite["name"]] = success
            
            if success:
                logger.info(f"[PASS] {suite['name']} - PASSED")
            else:
                logger.error(f"[FAIL] {suite['name']} - FAILED")
        
        # Summary
        logger.info("\n" + "=" * 80)
        logger.info("END-TO-END TEST SUMMARY")
        logger.info("=" * 80)
        
        passed = sum(1 for success in results.values() if success)
        total = len(results)
        
        for suite_name, success in results.items():
            status = "PASSED" if success else "FAILED"
            icon = "[PASS]" if success else "[FAIL]"
            logger.info(f"{icon} {suite_name}: {status}")
        
        logger.info(f"\nOverall: {passed}/{total} test suites passed")
        
        if passed == total:
            logger.info("SUCCESS: All end-to-end tests passed!")
            return True
        else:
            logger.error(f"FAILURE: {total - passed} test suite(s) failed")
            return False


def main():
    """Main entry point for end-to-end test runner."""
    runner = E2ETestRunner()
    
    # Check prerequisites
    if not runner.check_prerequisites():
        logger.error("Prerequisites not met. Please install required tools.")
        sys.exit(1)
    
    # Parse command line arguments
    import argparse
    parser = argparse.ArgumentParser(description="Run end-to-end tests for NSM system")
    parser.add_argument("--no-services", action="store_true", 
                       help="Skip starting services (assume they're already running)")
    parser.add_argument("--keep-services", action="store_true",
                       help="Keep services running after tests")
    parser.add_argument("--test-file", type=str,
                       help="Run specific test file only")
    parser.add_argument("--markers", type=str,
                       help="Run tests with specific markers")
    
    args = parser.parse_args()
    
    services_started = False
    
    try:
        # Start services if needed
        if not args.no_services:
            if not runner.start_services():
                logger.error("Failed to start services")
                sys.exit(1)
            services_started = True
        else:
            # Just wait for existing services
            if not runner.wait_for_services():
                logger.error("Services not ready")
                sys.exit(1)
        
        # Run tests
        if args.test_file:
            # Run specific test file
            success = runner.run_test_suite(args.test_file, args.markers)
        else:
            # Run all tests
            success = runner.run_all_tests()
        
        # Exit with appropriate code
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("Test run interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        # Clean up services if we started them
        if services_started and not args.keep_services:
            runner.stop_services()


if __name__ == "__main__":
    main()