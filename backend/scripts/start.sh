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
    
    # Wait for Redis to be ready
    echo "Waiting for Redis to start..."
    while ! nc -z $REDIS_HOST $REDIS_PORT; do
        sleep 0.5
    done
    echo "Redis is ready!"
    
    # Wait for RabbitMQ to be ready
    echo "Waiting for RabbitMQ to start..."
    while ! nc -z rabbitmq 5672; do
        sleep 0.5
    done
    echo "RabbitMQ is ready!"
    
    # Run database migrations
    echo "Running database migrations..."
    alembic upgrade head
    
    # Start the application
    echo "Starting application..."
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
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
    
    # Run database migrations
    echo "Running database migrations..."
    alembic upgrade head
    
    # Start the application
    echo "Starting application..."
    uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
fi
