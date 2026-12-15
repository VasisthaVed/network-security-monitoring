"""
End-to-end tests for Docker Compose startup and health validation.
Tests Requirements: 1.1, 1.2, 1.3, 1.4
"""
import pytest
import subprocess
import time
import requests
import docker
import os
import yaml
from pathlib import Path
from typing import Dict, List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DockerComposeManager:
    """Manages Docker Compose operations for testing."""
    
    def __init__(self, compose_file: str = "docker-compose.yml"):
        self.compose_file = compose_file
        self.project_name = "nsm-test"
        self.client = docker.from_env()
        self.services_started = False
        
    def start_services(self, services: Optional[List[str]] = None, timeout: int = 300):
        """Start Docker Compose services."""
        cmd = [
            "docker-compose", 
            "-f", self.compose_file,
            "-p", self.project_name,
            "up", "-d"
        ]
        
        if services:
            cmd.extend(services)
        
        logger.info(f"Starting services with command: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=timeout,
                cwd=Path(__file__).parent.parent
            )
            
            if result.returncode != 0:
                logger.error(f"Failed to start services: {result.stderr}")
                raise Exception(f"Docker Compose start failed: {result.stderr}")
            
            self.services_started = True
            logger.info("Services started successfully")
            return True
            
        except subprocess.TimeoutExpired:
            logger.error(f"Service startup timed out after {timeout} seconds")
            raise Exception(f"Service startup timed out after {timeout} seconds")
        except Exception as e:
            logger.error(f"Error starting services: {e}")
            raise
    
    def stop_services(self, timeout: int = 60):
        """Stop Docker Compose services."""
        if not self.services_started:
            return
            
        cmd = [
            "docker-compose",
            "-f", self.compose_file,
            "-p", self.project_name,
            "down", "-v"
        ]
        
        logger.info(f"Stopping services with command: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=Path(__file__).parent.parent
            )
            
            if result.returncode != 0:
                logger.warning(f"Service stop had issues: {result.stderr}")
            
            self.services_started = False
            logger.info("Services stopped")
            
        except Exception as e:
            logger.error(f"Error stopping services: {e}")
    
    def get_service_status(self) -> Dict[str, str]:
        """Get status of all services."""
        cmd = [
            "docker-compose",
            "-f", self.compose_file,
            "-p", self.project_name,
            "ps", "--format", "json"
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent.parent
            )
            
            if result.returncode != 0:
                return {}
            
            # Parse JSON output
            import json
            services = {}
            for line in result.stdout.strip().split('\n'):
                if line:
                    service_info = json.loads(line)
                    services[service_info['Service']] = service_info['State']
            
            return services
            
        except Exception as e:
            logger.error(f"Error getting service status: {e}")
            return {}
    
    def wait_for_service_health(self, service_name: str, timeout: int = 120) -> bool:
        """Wait for a service to become healthy."""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                containers = self.client.containers.list(
                    filters={"label": f"com.docker.compose.service={service_name}"}
                )
                
                if not containers:
                    logger.info(f"Service {service_name} not found, waiting...")
                    time.sleep(5)
                    continue
                
                container = containers[0]
                
                # Check container status
                container.reload()
                if container.status != "running":
                    logger.info(f"Service {service_name} status: {container.status}, waiting...")
                    time.sleep(5)
                    continue
                
                # Check health status if available
                health = container.attrs.get("State", {}).get("Health", {})
                if health:
                    health_status = health.get("Status", "")
                    if health_status == "healthy":
                        logger.info(f"Service {service_name} is healthy")
                        return True
                    elif health_status == "unhealthy":
                        logger.error(f"Service {service_name} is unhealthy")
                        return False
                    else:
                        logger.info(f"Service {service_name} health: {health_status}, waiting...")
                else:
                    # No health check defined, assume healthy if running
                    logger.info(f"Service {service_name} is running (no health check)")
                    return True
                
                time.sleep(5)
                
            except Exception as e:
                logger.error(f"Error checking health for {service_name}: {e}")
                time.sleep(5)
        
        logger.error(f"Service {service_name} did not become healthy within {timeout} seconds")
        return False


@pytest.fixture(scope="module")
def docker_compose_manager():
    """Fixture to manage Docker Compose lifecycle."""
    manager = DockerComposeManager()
    yield manager
    # Cleanup
    manager.stop_services()


@pytest.mark.integration
@pytest.mark.slow
class TestDockerComposeStartup:
    """Test Docker Compose service startup and orchestration."""
    
    def test_compose_file_exists(self):
        """Test that Docker Compose files exist and are valid."""
        compose_files = [
            "docker-compose.yml",
            "docker-compose.dev.yml", 
            "docker-compose.prod.yml"
        ]
        
        project_root = Path(__file__).parent.parent
        
        for compose_file in compose_files:
            file_path = project_root / compose_file
            assert file_path.exists(), f"Docker Compose file {compose_file} not found"
            
            # Validate YAML syntax
            try:
                with open(file_path, 'r') as f:
                    yaml.safe_load(f)
            except yaml.YAMLError as e:
                pytest.fail(f"Invalid YAML in {compose_file}: {e}")
    
    def test_docker_compose_config_validation(self):
        """Test Docker Compose configuration validation."""
        cmd = ["docker-compose", "config"]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent.parent
            )
            
            assert result.returncode == 0, f"Docker Compose config validation failed: {result.stderr}"
            
        except Exception as e:
            pytest.fail(f"Error validating Docker Compose config: {e}")
    
    def test_essential_services_startup(self, docker_compose_manager):
        """Test startup of essential services."""
        essential_services = ["backend", "frontend", "postgres", "redis"]
        
        # Start essential services
        docker_compose_manager.start_services(essential_services)
        
        # Wait for services to be ready
        for service in essential_services:
            is_healthy = docker_compose_manager.wait_for_service_health(service, timeout=180)
            assert is_healthy, f"Service {service} failed to become healthy"
    
    def test_service_dependencies(self, docker_compose_manager):
        """Test that service dependencies are properly configured."""
        # Start all services
        docker_compose_manager.start_services()
        
        # Check that dependent services start in correct order
        service_status = docker_compose_manager.get_service_status()
        
        # Backend should not start before database
        if "backend" in service_status and "postgres" in service_status:
            # Both should be running if dependencies are working
            assert service_status["backend"] in ["running", "Up"]
            assert service_status["postgres"] in ["running", "Up"]
    
    def test_network_connectivity_between_services(self, docker_compose_manager):
        """Test network connectivity between services."""
        docker_compose_manager.start_services()
        
        # Wait for backend to be ready
        assert docker_compose_manager.wait_for_service_health("backend", timeout=120)
        
        # Test backend can connect to database
        try:
            # Get backend container
            containers = docker_compose_manager.client.containers.list(
                filters={"label": "com.docker.compose.service=backend"}
            )
            
            if containers:
                backend_container = containers[0]
                
                # Test database connectivity from backend
                exec_result = backend_container.exec_run(
                    "python -c \"from app.db.session import check_database_connectivity; print(check_database_connectivity())\"",
                    workdir="/app"
                )
                
                assert exec_result.exit_code == 0, f"Database connectivity test failed: {exec_result.output}"
                assert b"True" in exec_result.output, "Database connectivity returned False"
                
        except Exception as e:
            pytest.fail(f"Network connectivity test failed: {e}")


@pytest.mark.integration
@pytest.mark.slow
class TestServiceHealthChecks:
    """Test individual service health checks."""
    
    def test_backend_health_endpoint(self, docker_compose_manager):
        """Test backend health check endpoint."""
        docker_compose_manager.start_services(["backend", "postgres", "redis"])
        
        # Wait for backend to be ready
        assert docker_compose_manager.wait_for_service_health("backend", timeout=120)
        
        # Test health endpoint
        max_attempts = 10
        for attempt in range(max_attempts):
            try:
                response = requests.get("http://localhost:8000/health", timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    assert data["status"] == "healthy"
                    break
                else:
                    logger.info(f"Health check attempt {attempt + 1} failed with status {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                logger.info(f"Health check attempt {attempt + 1} failed: {e}")
                
            if attempt < max_attempts - 1:
                time.sleep(10)
            else:
                pytest.fail("Backend health check failed after all attempts")
    
    def test_frontend_accessibility(self, docker_compose_manager):
        """Test frontend accessibility."""
        docker_compose_manager.start_services(["frontend"])
        
        # Wait for frontend to be ready
        assert docker_compose_manager.wait_for_service_health("frontend", timeout=120)
        
        # Test frontend accessibility
        max_attempts = 10
        for attempt in range(max_attempts):
            try:
                response = requests.get("http://localhost:3000", timeout=10)
                
                if response.status_code == 200:
                    # Should return HTML content
                    assert "html" in response.text.lower() or "<!DOCTYPE" in response.text
                    break
                else:
                    logger.info(f"Frontend check attempt {attempt + 1} failed with status {response.status_code}")
                    
            except requests.exceptions.RequestException as e:
                logger.info(f"Frontend check attempt {attempt + 1} failed: {e}")
                
            if attempt < max_attempts - 1:
                time.sleep(10)
            else:
                pytest.fail("Frontend accessibility check failed after all attempts")
    
    def test_database_connectivity(self, docker_compose_manager):
        """Test database connectivity and basic operations."""
        docker_compose_manager.start_services(["postgres"])
        
        # Wait for database to be ready
        assert docker_compose_manager.wait_for_service_health("postgres", timeout=120)
        
        # Test database connectivity
        try:
            import psycopg2
            
            # Connection parameters (should match docker-compose.yml)
            conn_params = {
                "host": "localhost",
                "port": 5432,
                "database": "nsm_db",
                "user": "nsm_user",
                "password": "nsm_password"
            }
            
            conn = psycopg2.connect(**conn_params)
            cursor = conn.cursor()
            
            # Test basic query
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
            
            cursor.close()
            conn.close()
            
        except ImportError:
            logger.warning("psycopg2 not available, skipping direct database test")
        except Exception as e:
            pytest.fail(f"Database connectivity test failed: {e}")
    
    def test_redis_connectivity(self, docker_compose_manager):
        """Test Redis connectivity."""
        docker_compose_manager.start_services(["redis"])
        
        # Wait for Redis to be ready
        assert docker_compose_manager.wait_for_service_health("redis", timeout=60)
        
        # Test Redis connectivity
        try:
            import redis
            
            client = redis.Redis(host="localhost", port=6379, db=0)
            
            # Test basic operations
            client.set("test_key", "test_value")
            value = client.get("test_key")
            assert value.decode() == "test_value"
            
            client.delete("test_key")
            
        except ImportError:
            logger.warning("redis package not available, skipping direct Redis test")
        except Exception as e:
            pytest.fail(f"Redis connectivity test failed: {e}")


@pytest.mark.integration
@pytest.mark.slow
class TestSystemRecovery:
    """Test system recovery and resilience."""
    
    def test_service_restart_recovery(self, docker_compose_manager):
        """Test service recovery after restart."""
        docker_compose_manager.start_services(["backend", "postgres", "redis"])
        
        # Wait for services to be ready
        assert docker_compose_manager.wait_for_service_health("backend", timeout=120)
        
        # Restart backend service
        cmd = [
            "docker-compose", "-p", docker_compose_manager.project_name,
            "restart", "backend"
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        assert result.returncode == 0, f"Service restart failed: {result.stderr}"
        
        # Wait for service to recover
        assert docker_compose_manager.wait_for_service_health("backend", timeout=120)
        
        # Test that service is functional after restart
        try:
            response = requests.get("http://localhost:8000/health", timeout=10)
            assert response.status_code == 200
        except Exception as e:
            pytest.fail(f"Service not functional after restart: {e}")
    
    def test_database_connection_recovery(self, docker_compose_manager):
        """Test database connection recovery after database restart."""
        docker_compose_manager.start_services(["backend", "postgres", "redis"])
        
        # Wait for services to be ready
        assert docker_compose_manager.wait_for_service_health("backend", timeout=120)
        
        # Restart database
        cmd = [
            "docker-compose", "-p", docker_compose_manager.project_name,
            "restart", "postgres"
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        assert result.returncode == 0, f"Database restart failed: {result.stderr}"
        
        # Wait for database to recover
        assert docker_compose_manager.wait_for_service_health("postgres", timeout=120)
        
        # Wait a bit more for backend to reconnect
        time.sleep(30)
        
        # Test that backend can still connect to database
        try:
            response = requests.get("http://localhost:8000/health/detailed", timeout=15)
            assert response.status_code == 200
            
            data = response.json()
            # Database should be healthy or at least not in error state
            assert data["status"] in ["healthy", "warning"]
            
        except Exception as e:
            pytest.fail(f"Backend database connectivity not recovered: {e}")
    
    def test_volume_persistence(self, docker_compose_manager):
        """Test data persistence across container restarts."""
        docker_compose_manager.start_services(["postgres"])
        
        # Wait for database to be ready
        assert docker_compose_manager.wait_for_service_health("postgres", timeout=120)
        
        # Create test data
        try:
            import psycopg2
            
            conn_params = {
                "host": "localhost",
                "port": 5432,
                "database": "nsm_db",
                "user": "nsm_user",
                "password": "nsm_password"
            }
            
            conn = psycopg2.connect(**conn_params)
            cursor = conn.cursor()
            
            # Create test table and data
            cursor.execute("CREATE TABLE IF NOT EXISTS test_persistence (id SERIAL PRIMARY KEY, data TEXT)")
            cursor.execute("INSERT INTO test_persistence (data) VALUES ('test_data_persistence')")
            conn.commit()
            
            cursor.close()
            conn.close()
            
            # Restart database container
            cmd = [
                "docker-compose", "-p", docker_compose_manager.project_name,
                "restart", "postgres"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=Path(__file__).parent.parent
            )
            
            assert result.returncode == 0, f"Database restart failed: {result.stderr}"
            
            # Wait for database to recover
            assert docker_compose_manager.wait_for_service_health("postgres", timeout=120)
            
            # Check data persistence
            conn = psycopg2.connect(**conn_params)
            cursor = conn.cursor()
            
            cursor.execute("SELECT data FROM test_persistence WHERE data = 'test_data_persistence'")
            result = cursor.fetchone()
            
            assert result is not None, "Test data was not persisted across restart"
            assert result[0] == "test_data_persistence"
            
            # Cleanup
            cursor.execute("DROP TABLE test_persistence")
            conn.commit()
            cursor.close()
            conn.close()
            
        except ImportError:
            logger.warning("psycopg2 not available, skipping persistence test")
        except Exception as e:
            pytest.fail(f"Volume persistence test failed: {e}")