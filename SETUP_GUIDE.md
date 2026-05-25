# Setup Guide - AI Meeting Platform

Complete step-by-step setup instructions for the AI Meeting Platform.

## Prerequisites

### Required Software
- **Docker & Docker Compose** - For containerized services
- **Python 3.11+** - For backend development
- **Node.js 18+** - For frontend development  
- **Git** - For version control
- **Chrome Browser** - For extension

### Required Credentials
- **OpenAI API Key** - From https://platform.openai.com/api-keys
- **Gmail Account** - For sending meeting reports (with App Password)

## Installation Steps

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/ai-platform.git
cd ai-platform
```

### 2. Setup Environment Variables

#### Option A: Automatic (Recommended)

```bash
cp .env.example .env
```

#### Option B: Manual

Create `.env` file with:

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/ai_meeting
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=ai_meeting

# Kafka
KAFKA_BROKER=localhost:9092

# Redis
REDIS_URL=redis://localhost:6379

# OpenAI (Get from https://platform.openai.com/api-keys)
OPENAI_API_KEY=sk-your-key-here

# Gmail Configuration (App Password, not regular password)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_app_password_here

# App Settings
DEBUG=True
REACT_APP_API_URL=http://localhost:8000
```

### 3. Start Docker Services

```bash
# Windows (PowerShell)
.\setup.ps1

# macOS/Linux (Bash)
bash setup.sh
```

Or manually:

```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

Services will start on:
- **PostgreSQL**: `localhost:5432`
- **Redis**: `localhost:6379`
- **Kafka**: `localhost:9092`
- **Zookeeper**: `localhost:2181`

### 4. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate environment
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start backend server
uvicorn app.main:app --reload
```

Backend runs at: `http://localhost:8000`

API Documentation: `http://localhost:8000/docs`

### 5. Frontend Setup

In a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend runs at: `http://localhost:3000`

### 6. Browser Extension Setup

#### Load Extension in Chrome:

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable **Developer mode** (toggle in top right)
3. Click **Load unpacked**
4. Navigate to `extension/` folder and select it
5. Extension appears in Chrome toolbar

#### Configure Extension:

1. Click extension icon in toolbar
2. Enter API URL: `http://localhost:8000`
3. Enter your name (optional)
4. Ready to use!

## First Test Run

### Create Test Meeting

```bash
# Terminal 1: Run backend
cd backend
uvicorn app.main:app --reload

# Terminal 2: Run frontend
cd frontend
npm start

# Terminal 3: Test API
python test_api.py
```

### Manual Test Through UI

1. Open `http://localhost:3000` in browser
2. Enter meeting title in Dashboard
3. Click "Start Meeting"
4. You'll be redirected to meeting page
5. Real-time transcript updates appear
6. Click "End Meeting" when done
7. Click "Generate & Send" to create report

### Via Browser Extension

1. Click extension icon
2. Enter meeting title
3. Click "Start Recording"
4. Grant audio permissions
5. Audio streams to FastAPI
6. Transcripts appear in real-time
7. Click "Stop" to end
8. Report generates automatically

## Architecture Verification

### Check Kafka Topics

```bash
# List all topics
docker-compose exec kafka kafka-topics --list --bootstrap-servers kafka:9092

# Should show:
# meeting_audio
# meeting_transcript
# meeting_embedding
# meeting_summary
```

### Check ChromaDB Storage

```bash
# ChromaDB data stored in ./backend/app/chroma_db
# Persist across restarts
```

### Check Database

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U postgres -d ai_meeting

# Check tables
\dt

# Query meetings
SELECT * FROM meetings;
```

### Check Redis

```bash
# Connect to Redis
docker-compose exec redis redis-cli

# Check keys
KEYS *
```

## Data Flow Verification

### 1. Audio Flow
```
Browser Extension
    ↓ (WebSocket)
FastAPI Server
    ↓ (Kafka Producer)
Kafka: meeting_audio
```

### 2. Transcription Flow
```
FastAPI WebSocket Handler
    ↓ (Whisper)
Transcript Generated
    ↓ (Kafka Producer)
Kafka: meeting_transcript
    ↓ (Kafka Consumer)
PostgreSQL + ChromaDB
```

### 3. Embedding Flow
```
PostgreSQL Transcript
    ↓ (Sentence Transformers)
Vector Embedding
    ↓ (Kafka Producer)
Kafka: meeting_embedding
    ↓ (Kafka Consumer)
ChromaDB Stored
```

### 4. Summarization Flow
```
PostgreSQL All Transcripts
    ↓ (LangChain + OpenAI)
Summary Generated
    ↓ (Kafka Producer)
Kafka: meeting_summary
    ↓ (Kafka Consumer)
PostgreSQL Stored
```

## Troubleshooting

### Issue: "Cannot connect to Kafka"

```bash
# Check if Kafka is running
docker-compose ps kafka

# Start Kafka
docker-compose up -d kafka

# Check Kafka logs
docker-compose logs kafka

# Test connection
docker-compose exec kafka kafka-broker-api-versions --bootstrap-servers localhost:9092
```

### Issue: "PostgreSQL connection refused"

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View logs
docker-compose logs postgres

# Restart PostgreSQL
docker-compose restart postgres

# Wait 10 seconds for it to be ready
```

### Issue: "Whisper model not found"

First run downloads model (~1.4GB):

```bash
python -c "import whisper; whisper.load_model('base')"
```

### Issue: "OpenAI API key error"

```bash
# Verify API key in .env
echo $OPENAI_API_KEY

# Get new key from https://platform.openai.com/api-keys
# Update .env file
# Restart backend
```

### Issue: "Email not sending"

1. Check Gmail App Password (not regular password)
2. Enable "Less secure app access" if needed
3. Check SMTP configuration in .env
4. View logs: `docker-compose logs backend | grep -i email`

### Issue: "Frontend won't connect to backend"

1. Check REACT_APP_API_URL in .env
2. Backend running on port 8000?
3. Check CORS settings in `config.py`
4. Clear browser cache (Ctrl+Shift+Delete)

### Issue: "Extension not capturing audio"

1. Check extension is loaded (`chrome://extensions/`)
2. Check API URL is correct in extension popup
3. Grant microphone permissions
4. Check browser console for errors (F12)
5. Reload extension

## Common Commands

### Docker

```bash
# Start all services
docker-compose up -d

# Stop all services
docker-compose down

# View specific service logs
docker-compose logs -f backend

# Restart a service
docker-compose restart backend

# Remove everything (including data)
docker-compose down -v
```

### Backend

```bash
# Start with auto-reload
uvicorn app.main:app --reload

# Start on specific port
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Run database migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "description"
```

### Frontend

```bash
# Install dependencies
npm install

# Start dev server
npm start

# Build for production
npm run build

# Run tests
npm test
```

### Kafka

```bash
# Create topic
docker-compose exec kafka kafka-topics \
  --create \
  --bootstrap-servers kafka:9092 \
  --topic my_topic

# List topics
docker-compose exec kafka kafka-topics --list --bootstrap-servers kafka:9092

# Consume messages
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-servers kafka:9092 \
  --topic meeting_transcript \
  --from-beginning
```

## Next Steps

1. ✅ Services running
2. ✅ Backend API responding
3. ✅ Frontend dashboard loaded
4. ✅ Extension configured
5. Create your first meeting!

## Performance Tips

### For Better Transcription
- Use clear audio input
- Minimize background noise
- Speak clearly into microphone

### For Faster Processing
- Keep meetings under 2 hours
- Multiple shorter meetings better than one long one
- Close unnecessary browser tabs

### For Reliable Email
- Use Gmail with App Password
- Check spam folder
- Test with `test_api.py` first

## Getting Help

### Check Logs

```bash
# Backend errors
docker-compose logs backend

# Frontend console
Open Chrome DevTools (F12) → Console tab

# Kafka issues
docker-compose logs kafka

# Database issues
docker-compose logs postgres
```

### Debug Mode

Enable debug logging:

```env
DEBUG=True
```

Restart backend and check detailed logs.

### Contact Support

- Create GitHub issue with:
  - Steps to reproduce
  - Log output
  - Environment details
  - Error messages

---

**Setup Complete! Start creating amazing meetings! 🎙️**
