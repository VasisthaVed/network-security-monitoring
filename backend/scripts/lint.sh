#!/bin/bash

# Exit on error
set -e

echo "Running black..."
black .

echo "Running isort..."
isort .

echo "Running flake8..."
flake8 .

echo "Running mypy..."
mypy .

echo "All checks passed!"
