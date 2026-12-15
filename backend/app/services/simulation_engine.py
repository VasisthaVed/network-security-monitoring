import asyncio
import random
import time
from typing import Dict, Any, Optional
from datetime import datetime
import socket
import struct
import threading

class SimulationEngine:
    def __init__(self):
        self._running = False
        self._current_simulation = None
        self._stop_event = asyncio.Event()
        self._stats = {
            'packets_sent': 0,
            'start_time': None,
            'end_time': None,
            'last_error': None
        }
    
    def is_running(self) -> bool:
        """Check if a simulation is currently running"""
        return self._running
    
    @property
    def current_simulation(self) -> Optional[Dict[str, Any]]:
        """Get current simulation details"""
        return self._current_simulation
    
    def get_stats(self) -> Dict[str, Any]:
        """Get simulation statistics"""
        return self._stats.copy()
    
    async def run_simulation(
        self,
        sim_type: str,
        target_ip: str,
        duration: int,
        intensity: int = 1,
        options: Optional[Dict[str, Any]] = None
    ) -> None:
        """Run a network simulation"""
        if self._running:
            raise RuntimeError("Simulation already running")
        
        self._running = True
        self._stop_event.clear()
        self._current_simulation = {
            'type': sim_type,
            'target': target_ip,
            'start_time': datetime.utcnow(),
            'intensity': intensity,
            'options': options or {}
        }
        
        self._stats = {
            'packets_sent': 0,
            'start_time': time.time(),
            'end_time': None,
            'last_error': None
        }
        
        try:
            # Run the simulation directly using async methods on the event loop
            await self._run_simulation(
                sim_type,
                target_ip,
                duration,
                intensity,
                options or {}
            )
        except Exception as e:
            self._stats['last_error'] = str(e)
            raise
        finally:
            self._running = False
            self._stats['end_time'] = time.time()
            
    async def _wait_stop_event(self, timeout: float) -> bool:
        """Wait for stop event or timeout, returning True if event was set"""
        if self._stop_event.is_set():
            return True
        try:
            await asyncio.wait_for(self._stop_event.wait(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False
    
    async def _run_simulation(
        self,
        sim_type: str,
        target_ip: str,
        duration: int,
        intensity: int,
        options: Dict[str, Any]
    ) -> None:
        """Run simulation with async helpers"""
        end_time = time.time() + duration
        
        try:
            if sim_type == 'port_scan':
                await self._simulate_port_scan(target_ip, intensity, end_time)
            elif sim_type == 'ddos':
                await self._simulate_ddos(target_ip, intensity, end_time, options)
            elif sim_type == 'malware':
                await self._simulate_malware(target_ip, intensity, end_time, options)
            elif sim_type == 'normal':
                await self._simulate_normal_traffic(target_ip, intensity, end_time)
            else:
                raise ValueError(f"Unknown simulation type: {sim_type}")
        except Exception as e:
            self._stats['last_error'] = str(e)
        finally:
            self._running = False
    
    async def _simulate_port_scan(self, target_ip: str, intensity: int, end_time: float) -> None:
        """Simulate a port scan"""
        ports = list(range(1, 1025))  # Common ports
        random.shuffle(ports)
        
        while time.time() < end_time and not self._stop_event.is_set():
            for port in ports[:intensity * 10]:  # Scan more ports with higher intensity
                if time.time() >= end_time or self._stop_event.is_set():
                    break
                    
                try:
                    # SIMULATION ONLY - Do not make real network connections
                    # Just count the packet to simulate the traffic load
                    self._stats['packets_sent'] += 1
                except Exception as e:
                    self._stats['last_error'] = str(e)
                
                if await self._wait_stop_event(0.1 / intensity):
                    break
    
    async def _simulate_ddos(self, target_ip: str, intensity: int, end_time: float, options: Dict[str, Any]) -> None:
        """Simulate a DDoS attack"""
        target_port = options.get('port', 80)
        packet = self._create_ddos_packet(target_ip, target_port)
        
        while time.time() < end_time and not self._stop_event.is_set():
            try:
                # In a real simulation, you'd actually send packets
                # For now, we'll just count them
                self._stats['packets_sent'] += intensity * 10
                if await self._wait_stop_event(0.01 / intensity):
                    break
            except Exception as e:
                self._stats['last_error'] = str(e)
    
    async def _simulate_malware(self, target_ip: str, intensity: int, end_time: float, options: Dict[str, Any]) -> None:
        """Simulate malware behavior"""
        # Simulate various malicious activities
        activities = [
            self._simulate_data_exfiltration,
            self._simulate_command_control,
            self._simulate_lateral_movement
        ]
        
        while time.time() < end_time and not self._stop_event.is_set():
            try:
                # Randomly select and run a malicious activity
                activity = random.choice(activities)
                await activity(target_ip, intensity, options)
                self._stats['packets_sent'] += 1
                if await self._wait_stop_event(1.0 / intensity):
                    break
            except Exception as e:
                self._stats['last_error'] = str(e)
    
    async def _simulate_normal_traffic(self, target_ip: str, intensity: int, end_time: float) -> None:
        """Simulate normal network traffic"""
        protocols = ['http', 'https', 'dns', 'ssh', 'rdp', 'smtp']
        
        while time.time() < end_time and not self._stop_event.is_set():
            try:
                protocol = random.choice(protocols)
                # Simulate normal traffic patterns
                self._stats['packets_sent'] += 1
                if await self._wait_stop_event(max(0.1, random.random() / intensity)):
                    break
            except Exception as e:
                self._stats['last_error'] = str(e)
    
    def stop_simulation(self) -> None:
        """Stop the current simulation"""
        self._stop_event.set()
    
    def _create_ddos_packet(self, target_ip: str, target_port: int) -> bytes:
        """Create a simple UDP packet for DDoS simulation"""
        # This is a placeholder - in a real implementation, you'd create actual packets
        return f"DDOS_PACKET:{target_ip}:{target_port}".encode()
    
    async def _simulate_data_exfiltration(self, target_ip: str, intensity: int, options: Dict[str, Any]) -> None:
        """Simulate data exfiltration"""
        # Simulate sending stolen data
        data_size = random.randint(100, 1000) * intensity
        await asyncio.sleep(0.01)
    
    async def _simulate_command_control(self, target_ip: str, intensity: int, options: Dict[str, Any]) -> None:
        """Simulate command and control communication"""
        # Simulate receiving commands from C2 server
        commands = ['idle', 'collect_info', 'download_payload', 'execute_command']
        command = random.choice(commands)
        await asyncio.sleep(0.01)
    
    async def _simulate_lateral_movement(self, target_ip: str, intensity: int, options: Dict[str, Any]) -> None:
        """Simulate lateral movement in the network"""
        # Simulate scanning and connecting to other hosts
        await asyncio.sleep(0.02)
