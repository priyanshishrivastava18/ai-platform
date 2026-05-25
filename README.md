# AI Meeting Platform 🎙️

[![CI/CD Pipeline](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/ci.yml)
[![Test and Build](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/test-and-build.yml/badge.svg)](https://github.com/YOUR_USERNAME/ai-platform/actions/workflows/test-and-build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Complete AI-powered meeting platform with real-time audio capture, transcription, vector embeddings, summarization, and automated reporting.

## Architecture

```
Open Meeting
     ↓
Extension captures audio
     ↓
FastAPI + WebSocket
     ↓
Whisper (Transcription)
     ↓
Kafka (Message Queue)
     ↓
Embedding (Sentence Transformers)
     ↓
ChromaDB (Vector Storage)
     ↓
LangChain (Summarization)
     ↓
Dashboard (React)
     ↓
Meeting Ends
     ↓
Final Report + Email
```

## Tech Stack

- **Backend**: FastAPI, Python 3.11
- **Frontend**: React 18, TypeScript
- **Browser Extension**: Chrome Extension (Manifest v3)
- **Audio Processing**: Whisper, FFmpeg
- **Message Queue**: Kafka
- **Vector Database**: ChromaDB
- **Embeddings**: Sentence Transformers
- **Summarization**: LangChain + OpenAI GPT
- **Database**: PostgreSQL
- **Cache**: Redis
- **Containerization**: Docker & Docker Compose

## Features

✅ Real-time audio capture from browser  
✅ Automatic speech-to-text transcription (Whisper)  
✅ Event-driven architecture with Kafka  
✅ Vector embeddings stored in ChromaDB  
✅ AI-powered meeting summaries  
✅ Action item extraction  
✅ Email report generation  
✅ Web dashboard for meeting management  
✅ Chrome browser extension for recording  
✅ Full-text search across meetings  

## Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Node.js 18+
- Chrome browser (for extension)
- OpenAI API key
- Gmail account (for email sending)

## Quick Start with Docker

### 1. Clone and Setup

```bash
cd ai-platform
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` with your credentials:

```bash
OPENAI_API_KEY=sk-your-key-here
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_app_password_here
DEBUG=True
```

### 3. Start Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL (Port 5432)
- Redis (Port 6379)
- Kafka + Zookeeper (Port 9092)
- FastAPI Backend (Port 8000)
- React Frontend (Port 3000)

Check logs:
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

## Local Development Setup

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# or: source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp ../.env.example ../.env
```

### Start Services Locally

Before running backend, start PostgreSQL, Redis, and Kafka:

```bash
# Using Docker for just the services (without app containers)
docker-compose up postgres redis kafka zookeeper -d

# Initialize database
cd backend
alembic upgrade head

# Run backend
uvicorn app.main:app --reload
```

Backend will be available at: `http://localhost:8000`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend will be available at: `http://localhost:3000`

## Browser Extension Setup

### Load Extension in Chrome

1. Open Chrome and go to `chrome://extensions/`
2. Enable "Developer mode" (top right)
3. Click "Load unpacked"
4. Select the `extension/` folder
5. Extension appears in Chrome toolbar

### Using the Extension

1. Click extension icon
2. Enter meeting title
3. Click "Start Recording"
4. Grant microphone/screen share permissions
5. Audio streams to FastAPI via WebSocket
6. Click "Stop" when done
7. Report auto-generates and opens dashboard

## API Endpoints

### Meeting Management

```bash
# Start meeting
POST /api/meetings/start
Params: title, user_id

# End meeting
POST /api/meetings/{meeting_id}/end

# List meetings
GET /api/meetings?user_id=user_123

# Get meeting details
GET /api/meetings/{meeting_id}

# Get transcript
GET /api/meetings/{meeting_id}/transcript

# Get summary
GET /api/meetings/{meeting_id}/summary

# Generate and send report
POST /api/meetings/{meeting_id}/generate-report
Params: recipients (email list)
```

### WebSocket Connection

```
WS /ws/meeting/{meeting_id}

Client sends:
{
  "type": "audio",
  "data": "hex_encoded_audio_data",
  "speaker": "John Doe"
}

Server responds:
{
  "type": "transcript",
  "text": "Transcribed text here",
  "speaker": "John Doe",
  "timestamp": "2026-05-21T10:30:00"
}
```

## Kafka Topics

- `meeting_audio`: Raw audio chunks
- `meeting_transcript`: Transcribed text
- `meeting_embedding`: Vector embeddings
- `meeting_summary`: Generated summaries

### Data Flow

```
Audio Input (WebSocket)
    ↓
[Kafka: meeting_audio]
    ↓
Transcription Service (Whisper)
    ↓
[Kafka: meeting_transcript]
    ↓
PostgreSQL Storage + ChromaDB Embedding
    ↓
Summarization Service (LangChain)
    ↓
[Kafka: meeting_summary]
    ↓
Email Report Generator
```

## Database Schema

### Meetings
```sql
- id (UUID)
- title
- user_id
- status (active/completed/archived)
- created_at
- ended_at
- duration_seconds
```

### Transcripts
```sql
- id (UUID)
- meeting_id (FK)
- text
- speaker
- timestamp
```

### Meeting Summaries
```sql
- id (UUID)
- meeting_id (FK, UNIQUE)
- summary_text
- key_points (JSON)
- action_items (JSON)
- created_at
```

### Reports
```sql
- id (UUID)
- meeting_id (FK, UNIQUE)
- full_report
- recipients (JSON)
- sent (boolean)
- sent_at
- created_at
```

## Troubleshooting

### Kafka Connection Issues

```bash
# Check Kafka is running
docker-compose ps

# View Kafka logs
docker-compose logs kafka

# Test connection
docker-compose exec kafka kafka-broker-api-versions --bootstrap-servers localhost:9092
```

### PostgreSQL Connection Issues

```bash
# Check DB is running
docker-compose ps postgres

# Connect to DB
docker-compose exec postgres psql -U postgres -d ai_meeting
```

### Whisper Model Download

First run may take time downloading the model (~1.4GB for 'base'):

```bash
# Pre-download model
python -c "import whisper; whisper.load_model('base')"
```

### CORS Issues

Update `CORS_ORIGINS` in `config.py` if needed:

```python
allow_origins=["http://localhost:3000", "http://localhost:8000"]
```

## Performance Optimization

### ChromaDB

- Uses `all-MiniLM-L6-v2` model for fast embeddings
- Stores embeddings for full-text semantic search
- Persists to `./chroma_db` directory

### Kafka

- Process events asynchronously
- Multiple consumers for parallel processing
- Auto-commit enabled for reliability

### Database

- PostgreSQL indexes on meeting_id and user_id
- Connection pooling via SQLAlchemy
- Redis caching layer for frequently accessed data

## Deployment

### Production Checklist

- [ ] Set `DEBUG=False`
- [ ] Configure real database (not localhost)
- [ ] Set strong `OPENAI_API_KEY`
- [ ] Configure email credentials
- [ ] Enable HTTPS
- [ ] Set CORS_ORIGINS to your domain
- [ ] Configure persistent volume for ChromaDB
- [ ] Set up monitoring/logging
- [ ] Use environment-specific .env files

### Deploy to Production

```bash
# Build images
docker-compose build

# Run with production settings
docker-compose -f docker-compose.prod.yml up -d
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes
4. Test thoroughly
5. Submit pull request

## License

MIT License - See LICENSE file for details

## Support

For issues and feature requests, create an issue on GitHub.

---

**Made with ❤️ for better meetings**
