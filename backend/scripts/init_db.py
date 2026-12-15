#!/usr/bin/env python3
"""
Enhanced Database initialization script.
This script creates the database tables, runs migrations, validates schema, and populates with initial data.
"""
import sys
import os
import logging
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
import random
import string
from typing import List, Dict, Any, Optional
import subprocess
import time

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('init_db.log')
    ]
)
logger = logging.getLogger(__name__)

from sqlalchemy.orm import Session
from sqlalchemy import text, inspect
from sqlalchemy.exc import SQLAlchemyError
from alembic.config import Config
from alembic import command
from alembic.runtime.migration import MigrationContext
from alembic.operations import Operations

from app.db.session import engine, SessionLocal, wait_for_database, check_database_connectivity
from app.models import Base
from app.models.alert import Alert, AlertStatus, AlertSeverity
from app.models.network_log import NetworkLog
from app.utils.config import settings

# Import all models to ensure they are registered with SQLAlchemy
# This is necessary for create_all() to work
from app.models import *  # noqa: F401, F403

def validate_database_schema() -> bool:
    """
    Validate that the database schema matches the expected structure.
    Returns True if schema is valid, False otherwise.
    """
    logger.info("Validating database schema...")
    
    try:
        inspector = inspect(engine)
        
        # Check if required tables exist
        required_tables = ['alerts', 'network_logs']
        existing_tables = inspector.get_table_names()
        
        missing_tables = set(required_tables) - set(existing_tables)
        if missing_tables:
            logger.error(f"Missing required tables: {missing_tables}")
            return False
        
        # Validate table structures
        for table_name in required_tables:
            columns = inspector.get_columns(table_name)
            column_names = [col['name'] for col in columns]
            
            if table_name == 'alerts':
                required_columns = ['id', 'title', 'description', 'severity', 'status', 'created_at']
                missing_columns = set(required_columns) - set(column_names)
                if missing_columns:
                    logger.error(f"Table {table_name} missing columns: {missing_columns}")
                    return False
            
            elif table_name == 'network_logs':
                required_columns = ['id', 'src_ip', 'dst_ip', 'protocol', 'created_at']
                missing_columns = set(required_columns) - set(column_names)
                if missing_columns:
                    logger.error(f"Table {table_name} missing columns: {missing_columns}")
                    return False
        
        logger.info("Database schema validation passed")
        return True
        
    except Exception as e:
        logger.error(f"Schema validation failed: {e}")
        return False


def run_alembic_migrations() -> bool:
    """
    Run Alembic migrations to ensure database is up to date.
    Returns True if successful, False otherwise.
    """
    logger.info("Running Alembic migrations...")
    
    try:
        # Get the directory containing this script
        script_dir = Path(__file__).parent.parent
        alembic_cfg = Config(str(script_dir / "alembic.ini"))
        
        # Set the script location relative to the backend directory
        alembic_cfg.set_main_option("script_location", str(script_dir / "alembic"))
        
        # Check current revision
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            current_rev = context.get_current_revision()
            logger.info(f"Current database revision: {current_rev}")
        
        # Run migrations to head
        command.upgrade(alembic_cfg, "head")
        logger.info("Alembic migrations completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Alembic migration failed: {e}")
        return False


def create_initial_migration() -> bool:
    """
    Create initial Alembic migration if none exists.
    Returns True if successful, False otherwise.
    """
    logger.info("Creating initial Alembic migration...")
    
    try:
        script_dir = Path(__file__).parent.parent
        alembic_cfg = Config(str(script_dir / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(script_dir / "alembic"))
        
        # Check if any migrations exist
        versions_dir = script_dir / "alembic" / "versions"
        migration_files = list(versions_dir.glob("*.py"))
        
        if not migration_files:
            logger.info("No existing migrations found, creating initial migration...")
            command.revision(alembic_cfg, autogenerate=True, message="Initial migration")
            logger.info("Initial migration created successfully")
        else:
            logger.info(f"Found {len(migration_files)} existing migration(s)")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to create initial migration: {e}")
        return False


async def wait_for_database_async(max_wait_time: int = 60) -> bool:
    """Async wrapper for database availability check."""
    return await wait_for_database(max_wait_time)


def seed_sample_data(db: Session) -> None:
    """Create sample data for development and testing."""
    logger.info("Creating sample data...")
    
    # Create sample alerts
    sample_alerts = [
        {
            "title": "Port Scan Detected",
            "description": "Multiple connection attempts to different ports from suspicious IP",
            "alert_type": "port_scan",
            "severity": AlertSeverity.HIGH,
            "status": AlertStatus.OPEN,
            "source_ip": "192.168.1.100",
            "destination_ip": "10.0.0.1",
            "confidence": 85,
            "metadata": {"ports_scanned": [22, 80, 443, 3389], "scan_duration": "30s"}
        },
        {
            "title": "DDoS Attack Detected",
            "description": "High volume of traffic from single IP address",
            "alert_type": "ddos",
            "severity": AlertSeverity.CRITICAL,
            "status": AlertStatus.OPEN,
            "source_ip": "10.0.0.5",
            "destination_ip": "192.168.1.10",
            "confidence": 95,
            "metadata": {"packets_per_second": 10000, "attack_duration": "5m"}
        },
        {
            "title": "Malware Communication",
            "description": "Known malware signature detected in network traffic",
            "alert_type": "malware",
            "severity": AlertSeverity.HIGH,
            "status": AlertStatus.IN_PROGRESS,
            "source_ip": "172.16.0.50",
            "destination_ip": "203.0.113.1",
            "confidence": 90,
            "assigned_to": "security_team",
            "metadata": {"malware_family": "Trojan.Win32.Generic", "c2_server": "203.0.113.1"}
        }
    ]
    
    for alert_data in sample_alerts:
        existing_alert = db.query(Alert).filter(Alert.title == alert_data["title"]).first()
        if not existing_alert:
            alert = Alert(**alert_data)
            db.add(alert)
    
    # Create sample network logs
    logger.info("Creating sample network logs...")
    
    # Common ports and protocols for realistic data
    common_ports = [80, 443, 22, 21, 25, 53, 110, 143, 993, 995, 3389, 3306, 5432]
    protocols = ["TCP", "UDP", "ICMP"]
    
    for i in range(100):
        # Generate realistic IP addresses
        src_ip = f"192.168.{random.randint(1, 10)}.{random.randint(1, 254)}"
        dst_ip = f"10.0.{random.randint(0, 5)}.{random.randint(1, 254)}"
        
        # Occasionally generate external IPs
        if random.random() < 0.2:
            dst_ip = f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        
        log = NetworkLog(
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=random.randint(1024, 65535),
            dst_port=random.choice(common_ports),
            protocol=random.choice(protocols),
            packet_size=random.randint(64, 1500),
            flow_bytes=random.randint(1000, 1000000),
            flow_packets=random.randint(1, 1000),
            flow_duration=random.uniform(0.1, 300.0),
            is_malicious=random.random() < 0.05,  # 5% malicious traffic
            threat_score=random.uniform(0.0, 1.0) if random.random() < 0.1 else 0.0,
            threat_type=random.choice(["port_scan", "ddos", "malware", None]) if random.random() < 0.05 else None,
            timestamp=datetime.utcnow() - timedelta(minutes=random.randint(0, 10080))  # Up to 1 week old
        )
        db.add(log)
    
    db.commit()
    logger.info("Sample data created successfully!")


def init_db() -> None:
    """
    Enhanced database initialization with schema validation and migration support.
    """
    logger.info("Starting enhanced database initialization...")
    
    try:
        # Step 1: Wait for database to become available
        logger.info("Waiting for database to become available...")
        if not asyncio.run(wait_for_database_async(60)):
            logger.error("Database did not become available within timeout")
            sys.exit(1)
        
        # Step 2: Test basic connectivity
        if not check_database_connectivity():
            logger.error("Database connectivity check failed")
            sys.exit(1)
        
        # Step 3: Create initial migration if needed
        if not create_initial_migration():
            logger.error("Failed to create initial migration")
            sys.exit(1)
        
        # Step 4: Run Alembic migrations
        if not run_alembic_migrations():
            logger.warning("Alembic migrations failed, falling back to direct table creation")
            # Fallback: Create tables directly
            logger.info("Creating database tables directly...")
            Base.metadata.create_all(bind=engine)
            logger.info("Database tables created successfully!")
        
        # Step 5: Validate schema
        if not validate_database_schema():
            logger.error("Database schema validation failed")
            sys.exit(1)
        
        # Step 6: Seed initial data
        logger.info("Seeding initial data...")
        db = SessionLocal()
        try:
            seed_sample_data(db)
        except Exception as e:
            db.rollback()
            logger.error(f"Error seeding data: {e}", exc_info=True)
            raise
        finally:
            db.close()
        
        logger.info("Enhanced database initialization completed successfully!")
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    init_db()
