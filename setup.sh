#!/bin/bash
# Run this script to start all services locally for development

echo "🚀 Starting AI Meeting Platform..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env with your configuration"
    exit 1
fi

# Start Docker services (PostgreSQL, Redis, Kafka)
echo "📦 Starting Docker services..."
docker-compose up -d postgres redis kafka zookeeper

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 15

# Backend setup
echo "🔧 Setting up backend..."
cd backend

if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

source venv/Scripts/activate || source venv/bin/activate

echo "📦 Installing Python dependencies..."
pip install -r requirements.txt -q

echo "🗄️  Running database migrations..."
alembic upgrade head

echo ""
echo "✅ All services are ready!"
echo ""
echo "📚 Running services:"
echo "  - PostgreSQL: localhost:5432"
echo "  - Redis: localhost:6379"
echo "  - Kafka: localhost:9092"
echo ""
echo "🚀 To start the backend, run:"
echo "   cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo ""
echo "🚀 To start the frontend, run (in another terminal):"
echo "   cd frontend && npm install && npm start"
echo ""
echo "🌐 Frontend will be available at: http://localhost:3000"
echo "🌐 Backend API will be available at: http://localhost:8000"
echo ""
