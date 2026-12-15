# Network Security System Remediation Plan

This document breaks down the audit recommendations into three structured phases, showing **where** and **how** to fix each issue.

---

## Phase 1: Security Hardening

### 1.1 JWT Authentication Real Implementation
*   **File**: `backend/app/core/auth.py`
*   **How to fix**: 
    Replace the current dummy validation with real decoding using `python-jose`:
    ```python
    from jose import JWTError, jwt
    from fastapi.security import OAuth2PasswordBearer
    
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
    
    async def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            user_id: str = payload.get("sub")
            role: str = payload.get("role")
            if user_id is None:
                raise credentials_exception
            return {"user_id": user_id, "role": role}
        except JWTError:
            raise credentials_exception
    ```

### 1.2 Path Traversal Vulnerability
*   **File**: `backend/app/services/threat_detection.py` (Line 485)
*   **How to fix**:
    Replace `str(target_path).startswith(str(base_dir))` with:
    ```python
    if not target_path.is_relative_to(base_dir):
        logger.error(f"Security violation: Path traversal attempt detected: {model_path}")
        raise PermissionError("Path traversal is not allowed.")
    ```

### 1.3 Anomaly Detector Silent Failure Logging
*   **File**: `backend/app/services/threat_detection.py` (Lines 205-208)
*   **How to fix**:
    Implement proper error propagation and notifications instead of returning a silent default:
    ```python
    except Exception as e:
        logger.critical(f"AnomalyDetector ML prediction failure: {e}", exc_info=True)
        # Notify admins via Sentry / Alert system
        return False, 0.0
    ```

---

## Phase 2: WebSocket & Concurrency Scaling

### 2.1 Multi-Instance WebSocket Broadcasting (Redis Pub/Sub)
*   **File**: `backend/app/core/websocket_manager.py`
*   **How to fix**:
    Update the `ConnectionManager` to publish events to a Redis channel and run a background task listening to the Redis channel to broadcast to all locally connected sockets:
    ```python
    class ConnectionManager:
        # ...
        async def publish_to_redis(self, topic: str, message: dict):
            await self.redis_client.publish(topic, json.dumps(message))
            
        async def redis_listener(self):
            pubsub = self.redis_client.pubsub()
            await pubsub.subscribe("security_alerts", "network_traffic", "system_status")
            async for message in pubsub.listen():
                if message['type'] == 'message':
                    # broadcast to local connections subscribed to this channel
                    await self._local_broadcast(message['channel'], json.loads(message['data']))
    ```

### 2.2 Async Simulation Engine (Fix Blocked Threads)
*   **File**: `backend/app/services/simulation_engine.py`
*   **How to fix**:
    Convert execution flow to native async and replace `time.sleep` with `asyncio.sleep`:
    ```python
    async def _simulate_port_scan(self, target_ip: str, intensity: int, end_time: float) -> None:
        ports = list(range(1, 1025))
        random.shuffle(ports)
        while time.time() < end_time and not self._stop_event.is_set():
            for port in ports[:intensity * 10]:
                self._stats['packets_sent'] += 1
                await asyncio.sleep(0.1 / intensity)
    ```

---

## Phase 3: DB & Lifecycle Optimizations

### 3.1 Automated Database Pruning
*   **File**: `backend/app/main.py` (App lifespan handler)
*   **How to fix**:
    Schedule `prune_old_records` to run periodically as a background task during application execution:
    ```python
    async def periodic_pruning():
        while True:
            try:
                from .db.session import prune_old_records
                await prune_old_records()
            except Exception as e:
                logger.error(f"Pruning task failed: {e}")
            await asyncio.sleep(86400) # Run once a day
            
    # Add to lifespan
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        prune_task = asyncio.create_task(periodic_pruning())
        yield
        prune_task.cancel()
    ```

### 3.2 Unified Threat Severity Constants
*   **File**: `backend/app/api/v1/endpoints/threats.py` (Line 41-46) & `backend/app/models/alert.py`
*   **How to fix**:
    Ensure the SQL query aggregation ranges match the enum thresholds programmatically rather than using hardcoded values:
    ```python
    # Define globally or dynamically map from AlertSeverity mappings
    ```
