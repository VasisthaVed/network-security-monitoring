from fastapi import APIRouter, HTTPException, Depends
from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_
from ....db.session import get_db
from ....models.network_log import NetworkLog

router = APIRouter()

@router.get("/")
async def get_threats(
    skip: int = 0,
    limit: int = 100,
    threat_type: str = None,
    min_severity: float = 0.7,
    db: Session = Depends(get_db)
):
    """Get detected threats with filtering options"""
    query = db.query(NetworkLog).filter(NetworkLog.is_malicious == True)
    
    if threat_type:
        query = query.filter(NetworkLog.threat_type == threat_type)
    
    query = query.filter(NetworkLog.threat_score >= min_severity)
    
    return query.offset(skip).limit(limit).all()

@router.get("/stats")
async def get_threat_stats(db: Session = Depends(get_db)):
    """Get threat statistics using database-side aggregation to prevent memory exhaustion"""
    # 1. Total threats count
    total_threats = db.query(func.count(NetworkLog.id)).filter(NetworkLog.is_malicious == True).scalar()
    
    # 2. Aggregation by threat type
    type_counts = db.query(
        NetworkLog.threat_type, 
        func.count(NetworkLog.id)
    ).filter(NetworkLog.is_malicious == True).group_by(NetworkLog.threat_type).all()
    
    # 3. Aggregation by severity buckets using SQL CASE statements
    severity_counts = db.query(
        func.count(case((NetworkLog.threat_score >= 0.9, 1))),  # Critical
        func.count(case((and_(NetworkLog.threat_score >= 0.7, NetworkLog.threat_score < 0.9), 1))),  # High
        func.count(case((and_(NetworkLog.threat_score >= 0.3, NetworkLog.threat_score < 0.7), 1))),  # Medium
        func.count(case((NetworkLog.threat_score < 0.3, 1)))   # Low
    ).filter(NetworkLog.is_malicious == True).first()
    
    return {
        "total_threats": total_threats or 0,
        "by_type": {t_type: count for t_type, count in type_counts if t_type},
        "by_severity": {
            "critical": severity_counts[0] or 0,
            "high": severity_counts[1] or 0,
            "medium": severity_counts[2] or 0,
            "low": severity_counts[3] or 0
        },
        "timeline": []
    }
