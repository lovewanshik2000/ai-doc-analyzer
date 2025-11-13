#!/bin/bash
# Setup script for Document Intelligence Platform

set -e

echo "🚀 Setting up Document Intelligence Platform..."

# Check Python version
echo "📋 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.10"

if ! python3 -c "import sys; exit(0 if sys.version_info >= (3, 10) else 1)"; then
    echo "❌ Python 3.10+ required. Found: $python_version"
    exit 1
fi
echo "✅ Python version OK: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "📥 Installing Python dependencies..."
pip install -r requirements.txt

# Check system dependencies
echo "🔍 Checking system dependencies..."

if command -v tesseract &> /dev/null; then
    echo "✅ Tesseract found: $(tesseract --version | head -n1)"
else
    echo "⚠️  Tesseract not found. Install with: sudo apt-get install tesseract-ocr"
fi

if command -v pdftoppm &> /dev/null; then
    echo "✅ Poppler found"
else
    echo "⚠️  Poppler not found. Install with: sudo apt-get install poppler-utils"
fi

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created. Please edit it and add your OPENAI_API_KEY if needed."
else
    echo "✅ .env file already exists"
fi

# Create data directory
mkdir -p data
echo "✅ Data directory ready"

echo ""
echo "✨ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your OPENAI_API_KEY (if using OpenAI)"
echo "2. Run backend: ./run_backend.sh"
echo "3. Run frontend: ./run_frontend.sh (in another terminal)"
echo ""
echo "Or use Docker:"
echo "  docker-compose -f infra/docker-compose.yml up --build"
echo ""

