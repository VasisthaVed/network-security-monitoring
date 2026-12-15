from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any
from pydantic import BaseModel
import json
import os
from ....utils.config import settings
from ....core.auth import get_current_admin_user

router = APIRouter()

class SettingsUpdate(BaseModel):
    key: str
    value: Any

@router.get("/")
async def get_settings(current_user: dict = Depends(get_current_admin_user)):
    """Get all settings"""
    # Return non-sensitive settings
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
        "api_version": settings.API_V1_STR,
        "monitoring": {
            "enabled": getattr(settings, "MONITORING_ENABLED", True),
            "interval": getattr(settings, "MONITORING_INTERVAL", 60),
        }
    }

@router.put("/")
async def update_setting(setting: SettingsUpdate, current_user: dict = Depends(get_current_admin_user)):
    """Update a setting"""
    # In a real app, you'd want to validate the key and value
    # and possibly persist the changes to a database
    return {"status": "success", "updated": {setting.key: setting.value}}
