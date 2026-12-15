from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, Text, JSON, Float, Index
from sqlalchemy.dialects.postgresql import INET, MACADDR
from datetime import datetime
import uuid
from . import Base, BaseModel

class NetworkLog(Base, BaseModel):
    """Model for storing network traffic logs."""
    __tablename__ = "network_logs"
    
    # Basic packet information
    timestamp = Column(DateTime, index=True, default=datetime.utcnow)
    protocol = Column(String(16))  # TCP, UDP, ICMP, etc.
    
    # Source and destination
    src_ip = Column(INET, index=True)
    src_port = Column(Integer)
    src_mac = Column(MACADDR)
    
    dst_ip = Column(INET, index=True)
    dst_port = Column(Integer)
    dst_mac = Column(MACADDR)
    
    # Packet details
    packet_size = Column(Integer)  # in bytes
    flags = Column(String(32))     # TCP flags if applicable
    ttl = Column(Integer)         # Time to live
    
    # Flow information
    flow_id = Column(String(64), index=True)
    flow_duration = Column(Float)  # in seconds
    flow_bytes = Column(Integer)   # total bytes in flow
    flow_packets = Column(Integer) # total packets in flow
    
    # Protocol specific
    http_method = Column(String(16))
    http_host = Column(String(256))
    http_uri = Column(Text)
    http_user_agent = Column(Text)
    
    dns_query = Column(Text)
    dns_response = Column(Text)
    
    # Analysis results
    is_malicious = Column(Boolean, default=False, index=True)
    threat_score = Column(Float, default=0.0)  # 0.0 (benign) to 1.0 (malicious)
    threat_type = Column(String(64), index=True)  # e.g., "port_scan", "ddos", "malware"
    
    # Additional metadata
    device_info = Column(JSON)  # Device information if available
    geo_info = Column(JSON)     # Geolocation data
    tags = Column(JSON)         # Custom tags for classification
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_network_logs_timestamp', 'timestamp'),
        Index('idx_network_logs_src_dst', 'src_ip', 'dst_ip'),
        Index('idx_network_logs_protocol', 'protocol'),
        Index('idx_network_logs_threat', 'is_malicious', 'threat_score'),
    )
    
    def __repr__(self):
        return f"<NetworkLog {self.id} {self.protocol} {self.src_ip}:{self.src_port} -> {self.dst_ip}:{self.dst_port}>"
