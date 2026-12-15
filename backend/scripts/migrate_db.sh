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
    
    # Run migrations
    echo "Running database migrations..."
    alembic upgrade head
    
    echo "Database migrations completed successfully!"
else
    # Run locally without Docker
    echo "Running locally..."
    
    # Activate virtual environment if exists
    if [ -d "venv" ]; then
        echo "Activating virtual environment..."
        source venv/bin/activate  # On Windows: .\venv\Scripts\activate
    fi
    
    # Install dependencies
    echo "Installing dependencies..."
    pip install -r requirements.txt
    
    # Run migrations
    echo "Running database migrations..."
    alembic upgrade head
    
    echo "Database migrations completed successfully!"
fi
