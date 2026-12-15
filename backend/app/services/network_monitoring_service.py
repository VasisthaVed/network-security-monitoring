"""
Network monitoring service that integrates packet capture with database storage and validation.
"""

import asyncio
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc

from .packet_capture import get_packet_capture, PacketInfo, SCAPY_AVAILABLE
from .threat_detection import get_threat_detection_service, ThreatDetectionService
from ..models.network_log import NetworkLog
from ..db.session import get_db, get_db_context
from ..core.logging import get_logger

logger = get_logger(__name__)

class NetworkMonitoringService:
    """Service for network monitoring with database integration."""
    
    def __init__(self):
        self.packet_capture = get_packet_capture()
        self.threat_detection = get_threat_detection_service()
        self.is_monitoring = False
        self.packet_buffer: List[tuple[PacketInfo, Any]] = []
        self.buffer_lock = threading.Lock()
        self.buffer_size = 100
        self.flush_interval = 10  # seconds
        self.last_flush = datetime.utcnow()
        
        # Statistics
        self.total_packets_processed = 0
        self.total_packets_stored = 0
        self.total_threats_detected = 0
        self.processing_errors = 0
        
        # Register packet callback
        self.packet_capture.add_packet_callback(self._handle_packet)
    
    def _handle_packet(self, packet_info: PacketInfo):
        """Handle captured packet by adding to buffer and analyzing for threats."""
        try:
            # Analyze packet for threats
            threat_result = self.threat_detection.analyze_packet(packet_info)
            if threat_result.is_threat:
                self.total_threats_detected += 1
                logger.warning(f"Threat detected: {threat_result.threat_type} "
                             f"(score: {threat_result.threat_score:.2f})")
            
            with self.buffer_lock:
                self.packet_buffer.append((packet_info, threat_result))
                self.total_packets_processed += 1
                
                # Enforce hard buffer limit (e.g. 2x normal size) to prevent memory exhaustion
                if len(self.packet_buffer) > self.buffer_size * 2:
                    self.packet_buffer.pop(0)
                
                # Flush buffer if it's full or enough time has passed
                now = datetime.utcnow()
                should_flush = (len(self.packet_buffer) >= self.buffer_size or 
                                (now - self.last_flush).total_seconds() >= self.flush_interval)

            if should_flush:
                self._flush_buffer()
                
        except Exception as e:
            self.processing_errors += 1
            logger.error(f"Error handling packet: {e}")
    
    def _flush_buffer(self):
        """Flush packet buffer to database."""
        with self.buffer_lock:
            if not self.packet_buffer:
                return
            packets_to_flush = list(self.packet_buffer)
            self.packet_buffer.clear()
            self.last_flush = datetime.utcnow()
        
        try:
            # Convert packets to database models
            network_logs = []
            for packet_info, threat_result in packets_to_flush:
                try:
                    network_log = self._packet_to_network_log(packet_info, threat_result)
                    if network_log:
                        network_logs.append(network_log)
                except Exception as e:
                    logger.error(f"Error converting packet to network log: {e}")
                    self.processing_errors += 1
            
            # Bulk insert
            if network_logs:
                with get_db_context() as db:
                    db.bulk_save_objects(network_logs)
                    db.commit()
                    self.total_packets_stored += len(network_logs)
                    logger.debug(f"Stored {len(network_logs)} network logs to database")
            
        except Exception as e:
            logger.error(f"Error flushing packet buffer: {e}")
            self.processing_errors += 1
            # Restore packets to buffer so they are not lost
            with self.buffer_lock:
                self.packet_buffer = packets_to_flush + self.packet_buffer
                # Enforce hard limit even when restoring
                if len(self.packet_buffer) > self.buffer_size * 2:
                    self.packet_buffer = self.packet_buffer[-self.buffer_size * 2:]
    
    def _packet_to_network_log(self, packet_info: PacketInfo, threat_result: Any) -> Optional[NetworkLog]:
        """Convert PacketInfo to NetworkLog model with pre-computed threat analysis."""
        try:
            # Validate required fields
            if not packet_info.src_ip or not packet_info.dst_ip:
                return None
            
            # Create flow information
            flow_bytes = packet_info.packet_size
            flow_packets = 1
            
            network_log = NetworkLog(
                timestamp=packet_info.timestamp,
                protocol=packet_info.protocol,
                src_ip=packet_info.src_ip,
                src_port=packet_info.src_port,
                dst_ip=packet_info.dst_ip,
                dst_port=packet_info.dst_port,
                packet_size=packet_info.packet_size,
                flags=packet_info.flags,
                ttl=packet_info.ttl,
                flow_id=packet_info.flow_id,
                flow_bytes=flow_bytes,
                flow_packets=flow_packets,
                http_method=packet_info.http_method,
                http_host=packet_info.http_host,
                http_uri=packet_info.http_uri,
                dns_query=packet_info.dns_query,
                dns_response=packet_info.dns_response,
                is_malicious=threat_result.is_threat,
                threat_score=threat_result.threat_score,
                threat_type=threat_result.threat_type
            )
            
            return network_log
            
        except Exception as e:
            logger.error(f"Error creating NetworkLog from PacketInfo: {e}")
            return None
    
    def start_monitoring(self, interface: Optional[str] = None, 
                        capture_filter: Optional[str] = None) -> Dict[str, Any]:
        """Start network monitoring."""
        if not SCAPY_AVAILABLE:
            raise RuntimeError("Scapy not available - cannot start network monitoring")
        
        if self.is_monitoring:
            return {"status": "already_running", "message": "Network monitoring is already running"}
        
        try:
            # Set capture filter if provided
            if capture_filter:
                self.packet_capture.set_capture_filter(capture_filter)
            
            # Start packet capture
            self.packet_capture.start_capture(interface=interface)
            self.is_monitoring = True
            
            # Reset statistics
            self.total_packets_processed = 0
            self.total_packets_stored = 0
            self.total_threats_detected = 0
            self.processing_errors = 0
            
            logger.info("Network monitoring started successfully")
            
            return {
                "status": "started",
                "message": "Network monitoring started successfully",
                "interface": interface,
                "capture_filter": capture_filter,
                "active_interfaces": len(self.packet_capture.get_active_interfaces())
            }
            
        except Exception as e:
            logger.error(f"Error starting network monitoring: {e}")
            self.is_monitoring = False
            raise
    
    def stop_monitoring(self) -> Dict[str, Any]:
        """Stop network monitoring."""
        if not self.is_monitoring:
            return {"status": "not_running", "message": "Network monitoring is not running"}
        
        try:
            # Stop packet capture
            self.packet_capture.stop_capture()
            
            # Flush remaining packets
            self._flush_buffer()
            
            self.is_monitoring = False
            
            stats = self.get_monitoring_statistics()
            logger.info(f"Network monitoring stopped. Statistics: {stats}")
            
            return {
                "status": "stopped",
                "message": "Network monitoring stopped successfully",
                "statistics": stats
            }
            
        except Exception as e:
            logger.error(f"Error stopping network monitoring: {e}")
            self.is_monitoring = False
            raise
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """Get current monitoring status."""
        capture_stats = self.packet_capture.get_statistics()
        
        return {
            "is_monitoring": self.is_monitoring,
            "scapy_available": SCAPY_AVAILABLE,
            "capture_statistics": capture_stats,
            "processing_statistics": {
                "total_packets_processed": self.total_packets_processed,
                "total_packets_stored": self.total_packets_stored,
                "total_threats_detected": self.total_threats_detected,
                "processing_errors": self.processing_errors,
                "buffer_size": len(self.packet_buffer),
                "buffer_capacity": self.buffer_size
            },
            "interfaces": [
                {
                    "name": iface.name,
                    "ip_address": iface.ip_address,
                    "mac_address": iface.mac_address,
                    "is_active": iface.is_active
                }
                for iface in self.packet_capture.interfaces.values()
            ]
        }
    
    def get_monitoring_statistics(self) -> Dict[str, Any]:
        """Get detailed monitoring statistics."""
        capture_stats = self.packet_capture.get_statistics()
        
        return {
            "capture": capture_stats,
            "processing": {
                "total_packets_processed": self.total_packets_processed,
                "total_packets_stored": self.total_packets_stored,
                "total_threats_detected": self.total_threats_detected,
                "processing_errors": self.processing_errors,
                "success_rate": (
                    (self.total_packets_stored / self.total_packets_processed * 100)
                    if self.total_packets_processed > 0 else 0
                ),
                "threat_detection_rate": (
                    (self.total_threats_detected / self.total_packets_processed * 100)
                    if self.total_packets_processed > 0 else 0
                ),
                "buffer_size": len(self.packet_buffer),
                "buffer_utilization": (
                    len(self.packet_buffer) / self.buffer_size * 100
                    if self.buffer_size > 0 else 0
                )
            }
        }
    
    def get_recent_network_logs(self, limit: int = 100, 
                               minutes: int = 60) -> List[Dict[str, Any]]:
        """Get recent network logs from database."""
        try:
            with get_db_context() as db:
                # Calculate time threshold
                time_threshold = datetime.utcnow() - timedelta(minutes=minutes)
                
                # Query recent logs
                logs = db.query(NetworkLog).filter(
                    NetworkLog.timestamp >= time_threshold
                ).order_by(desc(NetworkLog.timestamp)).limit(limit).all()
                
                # Convert to dictionaries
                result = []
                for log in logs:
                    result.append({
                        "id": str(log.id),
                        "timestamp": log.timestamp.isoformat(),
                        "protocol": log.protocol,
                        "src_ip": str(log.src_ip),
                        "src_port": log.src_port,
                        "dst_ip": str(log.dst_ip),
                        "dst_port": log.dst_port,
                        "packet_size": log.packet_size,
                        "flow_id": log.flow_id,
                        "is_malicious": log.is_malicious,
                        "threat_score": log.threat_score,
                        "threat_type": log.threat_type
                    })
                
                return result
                
        except Exception as e:
            logger.error(f"Error getting recent network logs: {e}")
            return []
    
    def validate_network_interface(self, interface_name: str) -> Dict[str, Any]:
        """Validate a specific network interface."""
        if interface_name not in self.packet_capture.interfaces:
            return {
                "valid": False,
                "error": f"Interface '{interface_name}' not found",
                "available_interfaces": list(self.packet_capture.interfaces.keys())
            }
        
        interface = self.packet_capture.interfaces[interface_name]
        
        return {
            "valid": interface.is_active,
            "name": interface.name,
            "ip_address": interface.ip_address,
            "mac_address": interface.mac_address,
            "is_active": interface.is_active,
            "error": None if interface.is_active else "Interface is not active"
        }

# Global service instance
_network_monitoring_service = None

def get_network_monitoring_service() -> NetworkMonitoringService:
    """Get global network monitoring service instance."""
    global _network_monitoring_service
    if _network_monitoring_service is None:
        _network_monitoring_service = NetworkMonitoringService()
    return _network_monitoring_service