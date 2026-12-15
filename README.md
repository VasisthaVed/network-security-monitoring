# Network Security Monitoring and Threat Detection System

An open-source Network Security Monitoring (NSM) and Threat Detection System that monitors network traffic, detects anomalies, identifies potential threats, and provides real-time alerts through an intuitive dashboard.

## 🚀 Features

- Real-time Network Traffic Analysis
- Anomaly Detection using Machine Learning
- Threat Intelligence Integration
- Interactive Web Dashboard
- Alert Management System
- Threat Simulation Engine
- Reporting and Analytics

## 🛠 Technology Stack

- **Backend**: Python 3.8+ (FastAPI)
- **Frontend**: React.js with D3.js (Node.js 16+)
- **Database**: PostgreSQL, Redis
- **Machine Learning**: scikit-learn, TensorFlow
- **Network Monitoring**: Scapy, Suricata
- **Message Queue**: RabbitMQ
- **Containerization**: Docker & Docker Compose

## 🚀 Quick Start

### Prerequisites

- Python 3.8+ ([Download Python](https://www.python.org/downloads/))
- Node.js 16+ ([Download Node.js](https://nodejs.org/))
- PostgreSQL 12+ ([Download PostgreSQL](https://www.postgresql.org/download/))
- Redis 6+ ([Download Redis](https://redis.io/download))
- Docker (Optional) ([Download Docker](https://www.docker.com/products/docker-desktop))

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/network-security-monitoring.git
   cd network-security-monitoring
   ```

2. **Set up the backend**
   ```bash
   # Navigate to backend directory
   cd backend
   
   # Create and activate virtual environment
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   # source venv/bin/activate
   
   # Install dependencies
   pip install -r requirements.txt
   ```

3. **Set up the frontend**
   ```bash
   # Navigate to frontend directory
   cd ../frontend
   
   # Install dependencies
   npm install
   ```

4. **Configure environment variables**
   ```bash
   # Copy environment configuration files
   cp .env.example .env
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```
   
   **⚠️ Important**: Update the configuration files with your specific settings:
   - Change all default passwords and secret keys
   - Set database connection details
   - Configure service URLs and ports
   
   **Validate your configuration**:
   ```bash
   # Using Python (cross-platform)
   python scripts/validate_config.py
   
   # Using PowerShell (Windows)
   .\scripts\validate_config.ps1
   ```
   
   📖 **See [CONFIGURATION.md](CONFIGURATION.md) for detailed configuration guide**

### Running the Application

#### Development Mode

1. **Start the backend**
   ```bash
   cd backend
   uvicorn app.main:app --reload
   ```

2. **Start the frontend** (in a new terminal)
   ```bash
   cd frontend
   npm start
   ```

#### Using Docker (Recommended)

```bash
docker-compose -f docker-compose.dev.yml up --build
```

### Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📚 Documentation

For detailed documentation, please refer to our [Documentation](Documentation.md).

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) for details.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Getting Started

### Prerequisites

- Docker and Docker Compose
- Python 3.9+
- Node.js 16+

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/network-security-monitor.git
   cd network-security-monitor
   ```

2. Start the services:
   ```bash
   docker-compose up -d
   ```

3. Access the dashboard at `http://localhost:3000`

## Project Structure

```
network-security-monitor/
├── backend/           # Backend services
├── frontend/          # React frontend
├── simulator/         # Threat simulation tools
├── data/              # Data storage
├── config/            # Configuration files
├── scripts/           # Utility scripts
├── tests/             # Test suites
└── docs/              # Documentation
```

## License

MIT License

## Contributing

Contributions are welcome! Please read our contributing guidelines before submitting pull requests.
