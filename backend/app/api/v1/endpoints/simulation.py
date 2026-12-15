from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
import asyncio
from ....services.simulation_engine import SimulationEngine
from ....core.auth import get_current_admin_user

router = APIRouter()
sim_engine = SimulationEngine()

class SimulationConfig(BaseModel):
    simulation_type: str  # "port_scan", "ddos", "malware", "normal"
    target_ip: str
    duration: int  # in seconds
    intensity: int = 1  # 1-10
    options: Optional[Dict[str, Any]] = None

@router.post("/start")
async def start_simulation(
    config: SimulationConfig,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_admin_user)
):
    """Start a network simulation"""
    if sim_engine.is_running():
        raise HTTPException(status_code=400, detail="Simulation already running")
    
    background_tasks.add_task(
        sim_engine.run_simulation,
        config.simulation_type,
        config.target_ip,
        config.duration,
        config.intensity,
        config.options or {}
    )
    
    return {"status": "started", "simulation_type": config.simulation_type}

@router.post("/stop")
async def stop_simulation(current_user: dict = Depends(get_current_admin_user)):
    """Stop the current simulation"""
    if not sim_engine.is_running():
        raise HTTPException(status_code=400, detail="No active simulation")
    
    sim_engine.stop_simulation()
    return {"status": "stopped"}

@router.get("/status")
async def get_simulation_status(current_user: dict = Depends(get_current_admin_user)):
    """Get current simulation status"""
    return {
        "is_running": sim_engine.is_running(),
        "current_simulation": sim_engine.current_simulation,
        "stats": sim_engine.get_stats()
    }
