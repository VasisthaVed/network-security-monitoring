from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, Text, JSON, Enum, Index
from datetime import datetime
from enum import Enum as PyEnum
from . import Base, BaseModel

class AlertSeverity(PyEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(PyEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"
    IGNORED = "ignored"

class Alert(Base, BaseModel):
    """Model for storing security alerts."""
    __tablename__ = "alerts"
    
    # Alert information
    title = Column(String(255), nullable=False)
    description = Column(Text)
    
    # Alert classification
    alert_type = Column(String(64), index=True)  # e.g., "port_scan", "ddos", "malware"
    severity = Column(Enum(AlertSeverity), index=True, default=AlertSeverity.MEDIUM)
    status = Column(Enum(AlertStatus), index=True, default=AlertStatus.OPEN)
    
    # Related entities
    source_ip = Column(String(45), index=True)  # IPv6 max length
    destination_ip = Column(String(45), index=True)
    related_logs = Column(JSON)  # Array of related log IDs
    
    # Analysis
    confidence = Column(Integer, default=50)  # 0-100%
    false_positive = Column(Boolean, default=False)
    notes = Column(Text)
    
    # Triage information
    assigned_to = Column(String(128), index=True)  # User ID or team
    resolution = Column(Text)
    resolved_at = Column(DateTime)
    
    # Additional context
    alert_metadata = Column(JSON)  # Additional context-specific data
    
    # Relationships (commented out as they require proper SQLAlchemy relationship setup)
    # events = relationship("Event", back_populates="alert")
    
    __table_args__ = (
        Index('idx_alerts_severity_status', 'severity', 'status'),
        Index('idx_alerts_source_ip', 'source_ip'),
        Index('idx_alerts_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<Alert {self.id} {self.alert_type} - {self.severity} - {self.status}>"
