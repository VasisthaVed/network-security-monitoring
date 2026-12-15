"""
Threat detection service using ML models for network security analysis.
"""

import os
import pickle
import joblib
import logging
import hashlib

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from pathlib import Path

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    from sklearn.model_selection import train_test_split
    SKLEARN_AVAILABLE = True
except ImportError as e:
    logging.error(f"Scikit-learn not available: {e}")
    SKLEARN_AVAILABLE = False

try:
    import tensorflow as tf
    TF_AVAILABLE = True
except ImportError as e:
    logging.error(f"TensorFlow not available: {e}")
    TF_AVAILABLE = False

from .packet_capture import PacketInfo
from ..models.network_log import NetworkLog
from ..models.alert import Alert, AlertSeverity, AlertStatus
from ..db.session import get_db, get_db_context
from ..utils.config import settings
from ..core.logging import get_logger

logger = get_logger(__name__)

@dataclass
class ThreatDetectionResult:
    """Result of threat detection analysis."""
    is_threat: bool
    threat_score: float  # 0.0 to 1.0
    threat_type: Optional[str]
    confidence: float  # 0.0 to 1.0
    details: Dict[str, Any]
    timestamp: datetime

@dataclass
class ModelInfo:
    """Information about a loaded ML model."""
    name: str
    model_type: str  # 'sklearn', 'tensorflow', 'custom'
    version: str
    loaded_at: datetime
    model_path: str
    is_loaded: bool
    error_message: Optional[str] = None

class FeatureExtractor:
    """Extract features from network packets for ML analysis."""
    
    @staticmethod
    def extract_packet_features(packet_info: PacketInfo) -> Dict[str, float]:
        """Extract numerical features from packet information."""
        features = {}
        
        # Basic packet features
        features['packet_size'] = float(packet_info.packet_size)
        features['src_port'] = float(packet_info.src_port or 0)
        features['dst_port'] = float(packet_info.dst_port or 0)
        features['ttl'] = float(packet_info.ttl or 0)
        
        # Protocol encoding
        protocol_map = {'TCP': 1.0, 'UDP': 2.0, 'ICMP': 3.0, 'IP': 4.0}
        features['protocol'] = protocol_map.get(packet_info.protocol, 0.0)
        
        # Port analysis
        features['is_well_known_port'] = 1.0 if (packet_info.dst_port and packet_info.dst_port < 1024) else 0.0
        features['is_ephemeral_port'] = 1.0 if (packet_info.src_port and packet_info.src_port > 32768) else 0.0
        
        # Time-based features
        hour = packet_info.timestamp.hour
        features['hour_of_day'] = float(hour)
        features['is_business_hours'] = 1.0 if 9 <= hour <= 17 else 0.0
        features['is_weekend'] = 1.0 if packet_info.timestamp.weekday() >= 5 else 0.0
        
        # HTTP features
        features['has_http'] = 1.0 if packet_info.http_method else 0.0
        if packet_info.http_method:
            method_map = {'GET': 1.0, 'POST': 2.0, 'PUT': 3.0, 'DELETE': 4.0}
            features['http_method'] = method_map.get(packet_info.http_method, 0.0)
        else:
            features['http_method'] = 0.0
        
        # DNS features
        features['has_dns'] = 1.0 if packet_info.dns_query else 0.0
        
        return features
    
    @staticmethod
    def extract_flow_features(network_logs: List[NetworkLog]) -> Dict[str, float]:
        """Extract features from a flow of network packets."""
        if not network_logs:
            return {}
        
        features = {}
        
        # Flow statistics
        features['flow_packet_count'] = float(len(network_logs))
        features['flow_total_bytes'] = float(sum(log.packet_size or 0 for log in network_logs))
        features['flow_avg_packet_size'] = features['flow_total_bytes'] / features['flow_packet_count']
        
        # Time-based flow features
        timestamps = [log.timestamp for log in network_logs if log.timestamp]
        if len(timestamps) > 1:
            duration = (max(timestamps) - min(timestamps)).total_seconds()
            features['flow_duration'] = float(duration)
            features['flow_packets_per_second'] = features['flow_packet_count'] / max(duration, 1.0)
        else:
            features['flow_duration'] = 0.0
            features['flow_packets_per_second'] = 0.0
        
        # Protocol distribution
        protocols = [log.protocol for log in network_logs if log.protocol]
        unique_protocols = len(set(protocols))
        features['flow_protocol_diversity'] = float(unique_protocols)
        
        # Port analysis
        dst_ports = [log.dst_port for log in network_logs if log.dst_port]
        unique_dst_ports = len(set(dst_ports))
        features['flow_dst_port_diversity'] = float(unique_dst_ports)
        
        return features

class AnomalyDetector:
    """Anomaly detection using Isolation Forest."""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.is_trained = False
        self.feature_names = []
        
    def train(self, training_data: List[Dict[str, float]], contamination: float = 0.1):
        """Train the anomaly detection model."""
        if not SKLEARN_AVAILABLE:
            raise RuntimeError("Scikit-learn not available for anomaly detection")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(training_data)
            self.feature_names = list(df.columns)
            
            # Scale features
            self.scaler = StandardScaler()
            scaled_data = self.scaler.fit_transform(df)
            
            # Train Isolation Forest
            self.model = IsolationForest(
                contamination=contamination,
                random_state=42,
                n_estimators=100
            )
            self.model.fit(scaled_data)
            
            self.is_trained = True
            logger.info(f"Anomaly detector trained with {len(training_data)} samples")
            
        except Exception as e:
            logger.error(f"Error training anomaly detector: {e}")
            raise
    
    def predict(self, features: Dict[str, float]) -> Tuple[bool, float]:
        """Predict if features represent an anomaly."""
        if not self.is_trained:
            logger.warning("AnomalyDetector predict called but model is not trained. Defaulting to False.")
            return False, 0.0
        
        try:
            # Ensure all required features are present
            feature_vector = []
            for name in self.feature_names:
                feature_vector.append(features.get(name, 0.0))
            
            # Scale features
            scaled_features = self.scaler.transform([feature_vector])
            
            # Predict
            prediction = self.model.predict(scaled_features)[0]
            anomaly_score = self.model.decision_function(scaled_features)[0]
            
            # Convert to probability (0 to 1)
            # Isolation Forest returns negative scores for anomalies
            threat_score = max(0.0, min(1.0, (0.5 - float(anomaly_score)) / 1.0))
            
            is_anomaly = bool(prediction == -1)
            
            return is_anomaly, threat_score
            
        except Exception as e:
            logger.critical(f"AnomalyDetector ML prediction failure: {e}", exc_info=True)
            # Explicitly log failure to prevent silent masking
            return False, 0.0

class ThreatClassifier:
    """Classify threats into specific categories."""
    
    def __init__(self):
        self.port_scan_detector = PortScanDetector()
        self.ddos_detector = DDoSDetector()
        self.malware_detector = MalwareDetector()
    
    def classify_threat(self, packet_info: PacketInfo, 
                       flow_data: List[NetworkLog]) -> Optional[str]:
        """Classify the type of threat based on packet and flow data."""
        
        # Check for port scanning
        if self.port_scan_detector.detect(packet_info, flow_data):
            return "port_scan"
        
        # Check for DDoS
        if self.ddos_detector.detect(packet_info, flow_data):
            return "ddos"
        
        # Check for malware communication
        if self.malware_detector.detect(packet_info, flow_data):
            return "malware"
        
        return "anomaly"  # Generic anomaly if no specific type detected

class PortScanDetector:
    """Detect port scanning activities."""
    
    def detect(self, packet_info: PacketInfo, flow_data: List[NetworkLog]) -> bool:
        """Detect if the traffic pattern indicates port scanning."""
        if not flow_data:
            return False
        
        from datetime import timedelta
        time_window = packet_info.timestamp - timedelta(seconds=60)
        
        # Look for multiple destination ports from same source within 60s
        src_ip = packet_info.src_ip
        dst_ports = set()
        
        for log in flow_data:
            if log.src_ip == src_ip and log.dst_port and log.timestamp >= time_window:
                dst_ports.add(log.dst_port)
        
        # If more than 10 different ports accessed in last 60s, likely port scan
        return len(dst_ports) > 10

class DDoSDetector:
    """Detect DDoS attack patterns."""
    
    def detect(self, packet_info: PacketInfo, flow_data: List[NetworkLog]) -> bool:
        """Detect if the traffic pattern indicates DDoS."""
        if not flow_data:
            return False
        
        from datetime import timedelta
        time_window = packet_info.timestamp - timedelta(seconds=60)
        
        # Look for high packet rate to same destination within 60s
        dst_ip = packet_info.dst_ip
        packet_count = sum(1 for log in flow_data if log.dst_ip == dst_ip and log.timestamp >= time_window)
        
        # Simple threshold-based detection
        return packet_count > 100  # More than 100 packets to same destination in 60s

class MalwareDetector:
    """Detect malware communication patterns."""
    
    def detect(self, packet_info: PacketInfo, flow_data: List[NetworkLog]) -> bool:
        """Detect if the traffic pattern indicates malware communication."""
        
        # Check for suspicious ports
        suspicious_ports = {6667, 6668, 6669, 1337, 31337, 4444, 5555}
        
        if packet_info.dst_port in suspicious_ports:
            return True
        
        # Check for suspicious HTTP patterns
        if packet_info.http_uri:
            suspicious_patterns = ['/shell', '/cmd', '/backdoor', '/bot']
            for pattern in suspicious_patterns:
                if pattern in packet_info.http_uri.lower():
                    return True
        
        return False

class ThreatDetectionService:
    """Main threat detection service."""
    
    def __init__(self):
        self.anomaly_detector = AnomalyDetector()
        self.threat_classifier = ThreatClassifier()
        self.feature_extractor = FeatureExtractor()
        self.models: Dict[str, ModelInfo] = {}
        
        # Model paths
        self.model_dir = Path("models")
        self.model_dir.mkdir(exist_ok=True)
        
        # Initialize with default models
        self._initialize_default_models()
    
    def _initialize_default_models(self):
        """Initialize default threat detection models."""
        try:
            # Generate synthetic training data for anomaly detector
            training_data = self._generate_training_data()
            if training_data:
                self.anomaly_detector.train(training_data)
                
                self.models["anomaly_detector"] = ModelInfo(
                    name="anomaly_detector",
                    model_type="sklearn",
                    version="1.0",
                    loaded_at=datetime.utcnow(),
                    model_path="built-in",
                    is_loaded=True
                )
                
                logger.info("Default anomaly detection model initialized")
            
        except Exception as e:
            logger.error(f"Error initializing default models: {e}")
    
    def _generate_training_data(self) -> List[Dict[str, float]]:
        """Generate synthetic training data for model initialization."""
        training_data = []
        
        # Generate normal traffic patterns
        for _ in range(1000):
            features = {
                'packet_size': float(np.random.normal(500, 200)),
                'src_port': int(np.random.randint(32768, 65535)),
                'dst_port': float(np.random.choice([80, 443, 22, 25, 53])),
                'ttl': int(np.random.randint(50, 128)),
                'protocol': float(np.random.choice([1.0, 2.0])),  # TCP, UDP
                'is_well_known_port': 1.0,
                'is_ephemeral_port': 1.0,
                'hour_of_day': int(np.random.randint(0, 24)),
                'is_business_hours': float(np.random.choice([0.0, 1.0])),
                'is_weekend': float(np.random.choice([0.0, 1.0])),
                'has_http': float(np.random.choice([0.0, 1.0])),
                'http_method': float(np.random.choice([0.0, 1.0, 2.0])),
                'has_dns': float(np.random.choice([0.0, 1.0]))
            }
            training_data.append(features)
        
        return training_data
    
    def analyze_packet(self, packet_info: PacketInfo) -> ThreatDetectionResult:
        """Analyze a single packet for threats."""
        try:
            # Extract features
            features = self.feature_extractor.extract_packet_features(packet_info)
            
            # Get flow data for context
            flow_data = self._get_flow_data(packet_info.flow_id)
            
            # Anomaly detection
            is_anomaly, anomaly_score = self.anomaly_detector.predict(features)
            
            # Threat classification
            threat_type = None
            if is_anomaly:
                threat_type = self.threat_classifier.classify_threat(packet_info, flow_data)
            
            # Calculate overall threat score
            threat_score = anomaly_score
            
            # Determine if this is a threat
            is_threat = is_anomaly and threat_score > 0.5
            
            # Calculate confidence
            confidence = min(1.0, threat_score + 0.2) if is_threat else max(0.0, 1.0 - threat_score)
            
            result = ThreatDetectionResult(
                is_threat=bool(is_threat),
                threat_score=float(threat_score),
                threat_type=threat_type,
                confidence=float(confidence),
                details={
                    'features': features,
                    'anomaly_score': float(anomaly_score),
                    'flow_packet_count': len(flow_data)
                },
                timestamp=datetime.utcnow()
            )
            
            # Generate alert if threat detected
            if is_threat:
                self._generate_alert(packet_info, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error analyzing packet for threats: {e}")
            return ThreatDetectionResult(
                is_threat=False,
                threat_score=0.0,
                threat_type=None,
                confidence=0.0,
                details={'error': str(e)},
                timestamp=datetime.utcnow()
            )
    
    def _get_flow_data(self, flow_id: str, limit: int = 100) -> List[NetworkLog]:
        """Get recent flow data for context."""
        try:
            with get_db_context() as db:
                # Get recent logs for this flow
                logs = db.query(NetworkLog).filter(
                    NetworkLog.flow_id == flow_id
                ).order_by(NetworkLog.timestamp.desc()).limit(limit).all()
                
                return logs
                
        except Exception as e:
            logger.error(f"Error getting flow data: {e}")
            return []
    
    def _generate_alert(self, packet_info: PacketInfo, 
                       detection_result: ThreatDetectionResult):
        """Generate security alert for detected threat."""
        try:
            with get_db_context() as db:
                # Determine severity based on threat score
                if detection_result.threat_score >= 0.8:
                    severity = AlertSeverity.CRITICAL
                elif detection_result.threat_score >= 0.6:
                    severity = AlertSeverity.HIGH
                elif detection_result.threat_score >= 0.4:
                    severity = AlertSeverity.MEDIUM
                else:
                    severity = AlertSeverity.LOW
                
                # Create alert
                alert = Alert(
                    title=f"Threat Detected: {detection_result.threat_type or 'Unknown'}",
                    description=f"Suspicious network activity detected from {packet_info.src_ip} "
                               f"to {packet_info.dst_ip}:{packet_info.dst_port}",
                    alert_type=detection_result.threat_type or "anomaly",
                    severity=severity,
                    status=AlertStatus.OPEN,
                    source_ip=packet_info.src_ip,
                    destination_ip=packet_info.dst_ip,
                    confidence=int(detection_result.confidence * 100),
                    metadata={
                        'threat_score': detection_result.threat_score,
                        'packet_info': {
                            'protocol': packet_info.protocol,
                            'src_port': packet_info.src_port,
                            'dst_port': packet_info.dst_port,
                            'packet_size': packet_info.packet_size
                        },
                        'detection_details': detection_result.details
                    }
                )
                
                db.add(alert)
                db.commit()
                
                logger.info(f"Generated alert for threat: {detection_result.threat_type} "
                           f"(score: {detection_result.threat_score:.2f})")
                
        except Exception as e:
            logger.error(f"Error generating alert: {e}")
    
    def load_model(self, model_path: str, model_name: str, expected_sha256: Optional[str] = None) -> bool:
        """Load a custom ML model from file securely."""
        try:
            base_dir = Path(settings.ML_MODELS_DIR).resolve()
            target_path = (base_dir / model_path).resolve()
            
            # Prevent Directory Traversal
            if not target_path.is_relative_to(base_dir):
                logger.error(f"Security violation: Path traversal attempt detected: {model_path}")
                raise PermissionError("Path traversal is not allowed.")
                
            if not target_path.exists() or not target_path.is_file():
                raise FileNotFoundError(f"Model file not found: {target_path}")
                
            # Verify cryptographic integrity if hash is provided
            if expected_sha256:
                sha256_hash = hashlib.sha256()
                with open(target_path, "rb") as f:
                    for byte_block in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(byte_block)
                if sha256_hash.hexdigest() != expected_sha256:
                    logger.error(f"Security violation: Model file integrity verification failed for {model_name}!")
                    raise ValueError("Model file hash mismatch.")

            # Determine model type based on file extension
            model_path_str = str(target_path)
            if model_path_str.endswith('.pkl') or model_path_str.endswith('.joblib'):
                model_type = "sklearn"
                model = joblib.load(model_path_str)
            elif model_path_str.endswith('.h5') or model_path_str.endswith('.tf'):
                if not TF_AVAILABLE:
                    raise RuntimeError("TensorFlow not available")
                model_type = "tensorflow"
                model = tf.keras.models.load_model(model_path_str)
            else:
                raise ValueError(f"Unsupported model format: {model_path_str}")
            
            # Store model info
            self.models[model_name] = ModelInfo(
                name=model_name,
                model_type=model_type,
                version="custom",
                loaded_at=datetime.utcnow(),
                model_path=model_path,
                is_loaded=True
            )
            
            logger.info(f"Loaded custom model securely: {model_name} from {target_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {e}")
            self.models[model_name] = ModelInfo(
                name=model_name,
                model_type="unknown",
                version="custom",
                loaded_at=datetime.utcnow(),
                model_path=model_path,
                is_loaded=False,
                error_message=str(e)
            )
            return False
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get status of all loaded models."""
        return {
            "models": {
                name: {
                    "name": info.name,
                    "model_type": info.model_type,
                    "version": info.version,
                    "loaded_at": info.loaded_at.isoformat(),
                    "model_path": info.model_path,
                    "is_loaded": info.is_loaded,
                    "error_message": info.error_message
                }
                for name, info in self.models.items()
            },
            "sklearn_available": SKLEARN_AVAILABLE,
            "tensorflow_available": TF_AVAILABLE,
            "anomaly_detector_trained": self.anomaly_detector.is_trained
        }

# Global service instance
_threat_detection_service = None

def get_threat_detection_service() -> ThreatDetectionService:
    """Get global threat detection service instance."""
    global _threat_detection_service
    if _threat_detection_service is None:
        _threat_detection_service = ThreatDetectionService()
    return _threat_detection_service