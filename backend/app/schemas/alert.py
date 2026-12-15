from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

class AlertSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"
    IGNORED = "ignored"

# Shared properties
class AlertBase(BaseModel):
    title: str
    description: Optional[str] = None
    alert_type: str
    severity: AlertSeverity = AlertSeverity.MEDIUM
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    confidence: int = Field(..., ge=0, le=100)
    alert_metadata: Optional[Dict[str, Any]] = None

# Properties to receive on alert creation
class AlertCreate(AlertBase):
    pass

# Properties to receive on alert update
class AlertUpdate(BaseModel):
    status: Optional[AlertStatus] = None
    notes: Optional[str] = None
    assigned_to: Optional[str] = None
    resolution: Optional[str] = None
    resolved_at: Optional[datetime] = None
    false_positive: Optional[bool] = None

# Properties shared by models stored in DB
class AlertInDBBase(AlertBase):
    id: str
    status: AlertStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

# Properties to return to client
class Alert(AlertInDBBase):
    pass

# Properties stored in DB
class AlertInDB(AlertInDBBase):
    pass
