# End-to-End Testing Guide

This directory contains comprehensive end-to-end tests for the Network Security Monitoring and Threat Detection System. These tests validate the complete system functionality from Docker container orchestration to frontend-backend integration and network monitoring workflows.

## Test Structure

### Test Files

- **`test_docker_compose_integration.py`** - Tests Docker Compose startup, health validation, and service orchestration
- **`test_frontend_backend_integration.py`** - Tests API communication, CORS, WebSocket integration, and UI functionality  
- **`test_network_monitoring_workflow.py`** - Tests network traffic capture, threat detection, and alert management workflows
- **`run_e2e_tests.py`** - Main test runner that orchestrates all end-to-end tests
- **`validate_e2e_setup.py`** - Validation script to check if the test environment is properly configured

### Test Categories

Tests are organized into the following categories:

1. **Docker Compose Integration Tests**
   - Service startup and dependency management
   - Health check validation
   - Network connectivity between services
   - Volume persistence and data recovery
   - Service restart and recovery scenarios

2. **Frontend-Backend Integration Tests**
   - API endpoint accessibility and CORS configuration
   - Complete API data flow (CRUD operations)
   - Frontend loading and navigation
   - WebSocket real-time communication
   - Error handling and performance testing

3. **Network Monitoring Workflow Tests**
   - Network traffic capture and processing
   - Threat detection and scoring
   - Alert generation and management
   - Dashboard data aggregation
   - Complete end-to-end security workflows

## Prerequisites

### Required Tools

- **Docker** - For container orchestration
- **Docker Compose** - For multi-service management
- **Python 3.8+** - For running test scripts

### Optional Dependencies

Install test dependencies for full functionality:

```bash
pip install -r tests/requirements.txt
```

Dependencies include:
- `pytest` - Test framework
- `requests` - HTTP client for API testing
- `docker` - Docker Python client
- `selenium` - Web browser automation
- `psycopg2-binary` - PostgreSQL client
- `redis` - Redis client
- `websocket-client` - WebSocket client

## Quick Start

### 1. Validate Test Setup

Before running tests, validate that your environment is properly configured:

```bash
python tests/validate_e2e_setup.py
```

This will check:
- Test file validity
- Docker and Docker Compose availability
- Docker Compose file validation
- Test dependencies (optional)

### 2. Run All Tests

To run the complete end-to-end test suite:

```bash
python tests/run_e2e_tests.py
```

This will:
- Start all services using Docker Compose
- Wait for services to be ready
- Run all test suites in sequence
- Generate a comprehensive test report
- Clean up services after testing

### 3. Run Specific Test Suites

To run a specific test file:

```bash
python tests/run_e2e_tests.py --test-file tests/test_docker_compose_integration.py
```

To run tests with specific markers:

```bash
python tests/run_e2e_tests.py --markers "integration and slow"
```

### 4. Advanced Options

**Skip service startup** (if services are already running):
```bash
python tests/run_e2e_tests.py --no-services
```

**Keep services running** after tests:
```bash
python tests/run_e2e_tests.py --keep-services
```

## Test Configuration

### Service URLs

Tests expect services to be available at:
- **Backend API**: `http://localhost:8000`
- **Frontend**: `http://localhost:3000`
- **Database**: `localhost:5432`
- **Redis**: `localhost:6379`

### Test Data

Tests create temporary data during execution:
- Test network logs and traffic patterns
- Test security alerts and incidents
- Test user accounts and configurations

All test data is automatically cleaned up after test completion.

### Timeouts

Default timeouts are configured for:
- Service startup: 300 seconds (5 minutes)
- Service health checks: 120 seconds (2 minutes)
- API requests: 10 seconds
- WebSocket connections: 10 seconds

## Test Markers

Tests use pytest markers for categorization:

- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.slow` - Long-running tests (>30 seconds)
- `@pytest.mark.skip` - Temporarily disabled tests

## Troubleshooting

### Common Issues

**Services not starting:**
- Check Docker and Docker Compose are installed and running
- Verify ports 3000, 8000, 5432, 6379 are not in use
- Check Docker Compose file syntax with `docker-compose config`

**Test dependencies missing:**
- Install dependencies: `pip install -r tests/requirements.txt`
- Some tests will be skipped if optional dependencies are not available

**WebDriver issues (Selenium):**
- Install Chrome browser
- Install ChromeDriver or use headless mode
- Tests will be skipped if WebDriver is not available

**Database connection issues:**
- Ensure PostgreSQL container is healthy
- Check database credentials in environment files
- Verify network connectivity between containers

### Debug Mode

For detailed debugging, run tests with verbose output:

```bash
python tests/run_e2e_tests.py --test-file tests/test_docker_compose_integration.py --markers "not slow"
```

Or run pytest directly for more control:

```bash
pytest tests/test_docker_compose_integration.py -v -s --tb=long
```

### Log Analysis

Check service logs if tests fail:

```bash
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres
```

## Test Development

### Adding New Tests

1. Create test functions following the naming convention `test_*`
2. Use appropriate pytest markers (`@pytest.mark.integration`, `@pytest.mark.slow`)
3. Include proper setup and teardown
4. Add comprehensive assertions and error messages
5. Update this README with new test descriptions

### Test Data Management

- Use fixtures for test data setup and cleanup
- Create realistic but safe test data
- Ensure tests are isolated and don't affect each other
- Clean up all created resources in teardown

### Performance Considerations

- Mark long-running tests with `@pytest.mark.slow`
- Use appropriate timeouts for different operations
- Consider parallel test execution for independent tests
- Monitor resource usage during test execution

## Continuous Integration

These tests are designed to run in CI/CD environments:

- All dependencies are containerized
- Tests clean up after themselves
- Exit codes indicate success/failure
- Comprehensive logging for debugging

Example CI configuration:

```yaml
test:
  script:
    - python tests/validate_e2e_setup.py
    - python tests/run_e2e_tests.py --no-services
  services:
    - docker:dind
```

## Contributing

When contributing to the test suite:

1. Follow existing test patterns and conventions
2. Add appropriate documentation and comments
3. Ensure tests are reliable and not flaky
4. Test both success and failure scenarios
5. Update this README for significant changes

## Support

For issues with the test suite:

1. Check the troubleshooting section above
2. Run the validation script to identify configuration issues
3. Review service logs for runtime errors
4. Consult the main project documentation for system requirements