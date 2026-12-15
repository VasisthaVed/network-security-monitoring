#!/usr/bin/env python3
"""
Database Seeding Script
Creates initial data for development and testing environments.
"""
import sys
import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
import random
from typing import List, Dict, Any

# Add the project root to the Python path
sys.path.append(str(Path(__file__).parent.parent))

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

from sqlalchemy.orm import Session
from app.db.session import SessionLocal, check_database_connectivity
from app.models.alert import Alert, AlertStatus, AlertSeverity
from app.models.network_log import NetworkLog
from app.utils.config import settings


class DataSeeder:
    """Handles seeding of initial data for development and testing."""
    
    def __init__(self):
        self.db = SessionLocal()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.db.close()
    
    def seed_alerts(self, count: int = 20) -> None:
        """Seed sample alert data."""
        logger.info(f"Seeding {count} sample alerts...")
        
        alert_types = ["port_scan", "ddos", "malware", "brute_force", "data_exfiltration", "suspicious_traffic"]
        severities = list(AlertSeverity)
        statuses = list(AlertStatus)
        
        sample_descriptions = {
            "port_scan": "Multiple connection attempts to different ports detected",
            "ddos": "High volume of traffic from single source detected",
            "malware": "Known malware signature detected in network traffic",
            "brute_force": "Multiple failed authentication attempts detected",
            "data_exfiltration": "Unusual outbound data transfer patterns detected",
            "suspicious_traffic": "Anomalous network behavior patterns detected"
        }
        
        for i in range(count):
            alert_type = random.choice(alert_types)
            severity = random.choice(severities)
            status = random.choice(statuses)
            
            # Generate realistic IP addresses
            src_ip = f"192.168.{random.randint(1, 10)}.{random.randint(1, 254)}"
            dst_ip = f"10.0.{random.randint(0, 5)}.{random.randint(1, 254)}"
            
            # Occasionally use external IPs
            if random.random() < 0.3:
                dst_ip = f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
            
            alert = Alert(
                title=f"{alert_type.replace('_', ' ').title()} Alert #{i+1:03d}",
                description=sample_descriptions.get(alert_type, "Security alert detected"),
                alert_type=alert_type,
                severity=severity,
                status=status,
                source_ip=src_ip,
                destination_ip=dst_ip,
                confidence=random.randint(60, 100),
                false_positive=random.random() < 0.1,  # 10% false positives
                metadata={
                    "detection_method": random.choice(["signature", "anomaly", "heuristic"]),
                    "rule_id": f"RULE_{random.randint(1000, 9999)}",
                    "threat_intel": random.choice([True, False])
                }
            )
            
            # Add assignment for some alerts
            if status in [AlertStatus.IN_PROGRESS, AlertStatus.RESOLVED]:
                alert.assigned_to = random.choice(["analyst_1", "analyst_2", "security_team"])
            
            # Add resolution for resolved alerts
            if status == AlertStatus.RESOLVED:
                alert.resolution = "Alert investigated and resolved. No further action required."
                alert.resolved_at = datetime.utcnow() - timedelta(hours=random.randint(1, 48))
            
            self.db.add(alert)
        
        self.db.commit()
        logger.info(f"Successfully seeded {count} alerts")
    
    def seed_network_logs(self, count: int = 500) -> None:
        """Seed sample network log data."""
        logger.info(f"Seeding {count} sample network logs...")
        
        protocols = ["TCP", "UDP", "ICMP"]
        common_ports = [80, 443, 22, 21, 25, 53, 110, 143, 993, 995, 3389, 3306, 5432, 8080, 8443]
        threat_types = ["port_scan", "ddos", "malware", "brute_force", None]
        
        for i in range(count):
            # Generate realistic network traffic patterns
            protocol = random.choice(protocols)
            
            # Source IP (internal network)
            src_ip = f"192.168.{random.randint(1, 10)}.{random.randint(1, 254)}"
            
            # Destination IP (mix of internal and external)
            if random.random() < 0.7:  # 70% internal traffic
                dst_ip = f"10.0.{random.randint(0, 5)}.{random.randint(1, 254)}"
            else:  # 30% external traffic
                dst_ip = f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
            
            # Port selection based on protocol
            if protocol == "TCP":
                dst_port = random.choice(common_ports + [random.randint(1024, 65535)])
            elif protocol == "UDP":
                dst_port = random.choice([53, 67, 68, 123, 161, 514] + [random.randint(1024, 65535)])
            else:  # ICMP
                dst_port = None
            
            src_port = random.randint(1024, 65535) if dst_port else None
            
            # Generate realistic packet sizes
            if protocol == "TCP":
                packet_size = random.randint(64, 1500)
            elif protocol == "UDP":
                packet_size = random.randint(64, 1472)
            else:  # ICMP
                packet_size = random.randint(64, 1500)
            
            # Flow information
            flow_duration = random.uniform(0.001, 300.0)  # 1ms to 5 minutes
            flow_packets = random.randint(1, 1000)
            flow_bytes = packet_size * flow_packets + random.randint(-100, 500)
            
            # Threat detection (5% of traffic flagged as threats)
            is_malicious = random.random() < 0.05
            threat_score = random.uniform(0.7, 1.0) if is_malicious else random.uniform(0.0, 0.3)
            threat_type = random.choice(threat_types[:-1]) if is_malicious else None
            
            # HTTP-specific fields for web traffic
            http_method = None
            http_host = None
            http_uri = None
            http_user_agent = None
            
            if dst_port in [80, 443, 8080, 8443] and protocol == "TCP":
                http_method = random.choice(["GET", "POST", "PUT", "DELETE", "HEAD"])
                http_host = random.choice([
                    "www.example.com", "api.service.com", "cdn.assets.com",
                    "mail.company.com", "secure.banking.com"
                ])
                http_uri = random.choice([
                    "/", "/api/v1/users", "/login", "/dashboard", "/assets/style.css",
                    "/images/logo.png", "/api/data", "/admin/panel"
                ])
                http_user_agent = random.choice([
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
                ])
            
            # DNS-specific fields
            dns_query = None
            dns_response = None
            
            if dst_port == 53 and protocol == "UDP":
                dns_query = random.choice([
                    "www.google.com", "api.github.com", "cdn.jsdelivr.net",
                    "security.microsoft.com", "updates.ubuntu.com"
                ])
                dns_response = f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
            
            log = NetworkLog(
                timestamp=datetime.utcnow() - timedelta(minutes=random.randint(0, 10080)),  # Up to 1 week old
                protocol=protocol,
                src_ip=src_ip,
                src_port=src_port,
                dst_ip=dst_ip,
                dst_port=dst_port,
                packet_size=packet_size,
                flow_duration=flow_duration,
                flow_bytes=flow_bytes,
                flow_packets=flow_packets,
                is_malicious=is_malicious,
                threat_score=threat_score,
                threat_type=threat_type,
                http_method=http_method,
                http_host=http_host,
                http_uri=http_uri,
                http_user_agent=http_user_agent,
                dns_query=dns_query,
                dns_response=dns_response,
                geo_info={
                    "country": random.choice(["US", "CA", "GB", "DE", "FR", "JP", "AU"]),
                    "city": random.choice(["New York", "London", "Tokyo", "Sydney", "Toronto"])
                } if random.random() < 0.3 else None,
                tags=random.choice([
                    ["web_traffic"], ["dns_lookup"], ["ssh_connection"], 
                    ["database_access"], ["file_transfer"], []
                ])
            )
            
            self.db.add(log)
        
        self.db.commit()
        logger.info(f"Successfully seeded {count} network logs")
    
    def clear_existing_data(self) -> None:
        """Clear existing sample data."""
        logger.info("Clearing existing sample data...")
        
        # Delete existing records
        self.db.query(Alert).delete()
        self.db.query(NetworkLog).delete()
        self.db.commit()
        
        logger.info("Existing data cleared")
    
    def seed_all(self, alerts_count: int = 20, logs_count: int = 500, clear_first: bool = False) -> None:
        """Seed all sample data."""
        logger.info("Starting data seeding process...")
        
        if clear_first:
            self.clear_existing_data()
        
        self.seed_alerts(alerts_count)
        self.seed_network_logs(logs_count)
        
        logger.info("Data seeding completed successfully!")


def main():
    """Main function for CLI usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Database Seeding Utility")
    parser.add_argument("--alerts", type=int, default=20, help="Number of alerts to seed")
    parser.add_argument("--logs", type=int, default=500, help="Number of network logs to seed")
    parser.add_argument("--clear", action="store_true", help="Clear existing data first")
    parser.add_argument("--check-db", action="store_true", help="Check database connectivity first")
    
    args = parser.parse_args()
    
    # Check database connectivity
    if args.check_db or not check_database_connectivity():
        logger.info("Checking database connectivity...")
        if not check_database_connectivity():
            logger.error("Database is not accessible. Please check your configuration.")
            sys.exit(1)
        logger.info("Database connectivity confirmed")
    
    # Seed data
    try:
        with DataSeeder() as seeder:
            seeder.seed_all(
                alerts_count=args.alerts,
                logs_count=args.logs,
                clear_first=args.clear
            )
        
        logger.info("Seeding process completed successfully!")
        
    except Exception as e:
        logger.error(f"Seeding failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()