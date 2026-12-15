"""
Integration tests for database connectivity and operations.
Tests Requirements: 1.1, 1.2, 1.3
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import (
    check_database_health,
    check_database_connectivity,
    wait_for_database,
    get_connection_stats,
    get_db_session
)
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.network_log import NetworkLog
from conftest import (
    assert_database_record_exists,
    assert_database_record_count
)


@pytest.mark.integration
@pytest.mark.database
class TestDatabaseConnectivity:
    """Test database connectivity and connection management."""
    
    async def test_database_health_check(self, async_db_session):
        """Test comprehensive database health check functionality."""
        health_info = await check_database_health()
        
        # Verify health check structure
        assert "status" in health_info
        assert "timestamp" in health_info
        assert "connection_pool" in health_info
        assert "performance" in health_info
        assert "errors" in health_info
        assert "warnings" in health_info
        
        # Verify health status is valid
        assert health_info["status"] in ["healthy", "warning", "error"]
        
        # Verify connection pool info
        pool_info = health_info["connection_pool"]
        assert "size" in pool_info
        assert "checked_in" in pool_info
        assert "checked_out" in pool_info
        
        # Verify performance metrics
        perf_info = health_info["performance"]
        assert "total_check_time_ms" in perf_info
        assert "query_time_ms" in perf_info
        assert "active_connections" in perf_info
        
        # Performance should be reasonable
        assert perf_info["total_check_time_ms"] < 5000  # Less than 5 seconds
        assert perf_info["query_time_ms"] < 1000  # Less than 1 second
    
    def test_synchronous_database_connectivity(self, db_session):
        """Test synchronous database connectivity check."""
        # Test basic connectivity
        is_connected = check_database_connectivity()
        assert is_connected is True
        
        # Test with actual query
        result = db_session.execute(text("SELECT 1 as test_value"))
        assert result.scalar() == 1
    
    async def test_async_database_connectivity(self, async_db_session):
        """Test asynchronous database connectivity."""
        # Test basic async query
        result = await async_db_session.execute(text("SELECT 1 as test_value"))
        assert result.scalar() == 1
        
        # Test database version query
        version_result = await async_db_session.execute(text("SELECT version()"))
        version = version_result.scalar()
        assert "PostgreSQL" in version
    
    async def test_wait_for_database(self):
        """Test database availability waiting functionality."""
        # Database should already be available
        is_available = await wait_for_database(max_wait_time=10)
        assert is_available is True
    
    def test_connection_pool_stats(self):
        """Test connection pool statistics retrieval."""
        stats = get_connection_stats()
        
        # Verify stats structure
        assert "pool_size" in stats
        assert "checked_in" in stats
        assert "checked_out" in stats
        assert "overflow" in stats
        assert "invalid" in stats
        assert "connection_attempts" in stats
        
        # Verify reasonable values
        assert stats["pool_size"] >= 0
        assert stats["checked_in"] >= 0
        assert stats["checked_out"] >= 0
    
    async def test_database_session_context_manager(self):
        """Test async database session context manager."""
        async with get_db_session() as session:
            # Test session is working
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1
            
            # Test transaction capability
            await session.execute(text("CREATE TEMP TABLE test_temp (id INTEGER)"))
            await session.execute(text("INSERT INTO test_temp (id) VALUES (1)"))
            
            result = await session.execute(text("SELECT COUNT(*) FROM test_temp"))
            assert result.scalar() == 1


@pytest.mark.integration
@pytest.mark.database
class TestDatabaseOperations:
    """Test database CRUD operations with models."""
    
    def test_create_network_log(self, db_session, sample_network_log_data):
        """Test creating network log records."""
        # Create network log
        network_log = NetworkLog(**sample_network_log_data)
        db_session.add(network_log)
        db_session.commit()
        
        # Verify record was created
        assert network_log.id is not None
        assert network_log.created_at is not None
        
        # Verify record can be retrieved
        retrieved_log = db_session.query(NetworkLog).filter_by(id=network_log.id).first()
        assert retrieved_log is not None
        assert retrieved_log.protocol == sample_network_log_data["protocol"]
        assert str(retrieved_log.src_ip) == sample_network_log_data["src_ip"]
        assert retrieved_log.src_port == sample_network_log_data["src_port"]
    
    def test_create_alert(self, db_session, sample_alert_data):
        """Test creating alert records."""
        # Create alert
        alert = Alert(**sample_alert_data)
        db_session.add(alert)
        db_session.commit()
        
        # Verify record was created
        assert alert.id is not None
        assert alert.created_at is not None
        
        # Verify record can be retrieved
        retrieved_alert = db_session.query(Alert).filter_by(id=alert.id).first()
        assert retrieved_alert is not None
        assert retrieved_alert.title == sample_alert_data["title"]
        assert retrieved_alert.alert_type == sample_alert_data["alert_type"]
        assert retrieved_alert.severity == AlertSeverity.MEDIUM
        assert retrieved_alert.status == AlertStatus.OPEN
    
    def test_update_alert_status(self, db_session, sample_alert_data):
        """Test updating alert status."""
        # Create alert
        alert = Alert(**sample_alert_data)
        db_session.add(alert)
        db_session.commit()
        
        # Update status
        alert.status = AlertStatus.RESOLVED
        alert.resolved_at = datetime.utcnow()
        alert.resolution = "Test resolution"
        db_session.commit()
        
        # Verify update
        retrieved_alert = db_session.query(Alert).filter_by(id=alert.id).first()
        assert retrieved_alert.status == AlertStatus.RESOLVED
        assert retrieved_alert.resolved_at is not None
        assert retrieved_alert.resolution == "Test resolution"
    
    def test_query_network_logs_by_ip(self, db_session, sample_network_log_data):
        """Test querying network logs by IP address."""
        # Create multiple network logs
        log1_data = sample_network_log_data.copy()
        log1_data["src_ip"] = "192.168.1.100"
        log1_data["dst_ip"] = "10.0.0.1"
        
        log2_data = sample_network_log_data.copy()
        log2_data["src_ip"] = "192.168.1.101"
        log2_data["dst_ip"] = "10.0.0.2"
        
        log3_data = sample_network_log_data.copy()
        log3_data["src_ip"] = "192.168.1.100"  # Same as log1
        log3_data["dst_ip"] = "10.0.0.3"
        
        logs = [NetworkLog(**data) for data in [log1_data, log2_data, log3_data]]
        db_session.add_all(logs)
        db_session.commit()
        
        # Query by source IP
        logs_by_src = db_session.query(NetworkLog).filter_by(src_ip="192.168.1.100").all()
        assert len(logs_by_src) == 2
        
        # Query by destination IP
        logs_by_dst = db_session.query(NetworkLog).filter_by(dst_ip="10.0.0.1").all()
        assert len(logs_by_dst) == 1
    
    def test_query_alerts_by_severity(self, db_session):
        """Test querying alerts by severity level."""
        # Create alerts with different severities
        alert_data = {
            "title": "Test Alert",
            "description": "Test description",
            "alert_type": "test"
        }
        
        high_alert = Alert(**alert_data, severity=AlertSeverity.HIGH)
        medium_alert = Alert(**alert_data, severity=AlertSeverity.MEDIUM)
        low_alert = Alert(**alert_data, severity=AlertSeverity.LOW)
        
        db_session.add_all([high_alert, medium_alert, low_alert])
        db_session.commit()
        
        # Query by severity
        high_alerts = db_session.query(Alert).filter_by(severity=AlertSeverity.HIGH).all()
        assert len(high_alerts) == 1
        
        medium_alerts = db_session.query(Alert).filter_by(severity=AlertSeverity.MEDIUM).all()
        assert len(medium_alerts) == 1
    
    def test_delete_operations(self, db_session, sample_alert_data):
        """Test delete operations."""
        # Create alert
        alert = Alert(**sample_alert_data)
        db_session.add(alert)
        db_session.commit()
        alert_id = alert.id
        
        # Verify alert exists
        assert db_session.query(Alert).filter_by(id=alert_id).first() is not None
        
        # Delete alert
        db_session.delete(alert)
        db_session.commit()
        
        # Verify alert is deleted
        assert db_session.query(Alert).filter_by(id=alert_id).first() is None
    
    def test_transaction_rollback(self, db_session, sample_alert_data):
        """Test transaction rollback functionality."""
        initial_count = db_session.query(Alert).count()
        
        try:
            # Create alert
            alert = Alert(**sample_alert_data)
            db_session.add(alert)
            db_session.flush()  # Flush to get ID but don't commit
            
            # Verify alert is in session
            assert alert.id is not None
            
            # Force an error to trigger rollback
            raise Exception("Intentional error for testing rollback")
            
        except Exception:
            db_session.rollback()
        
        # Verify no new records were committed
        final_count = db_session.query(Alert).count()
        assert final_count == initial_count
    
    def test_bulk_operations(self, db_session):
        """Test bulk insert and update operations."""
        # Bulk insert network logs
        logs_data = []
        for i in range(10):
            log_data = {
                "protocol": "TCP",
                "src_ip": f"192.168.1.{100 + i}",
                "src_port": 12345 + i,
                "dst_ip": "10.0.0.1",
                "dst_port": 80,
                "packet_size": 1024 + i,
                "flow_id": f"flow-{i}"
            }
            logs_data.append(NetworkLog(**log_data))
        
        db_session.add_all(logs_data)
        db_session.commit()
        
        # Verify all records were created
        count = db_session.query(NetworkLog).filter(
            NetworkLog.src_ip.like("192.168.1.1%")
        ).count()
        assert count == 10
        
        # Bulk update
        db_session.query(NetworkLog).filter(
            NetworkLog.src_ip.like("192.168.1.1%")
        ).update({"is_malicious": True})
        db_session.commit()
        
        # Verify updates
        malicious_count = db_session.query(NetworkLog).filter(
            NetworkLog.is_malicious == True,
            NetworkLog.src_ip.like("192.168.1.1%")
        ).count()
        assert malicious_count == 10


@pytest.mark.integration
@pytest.mark.database
class TestDatabaseErrorHandling:
    """Test database error handling and recovery scenarios."""
    
    def test_invalid_query_handling(self, db_session):
        """Test handling of invalid SQL queries."""
        with pytest.raises(SQLAlchemyError):
            db_session.execute(text("SELECT * FROM non_existent_table"))
    
    def test_constraint_violation_handling(self, db_session):
        """Test handling of database constraint violations."""
        # This test would depend on specific constraints in your models
        # For now, we'll test a basic scenario
        
        # Try to insert invalid data that would violate constraints
        with pytest.raises(Exception):  # Could be IntegrityError or ValidationError
            invalid_alert = Alert(
                title="",  # Empty title might violate constraints
                severity="invalid_severity"  # Invalid enum value
            )
            db_session.add(invalid_alert)
            db_session.commit()
    
    async def test_connection_recovery(self):
        """Test database connection recovery after failure."""
        # This is a basic test - in a real scenario you might simulate
        # network failures or database restarts
        
        # Test that we can recover from connection issues
        try:
            async with get_db_session() as session:
                await session.execute(text("SELECT 1"))
        except Exception as e:
            pytest.fail(f"Database connection recovery failed: {e}")
    
    def test_session_cleanup_on_error(self, db_session):
        """Test that database sessions are properly cleaned up on errors."""
        initial_count = db_session.query(Alert).count()
        
        try:
            # Start a transaction
            alert = Alert(
                title="Test Alert",
                description="Test",
                alert_type="test"
            )
            db_session.add(alert)
            db_session.flush()
            
            # Simulate an error
            raise Exception("Simulated error")
            
        except Exception:
            # Session should be properly rolled back
            db_session.rollback()
        
        # Verify no partial data was committed
        final_count = db_session.query(Alert).count()
        assert final_count == initial_count