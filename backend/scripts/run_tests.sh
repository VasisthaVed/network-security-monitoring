#!/bin/bash

# Exit on error
set -e

# Set environment variables
export PYTHONPATH=$PYTHONPATH:$(pwd)

# Check if we're running in a Docker container
if [ -f /.dockerenv ]; then
    echo "Running inside Docker container..."
    # Wait for PostgreSQL to be ready
    echo "Waiting for PostgreSQL to start..."
    while ! nc -z $POSTGRES_SERVER 5432; do
        sleep 0.5
    done
    echo "PostgreSQL is ready!"
    
    # Run tests
    echo "Running tests..."
    pytest -v --cov=app --cov-report=term-missing
else
    # Run locally without Docker
    echo "Running locally..."
    
    # Activate virtual environment if exists
    if [ -d "venv" ]; then
        echo "Activating virtual environment..."
        source venv/bin/activate  # On Windows: .\venv\Scripts\activate
    fi
    
    # Install test dependencies
    echo "Installing test dependencies..."
    pip install -r requirements-test.txt
    
    # Run tests
    echo "Running tests..."
    pytest -v --cov=app --cov-report=term-missing
fi
