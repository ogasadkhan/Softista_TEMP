#!/bin/bash
# Setup script for Linux/Mac

echo "======================================"
echo "GitHub Crawler - Local Setup"
echo "======================================"
echo ""

# Check if Python is installed
echo "Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    echo "✓ Found: $PYTHON_VERSION"
else
    echo "✗ Python not found. Please install Python 3.11+"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ -d "venv" ]; then
    echo "✓ Virtual environment already exists"
else
    python3 -m venv venv
    if [ $? -eq 0 ]; then
        echo "✓ Virtual environment created"
    else
        echo "✗ Failed to create virtual environment"
        exit 1
    fi
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"

# Upgrade pip
echo ""
echo "Upgrading pip..."
python -m pip install --upgrade pip --quiet
echo "✓ Pip upgraded"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt --quiet
if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed"
else
    echo "✗ Failed to install dependencies"
    exit 1
fi

# Create .env file if it doesn't exist
echo ""
echo "Setting up environment configuration..."
if [ -f ".env" ]; then
    echo "✓ .env file already exists"
else
    cp .env.example .env
    echo "✓ Created .env file from template"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your GITHUB_TOKEN"
    echo "   Get a token from: https://github.com/settings/tokens"
fi

# Check PostgreSQL
echo ""
echo "Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    PG_VERSION=$(psql --version)
    echo "✓ Found: $PG_VERSION"
    echo ""
    echo "Next steps:"
    echo "  1. Make sure PostgreSQL is running"
    echo "  2. Create database: psql -U postgres -c 'CREATE DATABASE github_crawler;'"
    echo "  3. Edit .env and add your GITHUB_TOKEN"
    echo "  4. Run: python setup_postgres.py"
    echo "  5. Run: python crawl_stars.py"
else
    echo "✗ PostgreSQL not found"
    echo ""
    echo "Please install PostgreSQL:"
    echo "  Ubuntu/Debian: sudo apt-get install postgresql"
    echo "  macOS: brew install postgresql"
    echo ""
    echo "Or use Docker:"
    echo "  docker run -d --name postgres -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:15"
fi

echo ""
echo "======================================"
echo "Setup complete!"
echo "======================================"
echo ""
echo "To activate the virtual environment later, run:"
echo "  source venv/bin/activate"
