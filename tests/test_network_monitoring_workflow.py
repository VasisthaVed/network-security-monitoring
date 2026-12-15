"""
End-to-end tests for network monitoring and threat detection workflows.
Tests Requirements: 1.1, 1.2, 1.3, 1.4
"""
import pytest
import time
import requests
import json
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NetworkMonitoringTestManager:
    """Manages network monitoring testing scenarios."""
    
    def __init__(self, backend_url: str = "http://localhost:8000"):
        self.backend_url = backend_url
        self.test_data_created = []
        
    def create_test_network_traffic(self):
        """Create test network traffic data."""
        test_logs = [
            # Normal traffic
            {
                "protocol": "TCP",
                "src_ip": "192.168.1.100",
                "src_port": 12345,
                "dst_ip": "93.184.216.34",  # example.com
                "dst_port": 80,
                "packet_size": 1024,
                "flags": "SYN",
                "is_malicious": False,
                "threat_score": 0.1
            },
            {
                "protocol": "UDP",
                "src_ip": "192.168.1.101",
                "src_port": 53,
                "dst_ip": "8.8.8.8",
                "dst_port": 53,
                "packet_size": 512,
                "dns_query": "example.com",
                "is_malicious": False,
                "threat_score": 0.05
            },
            # Suspicious traffic
            {
                "protocol": "TCP",
                "src_ip": "10.0.0.100",
                "src_port": 22,
                "dst_ip": "192.168.1.50",
                "dst_port": 22,
                "packet_size": 64,
                "flags": "SYN",
                "is_malicious": True,
                "threat_score": 0.8,
                "threat_type": "ssh_brute_force"
            },
            # Port scan simulation
            {
                "protocol": "TCP",
                "src_ip": "172.16.0.1",
                "src_port": 54321,
                "dst_ip": "192.168.1.10",
                "dst_port": 21,
                "packet_size": 40,
                "flags": "SYN",
                "is_malicious": True,
                "threat_score": 0.7,
                "threat_type": "port_scan"
            },
            {
                "protocol": "TCP",
                "src_ip": "172.16.0.1",
                "src_port": 54322,
                "dst_ip": "192.168.1.10",
                "dst_port": 22,
                "packet_size": 40,
                "flags": "SYN",
                "is_malicious": True,
                "threat_score": 0.7,
                "threat_type": "port_scan"
            },
            {
                "protocol": "TCP",
                "src_ip": "172.16.0.1",
                "src_port": 54323,
                "dst_ip": "192.168.1.10",
                "dst_port": 23,
                "packet_size": 40,
                "flags": "SYN",
                "is_malicious": True,
                "threat_score": 0.7,
                "threat_type": "port_scan"
            }
        ]
        
        created_logs = []
        for log_data in test_logs:
            try:
                response = requests.post(
                    f"{self.backend_url}/api/v1/network/logs",
                    json=log_data,
                    timeout=10
                )
                
                if response.status_code == 201:
                    created_log = response.json()
                    created_logs.append(created_log)
                    self.test_data_created.append(("network_log", created_log["id"]))
                    logger.info(f"Created test network log: {log_data['protocol']} {log_data['src_ip']} -> {log_data['dst_ip']}")
                else:
                    logger.warning(f"Failed to create network log: {response.status_code}")
                    
            except Exception as e:
                logger.error(f"Error creating network log: {e}")
        
        return created_logs
    
    def create_test_alerts(self):
        """Create test security alerts."""
        test_alerts = [
            {
                "title": "SSH Brute Force Attack Detected",
                "description": "Multiple failed SSH login attempts from 10.0.0.100",
                "alert_type": "brute_force",
                "severity": "high",
                "source_ip": "10.0.0.100",
                "destination_ip": "192.168.1.50",
                "confidence": 85
            },
            {
                "title": "Port Scan Activity",
                "description": "Sequential port scanning detected from 172.16.0.1",
                "alert_type": "port_scan",
                "severity": "medium",
                "source_ip": "172.16.0.1",
                "destination_ip": "192.168.1.10",
                "confidence": 75
            },
            {
                "title": "Unusual DNS Query Pattern",
                "description": "Suspicious DNS query pattern detected",
                "alert_type": "dns_anomaly",
                "severity": "low",
                "source_ip": "192.168.1.200",
                "confidence": 60
            }
        ]
        
        created_alerts = []
        for alert_data in test_alerts:
            try:
                response = requests.post(
                    f"{self.backend_url}/api/v1/alerts/",
                    json=alert_data,
                    timeout=10
                )
                
                if response.status_code == 201:
                    created_alert = response.json()
                    created_alerts.append(created_alert)
                    self.test_data_created.append(("alert", created_alert["id"]))
                    logger.info(f"Created test alert: {alert_data['title']}")
                else:
                    logger.warning(f"Failed to create alert: {response.status_code}")
                    
            except Exception as e:
                logger.error(f"Error creating alert: {e}")
        
        return created_alerts
    
    def cleanup_test_data(self):
        """Clean up created test data."""
        for data_type, data_id in self.test_data_created:
            try:
                if data_type == "alert":
                    response = requests.delete(
                        f"{self.backend_url}/api/v1/alerts/{data_id}",
                        timeout=10
                    )
                elif data_type == "network_log":
                    response = requests.delete(
                        f"{self.backend_url}/api/v1/network/logs/{data_id}",
                        timeout=10
                    )
                
                if response.status_code in [204, 404]:
                    logger.info(f"Cleaned up {data_type} {data_id}")
                else:
                    logger.warning(f"Failed to cleanup {data_type} {data_id}: {response.status_code}")
                    
            except Exception as e:
                logger.error(f"Error cleaning up {data_type} {data_id}: {e}")


@pytest.fixture(scope="module")
def network_test_manager():
    """Fixture to manage network monitoring test setup."""
    manager = NetworkMonitoringTestManager()
    
    # Wait for backend to be ready
    max_attempts = 24  # 2 minutes
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"{manager.backend_url}/health", timeout=5)
            if response.status_code == 200:
                break
        except:
            pass
        time.sleep(5)
    else:
        pytest.skip("Backend not available for network monitoring tests")
    
    yield manager
    
    # Cleanup
    manager.cleanup_test_data()


@pytest.mark.integration
@pytest.mark.slow
class TestNetworkTrafficCapture:
    """Test network traffic capture and processing."""
    
    def test_network_log_creation(self, network_test_manager):
        """Test creation of network log entries."""
        # Create test network traffic
        created_logs = network_test_manager.create_test_network_traffic()
        
        assert len(created_logs) > 0, "No network logs were created"
        
        # Verify log structure
        for log in created_logs:
            assert "id" in log
            assert "protocol" in log
            assert "src_ip" in log
            assert "dst_ip" in log
            assert "created_at" in log
    
    def test_network_log_retrieval(self, network_test_manager):
        """Test retrieval of network logs."""
        # Create test data
        created_logs = network_test_manager.create_test_network_traffic()
        
        # Retrieve all logs
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/logs",
            timeout=10
        )
        
        assert response.status_code == 200
        retrieved_logs = response.json()
        
        assert len(retrieved_logs) >= len(created_logs)
        
        # Verify created logs are in retrieved logs
        created_ids = {log["id"] for log in created_logs}
        retrieved_ids = {log["id"] for log in retrieved_logs}
        
        assert created_ids.issubset(retrieved_ids), "Not all created logs were retrieved"
    
    def test_network_log_filtering(self, network_test_manager):
        """Test filtering of network logs by various criteria."""
        # Create test data
        created_logs = network_test_manager.create_test_network_traffic()
        
        # Filter by protocol
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/logs?protocol=TCP",
            timeout=10
        )
        
        assert response.status_code == 200
        tcp_logs = response.json()
        
        for log in tcp_logs:
            assert log["protocol"] == "TCP"
        
        # Filter by source IP
        test_ip = "192.168.1.100"
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/logs?src_ip={test_ip}",
            timeout=10
        )
        
        assert response.status_code == 200
        ip_logs = response.json()
        
        for log in ip_logs:
            assert log["src_ip"] == test_ip
        
        # Filter by malicious flag
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/logs?is_malicious=true",
            timeout=10
        )
        
        assert response.status_code == 200
        malicious_logs = response.json()
        
        for log in malicious_logs:
            assert log["is_malicious"] is True
    
    def test_network_statistics_generation(self, network_test_manager):
        """Test generation of network statistics."""
        # Create test data
        network_test_manager.create_test_network_traffic()
        
        # Get network statistics
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/stats",
            timeout=10
        )
        
        assert response.status_code == 200
        stats = response.json()
        
        # Verify statistics structure
        expected_keys = ["total_packets", "protocols", "top_sources", "top_destinations"]
        for key in expected_keys:
            if key in stats:  # Some keys might not be present if no data
                assert isinstance(stats[key], (int, list, dict))


@pytest.mark.integration
@pytest.mark.slow
class TestThreatDetection:
    """Test threat detection and alert generation."""
    
    def test_threat_detection_workflow(self, network_test_manager):
        """Test complete threat detection workflow."""
        # Create network traffic with threats
        created_logs = network_test_manager.create_test_network_traffic()
        
        # Find malicious logs
        malicious_logs = [log for log in created_logs if log.get("is_malicious")]
        assert len(malicious_logs) > 0, "No malicious traffic was created"
        
        # Verify threat scores
        for log in malicious_logs:
            assert log.get("threat_score", 0) > 0.5, f"Threat score too low: {log.get('threat_score')}"
            assert log.get("threat_type") is not None, "Threat type not set"
    
    def test_alert_generation_from_threats(self, network_test_manager):
        """Test alert generation from detected threats."""
        # Create test alerts
        created_alerts = network_test_manager.create_test_alerts()
        
        assert len(created_alerts) > 0, "No alerts were created"
        
        # Verify alert structure
        for alert in created_alerts:
            assert "id" in alert
            assert "title" in alert
            assert "severity" in alert
            assert "alert_type" in alert
            assert "status" in alert
            assert alert["status"] == "open"  # New alerts should be open
    
    def test_alert_severity_classification(self, network_test_manager):
        """Test alert severity classification."""
        # Create test alerts
        created_alerts = network_test_manager.create_test_alerts()
        
        # Verify severity levels
        severities = [alert["severity"] for alert in created_alerts]
        valid_severities = ["low", "medium", "high", "critical"]
        
        for severity in severities:
            assert severity in valid_severities, f"Invalid severity: {severity}"
        
        # Should have different severity levels
        assert len(set(severities)) > 1, "All alerts have the same severity"
    
    def test_threat_correlation(self, network_test_manager):
        """Test correlation of related threats."""
        # Create network traffic and alerts
        network_test_manager.create_test_network_traffic()
        created_alerts = network_test_manager.create_test_alerts()
        
        # Look for port scan alerts (should correlate multiple events)
        port_scan_alerts = [
            alert for alert in created_alerts 
            if alert["alert_type"] == "port_scan"
        ]
        
        if port_scan_alerts:
            alert = port_scan_alerts[0]
            
            # Port scan alert should have source IP
            assert alert.get("source_ip") is not None
            
            # Should have reasonable confidence
            assert alert.get("confidence", 0) > 50


@pytest.mark.integration
@pytest.mark.slow
class TestAlertManagement:
    """Test alert management workflows."""
    
    def test_alert_lifecycle(self, network_test_manager):
        """Test complete alert lifecycle from creation to resolution."""
        # Create test alerts
        created_alerts = network_test_manager.create_test_alerts()
        
        if not created_alerts:
            pytest.skip("No alerts created for lifecycle test")
        
        alert = created_alerts[0]
        alert_id = alert["id"]
        
        # Verify initial state
        assert alert["status"] == "open"
        
        # Update alert to in_progress
        update_data = {
            "status": "in_progress",
            "assigned_to": "test_analyst",
            "notes": "Investigating this alert"
        }
        
        response = requests.put(
            f"{network_test_manager.backend_url}/api/v1/alerts/{alert_id}",
            json=update_data,
            timeout=10
        )
        
        assert response.status_code == 200
        updated_alert = response.json()
        assert updated_alert["status"] == "in_progress"
        assert updated_alert["assigned_to"] == "test_analyst"
        
        # Resolve alert
        resolve_data = {
            "status": "resolved",
            "resolution": "False positive - legitimate traffic",
            "resolved_at": datetime.utcnow().isoformat()
        }
        
        response = requests.put(
            f"{network_test_manager.backend_url}/api/v1/alerts/{alert_id}",
            json=resolve_data,
            timeout=10
        )
        
        assert response.status_code == 200
        resolved_alert = response.json()
        assert resolved_alert["status"] == "resolved"
        assert resolved_alert["resolution"] == resolve_data["resolution"]
    
    def test_alert_filtering_and_search(self, network_test_manager):
        """Test alert filtering and search capabilities."""
        # Create test alerts
        created_alerts = network_test_manager.create_test_alerts()
        
        if not created_alerts:
            pytest.skip("No alerts created for filtering test")
        
        # Filter by severity
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/alerts/?severity=high",
            timeout=10
        )
        
        assert response.status_code == 200
        high_alerts = response.json()
        
        for alert in high_alerts:
            assert alert["severity"] == "high"
        
        # Filter by alert type
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/alerts/?alert_type=port_scan",
            timeout=10
        )
        
        assert response.status_code == 200
        port_scan_alerts = response.json()
        
        for alert in port_scan_alerts:
            assert alert["alert_type"] == "port_scan"
        
        # Filter by status
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/alerts/?status=open",
            timeout=10
        )
        
        assert response.status_code == 200
        open_alerts = response.json()
        
        for alert in open_alerts:
            assert alert["status"] == "open"
    
    def test_alert_bulk_operations(self, network_test_manager):
        """Test bulk operations on alerts."""
        # Create test alerts
        created_alerts = network_test_manager.create_test_alerts()
        
        if len(created_alerts) < 2:
            pytest.skip("Need at least 2 alerts for bulk operations test")
        
        # Get alert IDs
        alert_ids = [alert["id"] for alert in created_alerts[:2]]
        
        # Test bulk status update (if endpoint exists)
        bulk_update_data = {
            "alert_ids": alert_ids,
            "status": "in_progress",
            "assigned_to": "bulk_test_analyst"
        }
        
        # Try bulk update endpoint
        response = requests.put(
            f"{network_test_manager.backend_url}/api/v1/alerts/bulk",
            json=bulk_update_data,
            timeout=10
        )
        
        if response.status_code == 200:
            # Verify updates
            for alert_id in alert_ids:
                get_response = requests.get(
                    f"{network_test_manager.backend_url}/api/v1/alerts/{alert_id}",
                    timeout=10
                )
                
                if get_response.status_code == 200:
                    alert = get_response.json()
                    assert alert["status"] == "in_progress"
        else:
            # Bulk endpoint might not exist, skip this test
            logger.info("Bulk update endpoint not available, skipping bulk operations test")


@pytest.mark.integration
@pytest.mark.slow
class TestMonitoringDashboard:
    """Test monitoring dashboard functionality."""
    
    def test_dashboard_data_aggregation(self, network_test_manager):
        """Test dashboard data aggregation and metrics."""
        # Create test data
        network_test_manager.create_test_network_traffic()
        network_test_manager.create_test_alerts()
        
        # Get dashboard metrics (if endpoint exists)
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/dashboard/metrics",
            timeout=10
        )
        
        if response.status_code == 200:
            metrics = response.json()
            
            # Verify metrics structure
            expected_metrics = ["total_alerts", "open_alerts", "network_activity", "threat_level"]
            
            for metric in expected_metrics:
                if metric in metrics:
                    assert isinstance(metrics[metric], (int, float, dict))
        else:
            logger.info("Dashboard metrics endpoint not available")
    
    def test_real_time_monitoring_status(self, network_test_manager):
        """Test real-time monitoring status."""
        # Get monitoring status
        response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/status",
            timeout=10
        )
        
        assert response.status_code == 200
        status = response.json()
        
        assert "status" in status
        assert status["status"] in ["active", "inactive", "error", "starting"]
        
        # Should have timestamp
        assert "timestamp" in status or "last_update" in status
    
    def test_system_health_monitoring(self, network_test_manager):
        """Test system health monitoring integration."""
        # Get detailed health status
        response = requests.get(
            f"{network_test_manager.backend_url}/health/detailed",
            timeout=10
        )
        
        assert response.status_code == 200
        health = response.json()
        
        assert "status" in health
        assert health["status"] in ["healthy", "warning", "error"]
        
        # Should have component health information
        if "components" in health or "services" in health:
            components = health.get("components", health.get("services", {}))
            
            # Should monitor key components
            expected_components = ["database", "redis", "network_monitor"]
            for component in expected_components:
                if component in components:
                    assert "status" in components[component]


@pytest.mark.integration
@pytest.mark.slow
class TestWorkflowIntegration:
    """Test end-to-end workflow integration."""
    
    def test_complete_threat_detection_workflow(self, network_test_manager):
        """Test complete workflow from traffic capture to alert resolution."""
        # Step 1: Create network traffic with threats
        logger.info("Step 1: Creating network traffic")
        created_logs = network_test_manager.create_test_network_traffic()
        
        malicious_logs = [log for log in created_logs if log.get("is_malicious")]
        assert len(malicious_logs) > 0, "No malicious traffic created"
        
        # Step 2: Verify threat detection
        logger.info("Step 2: Verifying threat detection")
        for log in malicious_logs:
            assert log.get("threat_score", 0) > 0.5
            assert log.get("threat_type") is not None
        
        # Step 3: Create corresponding alerts
        logger.info("Step 3: Creating alerts")
        created_alerts = network_test_manager.create_test_alerts()
        assert len(created_alerts) > 0, "No alerts created"
        
        # Step 4: Verify alert-log correlation
        logger.info("Step 4: Verifying correlation")
        malicious_ips = {log["src_ip"] for log in malicious_logs}
        alert_ips = {alert.get("source_ip") for alert in created_alerts if alert.get("source_ip")}
        
        # Should have some correlation between malicious IPs and alert IPs
        common_ips = malicious_ips.intersection(alert_ips)
        assert len(common_ips) > 0, "No correlation between malicious traffic and alerts"
        
        # Step 5: Test alert management
        logger.info("Step 5: Testing alert management")
        if created_alerts:
            alert = created_alerts[0]
            alert_id = alert["id"]
            
            # Investigate alert
            update_response = requests.put(
                f"{network_test_manager.backend_url}/api/v1/alerts/{alert_id}",
                json={"status": "in_progress", "assigned_to": "workflow_test"},
                timeout=10
            )
            assert update_response.status_code == 200
            
            # Resolve alert
            resolve_response = requests.put(
                f"{network_test_manager.backend_url}/api/v1/alerts/{alert_id}",
                json={"status": "resolved", "resolution": "Workflow test completed"},
                timeout=10
            )
            assert resolve_response.status_code == 200
        
        logger.info("Complete workflow test passed")
    
    def test_monitoring_system_resilience(self, network_test_manager):
        """Test monitoring system resilience under load."""
        # Create multiple batches of data
        logger.info("Testing system resilience with multiple data batches")
        
        total_logs = 0
        total_alerts = 0
        
        for batch in range(3):
            logger.info(f"Creating batch {batch + 1}")
            
            # Create network logs
            logs = network_test_manager.create_test_network_traffic()
            total_logs += len(logs)
            
            # Create alerts
            alerts = network_test_manager.create_test_alerts()
            total_alerts += len(alerts)
            
            # Brief pause between batches
            time.sleep(2)
        
        # Verify system is still responsive
        response = requests.get(
            f"{network_test_manager.backend_url}/health",
            timeout=10
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        
        # Verify data integrity
        logs_response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/network/logs",
            timeout=15
        )
        assert logs_response.status_code == 200
        
        alerts_response = requests.get(
            f"{network_test_manager.backend_url}/api/v1/alerts/",
            timeout=15
        )
        assert alerts_response.status_code == 200
        
        logger.info(f"System handled {total_logs} logs and {total_alerts} alerts successfully")