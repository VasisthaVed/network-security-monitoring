"""
Test script for threat detection functionality.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any

from .threat_detection import get_threat_detection_service, ThreatDetectionService
from .packet_capture import PacketInfo
from ..core.logging import get_logger

logger = get_logger(__name__)

def create_test_packet(src_ip: str = "192.168.1.100", 
                      dst_ip: str = "10.0.0.1", 
                      dst_port: int = 80,
                      protocol: str = "TCP",
                      packet_size: int = 1500) -> PacketInfo:
    """Create a test packet for threat detection testing."""
    return PacketInfo(
        timestamp=datetime.utcnow(),
        protocol=protocol,
        src_ip=src_ip,
        src_port=32768,
        dst_ip=dst_ip,
        dst_port=dst_port,
        packet_size=packet_size,
        flags="S",
        ttl=64,
        raw_data=b"test_packet_data",
        flow_id=f"{protocol}:{src_ip}:32768:{dst_ip}:{dst_port}"
    )

def test_normal_traffic():
    """Test threat detection with normal traffic patterns."""
    logger.info("Testing normal traffic patterns...")
    
    threat_service = get_threat_detection_service()
    
    # Test normal HTTP traffic
    normal_packet = create_test_packet(
        src_ip="192.168.1.100",
        dst_ip="93.184.216.34",  # example.com
        dst_port=80,
        protocol="TCP",
        packet_size=500
    )
    
    result = threat_service.analyze_packet(normal_packet)
    
    logger.info(f"Normal traffic analysis result:")
    logger.info(f"  Is threat: {result.is_threat}")
    logger.info(f"  Threat score: {result.threat_score:.3f}")
    logger.info(f"  Threat type: {result.threat_type}")
    logger.info(f"  Confidence: {result.confidence:.3f}")
    
    return result

def test_suspicious_traffic():
    """Test threat detection with suspicious traffic patterns."""
    logger.info("Testing suspicious traffic patterns...")
    
    threat_service = get_threat_detection_service()
    
    # Test suspicious port (commonly used by malware)
    suspicious_packet = create_test_packet(
        src_ip="192.168.1.100",
        dst_ip="185.220.101.1",  # Suspicious IP
        dst_port=6667,  # IRC port often used by botnets
        protocol="TCP",
        packet_size=1500
    )
    
    result = threat_service.analyze_packet(suspicious_packet)
    
    logger.info(f"Suspicious traffic analysis result:")
    logger.info(f"  Is threat: {result.is_threat}")
    logger.info(f"  Threat score: {result.threat_score:.3f}")
    logger.info(f"  Threat type: {result.threat_type}")
    logger.info(f"  Confidence: {result.confidence:.3f}")
    
    return result

def test_port_scan_pattern():
    """Test detection of port scanning patterns."""
    logger.info("Testing port scan detection...")
    
    threat_service = get_threat_detection_service()
    
    # Simulate port scan by creating packets to multiple ports
    src_ip = "192.168.1.100"
    dst_ip = "10.0.0.1"
    
    results = []
    for port in range(20, 30):  # Scan ports 20-29
        packet = create_test_packet(
            src_ip=src_ip,
            dst_ip=dst_ip,
            dst_port=port,
            protocol="TCP",
            packet_size=60  # Small SYN packets typical of port scans
        )
        
        result = threat_service.analyze_packet(packet)
        results.append(result)
    
    # Check if any were detected as port scans
    port_scan_detected = any(r.threat_type == "port_scan" for r in results)
    
    logger.info(f"Port scan detection result:")
    logger.info(f"  Port scan detected: {port_scan_detected}")
    logger.info(f"  Total packets analyzed: {len(results)}")
    logger.info(f"  Threats detected: {sum(1 for r in results if r.is_threat)}")
    
    return results

def test_model_status():
    """Test threat detection model status."""
    logger.info("Testing model status...")
    
    threat_service = get_threat_detection_service()
    status = threat_service.get_model_status()
    
    logger.info(f"Model status:")
    logger.info(f"  Sklearn available: {status['sklearn_available']}")
    logger.info(f"  TensorFlow available: {status['tensorflow_available']}")
    logger.info(f"  Anomaly detector trained: {status['anomaly_detector_trained']}")
    logger.info(f"  Loaded models: {list(status['models'].keys())}")
    
    return status

def run_all_tests() -> Dict[str, Any]:
    """Run all threat detection tests."""
    logger.info("Starting threat detection tests...")
    
    results = {}
    
    try:
        # Test model status
        results['model_status'] = test_model_status()
        
        # Test normal traffic
        results['normal_traffic'] = test_normal_traffic()
        
        # Test suspicious traffic
        results['suspicious_traffic'] = test_suspicious_traffic()
        
        # Test port scan detection
        results['port_scan_test'] = test_port_scan_pattern()
        
        logger.info("All threat detection tests completed successfully")
        
    except Exception as e:
        logger.error(f"Error running threat detection tests: {e}")
        results['error'] = str(e)
    
    return results

if __name__ == "__main__":
    # Configure logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Run tests
    test_results = run_all_tests()
    
    print("\n" + "="*50)
    print("THREAT DETECTION TEST SUMMARY")
    print("="*50)
    
    if 'error' in test_results:
        print(f"Tests failed with error: {test_results['error']}")
    else:
        print("All tests completed successfully!")
        
        if 'model_status' in test_results:
            status = test_results['model_status']
            print(f"Models loaded: {len(status['models'])}")
            print(f"Anomaly detector ready: {status['anomaly_detector_trained']}")
        
        if 'normal_traffic' in test_results:
            normal = test_results['normal_traffic']
            print(f"Normal traffic threat score: {normal.threat_score:.3f}")
        
        if 'suspicious_traffic' in test_results:
            suspicious = test_results['suspicious_traffic']
            print(f"Suspicious traffic threat score: {suspicious.threat_score:.3f}")
            print(f"Suspicious traffic detected as: {suspicious.threat_type}")