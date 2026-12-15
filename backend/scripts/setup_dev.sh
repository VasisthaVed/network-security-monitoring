#!/bin/bash

# Exit on error
set -e

echo "Setting up development environment..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install development dependencies
echo "Installing development dependencies..."
pip install -r requirements.txt
pip install -r requirements-test.txt

# Install pre-commit hooks
echo "Installing pre-commit hooks..."
pre-commit install

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cp .env.example .env
    
    # Generate a random secret key
    SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
    sed -i '' -e "s/SECRET_KEY=.*/SECRET_KEY=$SECRET_KEY/" .env
    
    echo "Please update the .env file with your configuration."
fi

# Initialize git if not already a repository
if [ ! -d ".git" ]; then
    echo "Initializing git repository..."
    git init
    
    # Add pre-commit hook
    echo "Adding pre-commit hook..."
    cat > .git/hooks/pre-commit << 'EOL'
#!/bin/bash

# Run linters
black .
isort .
flake8 .
mypy .

# Run tests
pytest
EOL
    
    chmod +x .git/hooks/pre-commit
    
    # Create initial commit
    git add .
    git commit -m "Initial commit"
    
    echo "Git repository initialized with pre-commit hook."
fi

echo "Development environment setup complete!"
echo "To activate the virtual environment, run: source venv/bin/activate"  # On Windows: .\venv\Scripts\activate
