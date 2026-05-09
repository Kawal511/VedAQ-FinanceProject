#!/bin/bash
# Quick setup script for Unix/Linux/Mac

echo "🚀 Setting up Quantitative Trading Database..."

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker Desktop first."
    exit 1
fi

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
echo "📥 Installing Python dependencies..."
pip install -r requirements.txt

# Start Docker containers
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Wait for database
echo "⏳ Waiting for database to be ready..."
sleep 10

# Initialize schema
echo "🗄️  Initializing database schema..."
docker exec -i timescaledb psql -U postgres -d quant_db < quant_db_schema.sql

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source .venv/bin/activate"
echo "2. Ingest data: python scripts/ingest_equity_data.py"
echo "3. Calculate features: python scripts/calculate_features.py"
echo ""
echo "Database connection:"
echo "  - Host: localhost"
echo "  - Port: 5432"
echo "  - Database: quant_db"
echo "  - User: postgres"
echo "  - Password: postgres"
echo ""
echo "pgAdmin URL: http://localhost:5050"
echo "  - Email: admin@example.com"
echo "  - Password: admin_password_2026"
