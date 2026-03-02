#!/bin/bash

set -e  # Exit on error

echo "🚀 Setting up Marketing Platform Development Environment..."

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "❌ Docker not installed"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "❌ Docker Compose not installed"; exit 1; }

# Create .env files if not exists
if [ ! -f backend/.env ]; then
    echo "📝 Creating backend/.env from template..."
    cp backend/.env.example backend/.env
    echo "⚠️  Please update backend/.env with your actual values"
fi

if [ ! -f frontend/.env ]; then
    echo "📝 Creating frontend/.env from template..."
    cp frontend/.env.example frontend/.env
    echo "⚠️  Please update frontend/.env with your actual values"
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p media_storage
mkdir -p temp_storage
mkdir -p monitoring/prometheus
mkdir -p monitoring/grafana/dashboards
mkdir -p nginx/ssl

# Build and start services
echo "🐳 Building Docker containers..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 15

# Check if services are running
echo "🔍 Checking service health..."
docker-compose ps

# Run database migrations
echo "📊 Running database migrations..."
docker-compose exec backend alembic upgrade head

# Seed database with sample data (if script exists)
if [ -f scripts/seed_database.py ]; then
    echo "🌱 Seeding database with sample data..."
    docker-compose exec backend python scripts/seed_database.py
fi

echo "✅ Setup complete!"
echo ""
echo "🌐 Services running at:"
echo "   - Frontend: http://localhost:5173"
echo "   - Backend API: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - Grafana: http://localhost:3000 (admin/admin_change_in_prod)"
echo "   - Prometheus: http://localhost:9090"
echo ""
echo "📝 Useful commands:"
echo "   - View logs: docker-compose logs -f"
echo "   - Stop services: docker-compose down"
echo "   - Restart service: docker-compose restart <service_name>"
echo "   - Run tests: docker-compose exec backend pytest"
echo "   - Access database: docker-compose exec postgres psql -U marketing_user -d marketing_platform"
echo ""
echo "🔧 Next steps:"
echo "   1. Update backend/.env with your actual API keys"
echo "   2. Update frontend/.env with your API URL"
echo "   3. Run tests: docker-compose exec backend pytest"
echo "   4. Start developing!"
