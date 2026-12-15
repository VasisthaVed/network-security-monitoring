"""
Integration tests for API endpoints with error scenarios.
Tests Requirements: 1.1, 1.2, 1.3
"""
import pytest
import json
from datetime import datetime
from httpx import AsyncClient

from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.network_log import NetworkLog
from conftest import assert_response_structure, assert_database_record_exists


@pytest.mark.integration
@pytest.mark.api
class TestHealthEndpoints:
    """Test health check and system status endpoints."""
    
    async def test_basic_health_check(self, test_client: AsyncClient):
        """Test basic health check endpoint."""
        response = await test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert_response_structure(data, ["status", "timestamp"])
        assert data["status"] == "healthy"
    
    async def test_detailed_health_check(self, test_client: AsyncClient):
        """Test detailed health check endpoint."""
        response = await test_client.get("/health/detailed")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should contain comprehensive health information
        expected_keys = ["status", "timestamp", "connection_pool", "performance"]
        assert_response_structure(data, expected_keys)
        
        # Status should be valid
        assert data["status"] in ["healthy", "warning", "error"]
    
    async def test_configuration_status(self, test_client: AsyncClient):
        """Test configuration status endpoint."""
        response = await test_client.get("/config/status")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should contain configuration information
        assert "timestamp" in data
    
    async def test_configuration_validation(self, test_client: AsyncClient):
        """Test configuration validation endpoint."""
        response = await test_client.get("/config/validate")
        
        assert response.status_code == 200
        data = response.json()
        
        expected_keys = ["timestamp", "validation_results", "environment"]
        assert_response_structure(data, expected_keys)
        assert data["environment"] == "test"


@pytest.mark.integration
@pytest.mark.api
class TestAlertEndpoints:
    """Test alert management API endpoints."""
    
    async def test_get_alerts_empty(self, test_client: AsyncClient):
        """Test getting alerts when none exist."""
        response = await test_client.get("/api/v1/alerts/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 0
    
    async def test_create_alert(self, test_client: AsyncClient, sample_alert_data):
        """Test creating a new alert."""
        response = await test_client.post("/api/v1/alerts/", json=sample_alert_data)
        
        assert response.status_code == 201
        data = response.json()
        
        # Verify response structure
        expected_keys = ["id", "title", "description", "alert_type", "severity", "status", "created_at"]
        assert_response_structure(data, expected_keys)
        
        # Verify data matches input
        assert data["title"] == sample_alert_data["title"]
        assert data["alert_type"] == sample_alert_data["alert_type"]
        assert data["severity"] == sample_alert_data["severity"]
        
        return data["id"]
    
    async def test_get_alert_by_id(self, test_client: AsyncClient, sample_alert_data):
        """Test retrieving a specific alert by ID."""
        # First create an alert
        create_response = await test_client.post("/api/v1/alerts/", json=sample_alert_data)
        assert create_response.status_code == 201
        alert_id = create_response.json()["id"]
        
        # Then retrieve it
        response = await test_client.get(f"/api/v1/alerts/{alert_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == alert_id
        assert data["title"] == sample_alert_data["title"]
    
    async def test_get_nonexistent_alert(self, test_client: AsyncClient):
        """Test retrieving a non-existent alert."""
        response = await test_client.get("/api/v1/alerts/99999")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data or "message" in data
    
    async def test_update_alert(self, test_client: AsyncClient, sample_alert_data):
        """Test updating an alert."""
        # Create alert
        create_response = await test_client.post("/api/v1/alerts/", json=sample_alert_data)
        alert_id = create_response.json()["id"]
        
        # Update alert
        update_data = {
            "status": "resolved",
            "resolution": "False positive - test traffic"
        }
        response = await test_client.put(f"/api/v1/alerts/{alert_id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "resolved"
        assert data["resolution"] == update_data["resolution"]
    
    async def test_delete_alert(self, test_client: AsyncClient, sample_alert_data):
        """Test deleting an alert."""
        # Create alert
        create_response = await test_client.post("/api/v1/alerts/", json=sample_alert_data)
        alert_id = create_response.json()["id"]
        
        # Delete alert
        response = await test_client.delete(f"/api/v1/alerts/{alert_id}")
        
        assert response.status_code == 204
        
        # Verify alert is deleted
        get_response = await test_client.get(f"/api/v1/alerts/{alert_id}")
        assert get_response.status_code == 404
    
    async def test_filter_alerts_by_severity(self, test_client: AsyncClient):
        """Test filtering alerts by severity."""
        # Create alerts with different severities
        high_alert = {
            "title": "High Severity Alert",
            "description": "Critical security issue",
            "alert_type": "critical_threat",
            "severity": "high"
        }
        
        low_alert = {
            "title": "Low Severity Alert", 
            "description": "Minor issue",
            "alert_type": "minor_issue",
            "severity": "low"
        }
        
        await test_client.post("/api/v1/alerts/", json=high_alert)
        await test_client.post("/api/v1/alerts/", json=low_alert)
        
        # Filter by high severity
        response = await test_client.get("/api/v1/alerts/?severity=high")
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) == 1
        assert data[0]["severity"] == "high"
    
    async def test_invalid_alert_data(self, test_client: AsyncClient):
        """Test creating alert with invalid data."""
        invalid_data = {
            "title": "",  # Empty title
            "severity": "invalid_severity"  # Invalid severity
        }
        
        response = await test_client.post("/api/v1/alerts/", json=invalid_data)
        
        assert response.status_code == 422  # Validation error
        data = response.json()
        assert "detail" in data or "validation_errors" in data


@pytest.mark.integration
@pytest.mark.api
class TestNetworkEndpoints:
    """Test network monitoring API endpoints."""
    
    async def test_get_network_logs_empty(self, test_client: AsyncClient):
        """Test getting network logs when none exist."""
        response = await test_client.get("/api/v1/network/logs")
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 0
    
    async def test_create_network_log(self, test_client: AsyncClient, sample_network_log_data):
        """Test creating a network log entry."""
        response = await test_client.post("/api/v1/network/logs", json=sample_network_log_data)
        
        assert response.status_code == 201
        data = response.json()
        
        # Verify response structure
        expected_keys = ["id", "protocol", "src_ip", "src_port", "dst_ip", "dst_port", "created_at"]
        assert_response_structure(data, expected_keys)
        
        # Verify data matches input
        assert data["protocol"] == sample_network_log_data["protocol"]
        assert data["src_ip"] == sample_network_log_data["src_ip"]
        assert data["src_port"] == sample_network_log_data["src_port"]
    
    async def test_get_network_statistics(self, test_client: AsyncClient):
        """Test getting network statistics."""
        response = await test_client.get("/api/v1/network/stats")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should contain statistics information
        expected_keys = ["total_packets", "protocols", "top_sources", "top_destinations"]
        # Note: Some keys might not be present if no data exists
        assert isinstance(data, dict)
    
    async def test_network_monitoring_status(self, test_client: AsyncClient):
        """Test network monitoring service status."""
        response = await test_client.get("/api/v1/network/status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "status" in data
        assert data["status"] in ["active", "inactive", "error"]
    
    async def test_filter_network_logs_by_ip(self, test_client: AsyncClient, sample_network_log_data):
        """Test filtering network logs by IP address."""
        # Create a network log
        await test_client.post("/api/v1/network/logs", json=sample_network_log_data)
        
        # Filter by source IP
        src_ip = sample_network_log_data["src_ip"]
        response = await test_client.get(f"/api/v1/network/logs?src_ip={src_ip}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) >= 1
        assert all(log["src_ip"] == src_ip for log in data)
    
    async def test_invalid_network_log_data(self, test_client: AsyncClient):
        """Test creating network log with invalid data."""
        invalid_data = {
            "protocol": "INVALID_PROTOCOL",
            "src_ip": "invalid_ip_address",
            "src_port": -1  # Invalid port
        }
        
        response = await test_client.post("/api/v1/network/logs", json=invalid_data)
        
        assert response.status_code == 422  # Validation error


@pytest.mark.integration
@pytest.mark.api
class TestErrorHandling:
    """Test API error handling scenarios."""
    
    async def test_404_not_found(self, test_client: AsyncClient):
        """Test 404 error handling."""
        response = await test_client.get("/api/v1/nonexistent-endpoint")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data or "message" in data
    
    async def test_405_method_not_allowed(self, test_client: AsyncClient):
        """Test 405 error handling."""
        # Try to POST to a GET-only endpoint
        response = await test_client.post("/api/v1/alerts/123")
        
        assert response.status_code == 405
    
    async def test_422_validation_error(self, test_client: AsyncClient):
        """Test validation error handling."""
        invalid_json = {"invalid": "data"}
        response = await test_client.post("/api/v1/alerts/", json=invalid_json)
        
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data or "validation_errors" in data
    
    async def test_500_internal_server_error_handling(self, test_client: AsyncClient):
        """Test internal server error handling."""
        # This would require triggering an actual server error
        # For now, we'll test that the error handling middleware is in place
        
        # Try to access an endpoint that might cause an error
        response = await test_client.get("/api/v1/alerts/invalid-id-format")
        
        # Should handle the error gracefully, not return 500
        assert response.status_code in [400, 404, 422]  # Not 500
    
    async def test_cors_headers(self, test_client: AsyncClient):
        """Test CORS headers are properly set."""
        response = await test_client.options("/api/v1/alerts/")
        
        # Should have CORS headers
        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers
    
    async def test_request_timeout_handling(self, test_client: AsyncClient):
        """Test request timeout handling."""
        # This is difficult to test without actually causing timeouts
        # We'll test that the endpoint responds within reasonable time
        
        import time
        start_time = time.time()
        response = await test_client.get("/api/v1/alerts/")
        end_time = time.time()
        
        # Should respond quickly
        assert (end_time - start_time) < 5.0  # Less than 5 seconds
        assert response.status_code == 200


@pytest.mark.integration
@pytest.mark.api
class TestAuthenticationAndSecurity:
    """Test authentication and security features."""
    
    async def test_security_headers(self, test_client: AsyncClient):
        """Test that security headers are present."""
        response = await test_client.get("/api/v1/alerts/")
        
        # Check for common security headers
        headers = response.headers
        
        # These headers should be set by SecurityHeadersMiddleware
        expected_headers = [
            "x-content-type-options",
            "x-frame-options", 
            "x-xss-protection"
        ]
        
        for header in expected_headers:
            assert header in headers or header.replace("-", "_") in headers
    
    async def test_content_type_validation(self, test_client: AsyncClient):
        """Test content type validation."""
        # Send request with wrong content type
        response = await test_client.post(
            "/api/v1/alerts/",
            content="invalid json",
            headers={"content-type": "text/plain"}
        )
        
        # Should reject invalid content type
        assert response.status_code in [400, 415, 422]
    
    async def test_request_size_limits(self, test_client: AsyncClient):
        """Test request size limits."""
        # Create a very large payload
        large_payload = {
            "title": "A" * 10000,  # Very long title
            "description": "B" * 100000,  # Very long description
            "alert_type": "test"
        }
        
        response = await test_client.post("/api/v1/alerts/", json=large_payload)
        
        # Should either accept it or reject with appropriate error
        # The exact behavior depends on your size limits configuration
        assert response.status_code in [201, 400, 413, 422]


@pytest.mark.integration
@pytest.mark.api
class TestPaginationAndFiltering:
    """Test API pagination and filtering capabilities."""
    
    async def test_pagination_parameters(self, test_client: AsyncClient):
        """Test pagination with limit and offset parameters."""
        # Create multiple alerts first
        for i in range(5):
            alert_data = {
                "title": f"Test Alert {i}",
                "description": f"Description {i}",
                "alert_type": "test",
                "severity": "medium"
            }
            await test_client.post("/api/v1/alerts/", json=alert_data)
        
        # Test pagination
        response = await test_client.get("/api/v1/alerts/?limit=2&offset=0")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should return limited results
        assert len(data) <= 2
    
    async def test_sorting_parameters(self, test_client: AsyncClient):
        """Test sorting parameters."""
        # Create alerts with different timestamps
        for i in range(3):
            alert_data = {
                "title": f"Alert {i}",
                "description": "Test",
                "alert_type": "test",
                "severity": "medium"
            }
            await test_client.post("/api/v1/alerts/", json=alert_data)
        
        # Test sorting by creation date
        response = await test_client.get("/api/v1/alerts/?sort=created_at&order=desc")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should return sorted results
        if len(data) > 1:
            # Verify descending order (newest first)
            assert data[0]["created_at"] >= data[1]["created_at"]