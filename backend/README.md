# Network Security Monitor - Backend

This is the robust backend service for the Network Security Monitoring and Threat Detection System, built with FastAPI, Scapy, and Machine Learning models.

## 🚀 Key Features

- **Real-time Packet Capture & DPI**: Continuous network traffic sniffing with Scapy and automatic payload truncation.
- **Machine Learning Threat Detection**: Isolation Forest anomaly detection and custom TensorFlow/Scikit-learn model ingestion with SHA256 integrity verification and path traversal prevention.
- **Secure Real-time Telemetry**: Authenticated WebSocket streaming for live traffic, security alerts, and system health status.
- **Robust Database Management**: Synchronous and asynchronous database connection pool context managers with automated log pruning for retention management.
    - **Thread-safe Concurrency**: Mutex locking around packet buffers with automatic retry/restore upon transient storage failures.

## 🔒 Recent Security & Stability Hardening

- **Authentication**: JWT-based API authorization applied across core administrative boundaries (simulation, network, settings, logging).
- **Concurrency & Reliability**: Mutex locks around real-time packet counters and strict OOM bounds-checking on database connection failures.
- **Dynamic Configuration**: Resilient `.env` loading via Pydantic V2, ignoring extra fields and preventing startup crashes.
- **Detection Enhancements**: Sliding 60-second time windows for DDoS and Port Scan ML triggers, eliminating long-term session false positives.
- **Weaponization Prevention**: Sandbox constraints on simulation engines to strictly prevent active, unintended network port-scanning.

## 🛠 Prerequisites

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- RabbitMQ 3.8+
- Docker & Docker Compose (optional)

## 🚀 Quick Start & Installation

### 1. Repository Setup
```bash
git clone https://github.com/yourusername/network-security-monitor.git
cd network-security-monitor/backend
```

### 2. Virtual Environment & Dependencies
```bash
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy the example environment file and adjust the parameters as needed:
```bash
cp .env.example .env
```

#### Key Environment Variables:
- `DEBUG` / `ENVIRONMENT`: Set to `False` / `production` in production environments.
- `POSTGRES_SERVER`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`: PostgreSQL connection credentials.
- `REDIS_HOST`, `REDIS_PORT`: Redis pub/sub configuration.
- `RABBITMQ_URL`: Message queue connection URI.
- `SECRET_KEY`: Cryptographic key for JWT authentication and WebSocket session verification.
- `MODELS_DIR`: Directory path for securely storing ML models (default: `models`).
- `ENABLE_FULL_DPI`: Boolean flag to enable full packet payload inspection (default: `False`, truncates to 256 bytes).

### 4. Database Initialization & Migrations
```bash
docker-compose up -d postgres redis
alembic upgrade head
```

### 5. Running the Application
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
The API documentation is accessible at `http://localhost:8000/api/docs`.

## 📦 Architectural Structure

```
backend/
├── app/
│   ├── api/v1/endpoints/     # REST and WebSocket API routes
│   ├── core/                 # Core security, logging, and WebSocket managers
│   ├── db/                   # Database session management and context managers
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic validation schemas
│   ├── services/             # Core business logic (Monitoring, Threat Detection, Packet Capture)
│   └── utils/                # Configuration and helper utilities
├── tests/                    # Automated test suites
├── alembic/                  # Database migration revisions
├── docker-compose.yml        # Multi-container orchestration
└── requirements.txt          # Python package dependencies
```

## 🐳 Docker Deployment

To build and run the entire stack via Docker Compose:
```bash
docker-compose up -d --build
docker-compose exec backend alembic upgrade head
```

## 🧪 Testing

Execute the test suite using pytest:
```bash
pytest
pytest --cov=app tests/
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

