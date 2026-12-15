"""
Test runner for backend integration tests.
"""
import subprocess
import sys
import os
from pathlib import Path


def run_tests():
    """Run all integration tests with proper configuration."""
    
    # Set test environment variables
    os.environ["ENVIRONMENT"] = "test"
    os.environ["DEBUG"] = "true"
    os.environ["LOG_LEVEL"] = "DEBUG"
    
    # Get the backend directory
    backend_dir = Path(__file__).parent.parent
    
    # Change to backend directory
    os.chdir(backend_dir)
    
    # Test commands to run
    test_commands = [
        # Run database integration tests
        [
            "python", "-m", "pytest", 
            "tests/test_database_integration.py", 
            "-v", "--tb=short", "-x"
        ],
        
        # Run API integration tests
        [
            "python", "-m", "pytest", 
            "tests/test_api_integration.py", 
            "-v", "--tb=short", "-x"
        ],
        
        # Run WebSocket integration tests
        [
            "python", "-m", "pytest", 
            "tests/test_websocket_integration.py", 
            "-v", "--tb=short", "-x"
        ],
        
        # Run all integration tests together
        [
            "python", "-m", "pytest", 
            "tests/", 
            "-v", "--tb=short", 
            "-m", "integration",
            "--maxfail=5"
        ]
    ]
    
    print("Starting backend integration tests...")
    print("=" * 60)
    
    for i, cmd in enumerate(test_commands, 1):
        print(f"\nRunning test command {i}/{len(test_commands)}: {' '.join(cmd)}")
        print("-" * 40)
        
        try:
            result = subprocess.run(cmd, capture_output=False, text=True)
            
            if result.returncode != 0:
                print(f"Test command {i} failed with return code {result.returncode}")
                if i < len(test_commands):
                    print("Continuing with next test command...")
                    continue
            else:
                print(f"Test command {i} completed successfully")
                
        except Exception as e:
            print(f"Error running test command {i}: {e}")
            continue
    
    print("\n" + "=" * 60)
    print("Backend integration tests completed")


if __name__ == "__main__":
    run_tests()