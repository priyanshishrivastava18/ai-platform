# PowerShell script to start AI Meeting Platform locally

Write-Host "🚀 Starting AI Meeting Platform..." -ForegroundColor Green
Write-Host ""

# Check if .env exists
if (-not (Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Creating from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "📝 Please edit .env with your configuration" -ForegroundColor Yellow
    exit 1
}

# Start Docker services
Write-Host "📦 Starting Docker services..." -ForegroundColor Cyan
docker-compose up -d postgres redis kafka zookeeper

# Wait for services
Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

# Backend setup
Write-Host "🔧 Setting up backend..." -ForegroundColor Cyan
Push-Location backend

if (-not (Test-Path "venv")) {
    Write-Host "📦 Creating virtual environment..." -ForegroundColor Cyan
    python -m venv venv
}

& .\venv\Scripts\Activate.ps1

Write-Host "📦 Installing Python dependencies..." -ForegroundColor Cyan
pip install -r requirements.txt -q

Write-Host "🗄️  Running database migrations..." -ForegroundColor Cyan
alembic upgrade head

Pop-Location

Write-Host ""
Write-Host "✅ All services are ready!" -ForegroundColor Green
Write-Host ""
Write-Host "📚 Running services:" -ForegroundColor Green
Write-Host "  - PostgreSQL: localhost:5432"
Write-Host "  - Redis: localhost:6379"
Write-Host "  - Kafka: localhost:9092"
Write-Host ""
Write-Host "🚀 To start the backend, run (in PowerShell):" -ForegroundColor Green
Write-Host "   cd backend; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --reload"
Write-Host ""
Write-Host "🚀 To start the frontend, run (in another terminal):" -ForegroundColor Green
Write-Host "   cd frontend; npm install; npm start"
Write-Host ""
Write-Host "🌐 Frontend will be available at: http://localhost:3000" -ForegroundColor Green
Write-Host "🌐 Backend API will be available at: http://localhost:8000" -ForegroundColor Green
Write-Host ""
