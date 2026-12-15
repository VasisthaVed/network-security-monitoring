"""
API endpoints for security alerts management.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_, or_

from ....models.alert import Alert, AlertSeverity, AlertStatus
from ....db.session import get_db
from ....core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

@router.get("/")
async def get_alerts(
    limit: int = Query(50, ge=1, le=500, description="Maximum number of alerts to return"),
    offset: int = Query(0, ge=0, description="Number of alerts to skip"),
    severity: Optional[AlertSeverity] = Query(None, description="Filter by severity"),
    status: Optional[AlertStatus] = Query(None, description="Filter by status"),
    alert_type: Optional[str] = Query(None, description="Filter by alert type"),
    hours: int = Query(24, ge=1, le=168, description="Time window in hours"),
    db: Session = Depends(get_db)
):
    """Get security alerts with filtering options"""
    try:
        # Build query
        query = db.query(Alert)
        
        # Time filter
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        query = query.filter(Alert.created_at >= time_threshold)
        
        # Apply filters
        if severity:
            query = query.filter(Alert.severity == severity)
        
        if status:
            query = query.filter(Alert.status == status)
        
        if alert_type:
            query = query.filter(Alert.alert_type == alert_type)
        
        # Get total count for pagination
        total_count = query.count()
        
        # Apply pagination and ordering
        alerts = query.order_by(desc(Alert.created_at)).offset(offset).limit(limit).all()
        
        # Convert to response format
        alert_list = []
        for alert in alerts:
            alert_dict = {
                "id": str(alert.id),
                "title": alert.title,
                "description": alert.description,
                "alert_type": alert.alert_type,
                "severity": alert.severity.value,
                "status": alert.status.value,
                "source_ip": alert.source_ip,
                "destination_ip": alert.destination_ip,
                "confidence": alert.confidence,
                "false_positive": alert.false_positive,
                "assigned_to": alert.assigned_to,
                "created_at": alert.created_at.isoformat(),
                "updated_at": alert.updated_at.isoformat() if alert.updated_at else None,
                "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
                "metadata": alert.metadata
            }
            alert_list.append(alert_dict)
        
        return {
            "alerts": alert_list,
            "total_count": total_count,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + limit) < total_count
        }
        
    except Exception as e:
        logger.error(f"Error getting alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{alert_id}")
async def get_alert(
    alert_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific alert by ID"""
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "id": str(alert.id),
            "title": alert.title,
            "description": alert.description,
            "alert_type": alert.alert_type,
            "severity": alert.severity.value,
            "status": alert.status.value,
            "source_ip": alert.source_ip,
            "destination_ip": alert.destination_ip,
            "confidence": alert.confidence,
            "false_positive": alert.false_positive,
            "notes": alert.notes,
            "assigned_to": alert.assigned_to,
            "resolution": alert.resolution,
            "created_at": alert.created_at.isoformat(),
            "updated_at": alert.updated_at.isoformat() if alert.updated_at else None,
            "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
            "related_logs": alert.related_logs,
            "metadata": alert.metadata
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alert {alert_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{alert_id}/status")
async def update_alert_status(
    alert_id: str,
    status: AlertStatus,
    resolution: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Update alert status"""
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        # Update status
        alert.status = status
        alert.updated_at = datetime.utcnow()
        
        # Set resolved timestamp if resolving
        if status in [AlertStatus.RESOLVED, AlertStatus.FALSE_POSITIVE]:
            alert.resolved_at = datetime.utcnow()
        
        # Update optional fields
        if resolution:
            alert.resolution = resolution
        
        if notes:
            alert.notes = notes
        
        db.commit()
        
        return {
            "message": "Alert status updated successfully",
            "alert_id": alert_id,
            "new_status": status.value
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating alert status: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/{alert_id}/assign")
async def assign_alert(
    alert_id: str,
    assigned_to: str,
    db: Session = Depends(get_db)
):
    """Assign alert to a user or team"""
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert.assigned_to = assigned_to
        alert.updated_at = datetime.utcnow()
        
        # Update status to in_progress if it was open
        if alert.status == AlertStatus.OPEN:
            alert.status = AlertStatus.IN_PROGRESS
        
        db.commit()
        
        return {
            "message": "Alert assigned successfully",
            "alert_id": alert_id,
            "assigned_to": assigned_to
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error assigning alert: {e}")
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/statistics/summary")
async def get_alert_statistics(
    hours: int = Query(24, ge=1, le=168, description="Time window in hours"),
    db: Session = Depends(get_db)
):
    """Get alert statistics summary"""
    try:
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        
        # Base query for time window
        base_query = db.query(Alert).filter(Alert.created_at >= time_threshold)
        
        # Total alerts
        total_alerts = base_query.count()
        
        # Alerts by severity
        severity_stats = {}
        for severity in AlertSeverity:
            count = base_query.filter(Alert.severity == severity).count()
            severity_stats[severity.value] = count
        
        # Alerts by status
        status_stats = {}
        for status in AlertStatus:
            count = base_query.filter(Alert.status == status).count()
            status_stats[status.value] = count
        
        # Alerts by type
        type_query = db.query(Alert.alert_type, db.func.count(Alert.id)).filter(
            Alert.created_at >= time_threshold
        ).group_by(Alert.alert_type).all()
        
        type_stats = {alert_type: count for alert_type, count in type_query}
        
        # Recent activity (last hour)
        recent_threshold = datetime.utcnow() - timedelta(hours=1)
        recent_alerts = base_query.filter(Alert.created_at >= recent_threshold).count()
        
        return {
            "time_window_hours": hours,
            "total_alerts": total_alerts,
            "recent_alerts_last_hour": recent_alerts,
            "severity_distribution": severity_stats,
            "status_distribution": status_stats,
            "type_distribution": type_stats,
            "generated_at": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting alert statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/statistics/timeline")
async def get_alert_timeline(
    hours: int = Query(24, ge=1, le=168, description="Time window in hours"),
    interval_minutes: int = Query(60, ge=5, le=1440, description="Interval in minutes"),
    db: Session = Depends(get_db)
):
    """Get alert timeline data for charts"""
    try:
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        interval_delta = timedelta(minutes=interval_minutes)
        
        # Generate time buckets
        timeline_data = []
        current_time = time_threshold
        end_time = datetime.utcnow()
        
        while current_time < end_time:
            bucket_end = min(current_time + interval_delta, end_time)
            
            # Count alerts in this time bucket
            alert_count = db.query(Alert).filter(
                and_(
                    Alert.created_at >= current_time,
                    Alert.created_at < bucket_end
                )
            ).count()
            
            timeline_data.append({
                "timestamp": current_time.isoformat(),
                "alert_count": alert_count
            })
            
            current_time = bucket_end
        
        return {
            "timeline": timeline_data,
            "time_window_hours": hours,
            "interval_minutes": interval_minutes
        }
        
    except Exception as e:
        logger.error(f"Error getting alert timeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))