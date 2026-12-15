import psutil
import time
from typing import Dict, List, Any
from datetime import datetime

class NetworkMonitor:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(NetworkMonitor, cls).__new__(cls)
            cls._instance.initialize()
        return cls._instance
    
    def initialize(self):
        self.last_net_io = psutil.net_io_counters()
        self.last_time = time.time()
        self.history: List[Dict[str, Any]] = []
        self.max_history = 60  # Keep last 60 seconds of data
    
    @classmethod
    def get_traffic_stats(cls) -> Dict[str, Any]:
        """Get current network traffic statistics"""
        instance = cls()
        
        # Get current network stats
        net_io = psutil.net_io_counters()
        current_time = time.time()
        time_diff = current_time - instance.last_time
        
        # Calculate rates (bytes per second)
        bytes_sent = net_io.bytes_sent - instance.last_net_io.bytes_sent
        bytes_recv = net_io.bytes_recv - instance.last_net_io.bytes_recv
        
        sent_rate = bytes_sent / time_diff if time_diff > 0 else 0
        recv_rate = bytes_recv / time_diff if time_diff > 0 else 0
        
        # Get active connections
        connections = []
        for conn in psutil.net_connections(kind='inet'):
            if conn.status == 'ESTABLISHED':
                connections.append({
                    'local_address': f"{conn.laddr.ip}:{conn.laddr.port}",
                    'remote_address': f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else None,
                    'status': conn.status,
                    'pid': conn.pid,
                })
        
        # Update instance state
        instance.last_net_io = net_io
        instance.last_time = current_time
        
        # Add to history
        stats = {
            'timestamp': datetime.utcnow().isoformat() + "Z",
            '_recorded_time': current_time,
            'bytes_sent': net_io.bytes_sent,
            'bytes_recv': net_io.bytes_recv,
            'sent_rate': sent_rate,
            'recv_rate': recv_rate,
            'active_connections': len(connections),
            'connections': connections[:10]  # Return first 10 connections
        }
        
        instance.history.append(stats)
        if len(instance.history) > instance.max_history:
            instance.history = instance.history[-instance.max_history:]
        
        return stats
    
    @classmethod
    def get_historical_data(cls, seconds: int = 60) -> List[Dict[str, Any]]:
        """Get historical network data for the last N seconds"""
        instance = cls()
        now = time.time()
        cutoff = now - seconds
        
        # Filter history to only include data within the requested time window
        return [entry for entry in instance.history 
                if entry.get('_recorded_time', 0) >= cutoff]
