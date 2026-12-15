"""
Network packet capture service using Scapy for real-time network monitoring.
"""

import asyncio
import logging
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

try:
    from scapy.all import (
        sniff, get_if_list, get_if_addr, get_if_hwaddr,
        IP, TCP, UDP, ICMP, ARP, DNS, Raw
    )
    SCAPY_AVAILABLE = True
except ImportError as e:
    logging.error(f"Scapy not available: {e}")
    SCAPY_AVAILABLE = False

from ..core.logging import get_logger
from ..models.network_log import NetworkLog
from ..db.session import get_db
from ..utils.config import settings

logger = get_logger(__name__)

@dataclass
class PacketInfo:
    """Structured packet information for processing."""
    timestamp: datetime
    protocol: str
    src_ip: str
    src_port: Optional[int]
    dst_ip: str
    dst_port: Optional[int]
    packet_size: int
    flags: Optional[str]
    ttl: Optional[int]
    raw_data: bytes
    flow_id: str
    
    # Protocol-specific fields
    http_method: Optional[str] = None
    http_host: Optional[str] = None
    http_uri: Optional[str] = None
    dns_query: Optional[str] = None
    dns_response: Optional[str] = None

class NetworkInterface:
    """Network interface information and management."""
    
    def __init__(self, name: str):
        self.name = name
        self.ip_address = None
        self.mac_address = None
        self.is_active = False
        self._update_info()
    
    def _update_info(self):
        """Update interface information."""
        if not SCAPY_AVAILABLE:
            return
            
        try:
            self.ip_address = get_if_addr(self.name)
            self.mac_address = get_if_hwaddr(self.name)
            self.is_active = True
        except Exception as e:
            logger.warning(f"Could not get info for interface {self.name}: {e}")
            self.is_active = False
    
    def __repr__(self):
        return f"NetworkInterface({self.name}, {self.ip_address}, active={self.is_active})"

class PacketProcessor:
    """Process captured packets and extract relevant information."""
    
    def __init__(self):
        self.packet_callbacks: List[Callable[[PacketInfo], None]] = []
    
    def add_callback(self, callback: Callable[[PacketInfo], None]):
        """Add a callback function to process packets."""
        self.packet_callbacks.append(callback)
    
    def process_packet(self, packet) -> Optional[PacketInfo]:
        """Process a single packet and extract information."""
        if not SCAPY_AVAILABLE:
            return None
            
        try:
            # Basic packet info
            timestamp = datetime.utcnow()
            packet_size = len(packet)
            
            # Check if packet has IP layer
            if not packet.haslayer(IP):
                return None
            
            ip_layer = packet[IP]
            src_ip = ip_layer.src
            dst_ip = ip_layer.dst
            ttl = ip_layer.ttl
            
            # Determine protocol and extract port information
            protocol = "IP"
            src_port = None
            dst_port = None
            flags = None
            
            if packet.haslayer(TCP):
                protocol = "TCP"
                tcp_layer = packet[TCP]
                src_port = tcp_layer.sport
                dst_port = tcp_layer.dport
                flags = str(tcp_layer.flags)
            elif packet.haslayer(UDP):
                protocol = "UDP"
                udp_layer = packet[UDP]
                src_port = udp_layer.sport
                dst_port = udp_layer.dport
            elif packet.haslayer(ICMP):
                protocol = "ICMP"
            
            # Generate flow ID for connection tracking
            flow_id = self._generate_flow_id(src_ip, src_port, dst_ip, dst_port, protocol)
            
            # Extract raw data
            raw_data = bytes(packet)
            # Truncate raw payload to 256 bytes by default to prevent memory exhaustion
            if not getattr(settings, 'ENABLE_FULL_DPI', False):
                raw_data = raw_data[:256]
            
            # Create packet info
            packet_info = PacketInfo(
                timestamp=timestamp,
                protocol=protocol,
                src_ip=src_ip,
                src_port=src_port,
                dst_ip=dst_ip,
                dst_port=dst_port,
                packet_size=packet_size,
                flags=flags,
                ttl=ttl,
                raw_data=raw_data,
                flow_id=flow_id
            )
            
            # Extract protocol-specific information
            self._extract_protocol_info(packet, packet_info)
            
            # Call registered callbacks
            for callback in self.packet_callbacks:
                try:
                    callback(packet_info)
                except Exception as e:
                    logger.error(f"Error in packet callback: {e}")
            
            return packet_info
            
        except Exception as e:
            logger.error(f"Error processing packet: {e}")
            return None
    
    def _generate_flow_id(self, src_ip: str, src_port: Optional[int], 
                         dst_ip: str, dst_port: Optional[int], protocol: str) -> str:
        """Generate a unique flow ID for connection tracking."""
        # Sort IPs and ports to ensure consistent flow ID regardless of direction
        if src_ip < dst_ip:
            flow_parts = [src_ip, str(src_port or 0), dst_ip, str(dst_port or 0)]
        else:
            flow_parts = [dst_ip, str(dst_port or 0), src_ip, str(src_port or 0)]
        
        return f"{protocol}:{':'.join(flow_parts)}"
    
    def _extract_protocol_info(self, packet, packet_info: PacketInfo):
        """Extract protocol-specific information from packet."""
        try:
            # HTTP detection (basic)
            if packet.haslayer(Raw) and packet_info.protocol == "TCP":
                raw_data = packet[Raw].load
                if raw_data:
                    raw_str = raw_data.decode('utf-8', errors='ignore')
                    if raw_str.startswith(('GET ', 'POST ', 'PUT ', 'DELETE ', 'HEAD ', 'OPTIONS ')):
                        lines = raw_str.split('\r\n')
                        if lines:
                            request_line = lines[0]
                            parts = request_line.split(' ')
                            if len(parts) >= 2:
                                packet_info.http_method = parts[0]
                                packet_info.http_uri = parts[1]
                        
                        # Extract Host header
                        for line in lines[1:]:
                            if line.lower().startswith('host:'):
                                packet_info.http_host = line.split(':', 1)[1].strip()
                                break
            
            # DNS detection
            if packet.haslayer(DNS):
                dns_layer = packet[DNS]
                if dns_layer.qr == 0:  # Query
                    if dns_layer.qd:
                        packet_info.dns_query = dns_layer.qd.qname.decode('utf-8', errors='ignore')
                else:  # Response
                    if dns_layer.an:
                        packet_info.dns_response = str(dns_layer.an)
                        
        except Exception as e:
            logger.debug(f"Error extracting protocol info: {e}")

class PacketCapture:
    """Main packet capture service with error handling and validation."""
    
    def __init__(self):
        self.is_running = False
        self.capture_thread = None
        self.interfaces: Dict[str, NetworkInterface] = {}
        self.processor = PacketProcessor()
        self.capture_filter = None
        self._stats_lock = threading.Lock()
        self._packet_count = 0
        self._error_count = 0
        self.start_time = None
        
        # Initialize available interfaces
        self._discover_interfaces()

    @property
    def packet_count(self) -> int:
        with self._stats_lock:
            return self._packet_count
            
    @property
    def error_count(self) -> int:
        with self._stats_lock:
            return self._error_count
            
    def _increment_packet_count(self):
        with self._stats_lock:
            self._packet_count += 1
            
    def _increment_error_count(self):
        with self._stats_lock:
            self._error_count += 1
    
    def _discover_interfaces(self):
        """Discover and validate available network interfaces."""
        if not SCAPY_AVAILABLE:
            logger.error("Scapy not available - cannot discover interfaces")
            return
            
        try:
            interface_names = get_if_list()
            logger.info(f"Discovered {len(interface_names)} network interfaces")
            
            for name in interface_names:
                interface = NetworkInterface(name)
                self.interfaces[name] = interface
                if interface.is_active:
                    logger.info(f"Active interface: {interface}")
                else:
                    logger.debug(f"Inactive interface: {interface}")
                    
        except Exception as e:
            logger.error(f"Error discovering network interfaces: {e}")
    
    def get_active_interfaces(self) -> List[NetworkInterface]:
        """Get list of active network interfaces."""
        return [iface for iface in self.interfaces.values() if iface.is_active]
    
    def set_capture_filter(self, filter_expression: str):
        """Set BPF filter for packet capture."""
        self.capture_filter = filter_expression
        logger.info(f"Set capture filter: {filter_expression}")
    
    def add_packet_callback(self, callback: Callable[[PacketInfo], None]):
        """Add callback for processing captured packets."""
        self.processor.add_callback(callback)
    
    def start_capture(self, interface: Optional[str] = None, 
                     packet_count: int = 0, timeout: Optional[int] = None):
        """Start packet capture on specified interface."""
        if not SCAPY_AVAILABLE:
            raise RuntimeError("Scapy not available - cannot start packet capture")
        
        if self.is_running:
            logger.warning("Packet capture is already running")
            return
        
        # Select interface
        if interface is None:
            active_interfaces = self.get_active_interfaces()
            if not active_interfaces:
                raise RuntimeError("No active network interfaces found")
            interface = active_interfaces[0].name
            logger.info(f"Auto-selected interface: {interface}")
        
        if interface not in self.interfaces:
            raise ValueError(f"Interface {interface} not found")
        
        if not self.interfaces[interface].is_active:
            raise ValueError(f"Interface {interface} is not active")
        
        self.is_running = True
        self.start_time = datetime.utcnow()
        with self._stats_lock:
            self._packet_count = 0
            self._error_count = 0
        
        # Start capture in separate thread
        self.capture_thread = threading.Thread(
            target=self._capture_worker,
            args=(interface, packet_count, timeout),
            daemon=True
        )
        self.capture_thread.start()
        
        logger.info(f"Started packet capture on interface {interface}")
    
    def stop_capture(self):
        """Stop packet capture."""
        if not self.is_running:
            logger.warning("Packet capture is not running")
            return
        
        self.is_running = False
        
        if self.capture_thread and self.capture_thread.is_alive():
            self.capture_thread.join(timeout=5.0)
        
        duration = (datetime.utcnow() - self.start_time).total_seconds() if self.start_time else 0
        logger.info(f"Stopped packet capture. Captured {self.packet_count} packets "
                   f"in {duration:.2f} seconds with {self.error_count} errors")
    
    def _capture_worker(self, interface: str, packet_count: int, timeout: Optional[int]):
        """Worker thread for packet capture."""
        try:
            logger.info(f"Starting packet capture worker on {interface}")
            
            def packet_handler(packet):
                if not self.is_running:
                    return
                
                try:
                    self._increment_packet_count()
                    packet_info = self.processor.process_packet(packet)
                    
                    if packet_info:
                        logger.debug(f"Processed packet: {packet_info.protocol} "
                                   f"{packet_info.src_ip}:{packet_info.src_port} -> "
                                   f"{packet_info.dst_ip}:{packet_info.dst_port}")
                    
                except Exception as e:
                    self._increment_error_count()
                    logger.error(f"Error in packet handler: {e}")
            
            # Start sniffing
            sniff(
                iface=interface,
                prn=packet_handler,
                filter=self.capture_filter,
                count=packet_count if packet_count > 0 else 0,
                timeout=timeout,
                stop_filter=lambda x: not self.is_running
            )
            
        except Exception as e:
            logger.error(f"Error in capture worker: {e}")
            self._increment_error_count()
        finally:
            self.is_running = False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get capture statistics."""
        duration = (datetime.utcnow() - self.start_time).total_seconds() if self.start_time else 0
        
        # Actively verify thread health
        thread_alive = self.capture_thread is not None and self.capture_thread.is_alive()
        if self.is_running and not thread_alive:
            logger.warning("Packet capture thread crashed unexpectedly. Updating running state.")
            self.is_running = False
        
        return {
            'is_running': self.is_running,
            'packet_count': self.packet_count,
            'error_count': self.error_count,
            'duration_seconds': duration,
            'packets_per_second': self.packet_count / duration if duration > 0 else 0,
            'active_interfaces': len(self.get_active_interfaces()),
            'capture_filter': self.capture_filter
        }

# Global packet capture instance
_packet_capture_instance = None

def get_packet_capture() -> PacketCapture:
    """Get global packet capture instance."""
    global _packet_capture_instance
    if _packet_capture_instance is None:
        _packet_capture_instance = PacketCapture()
    return _packet_capture_instance