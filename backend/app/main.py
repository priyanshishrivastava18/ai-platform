from fastapi import FastAPI, WebSocket, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import uuid
import json
from datetime import datetime

from app.config import settings
from app.models import ChromaStore, _loads
from app.services.transcription import transcription_service
from app.services.embedding import embedding_service
from app.services.summarization import summarization_service
from app.services.email_service import email_service
from app.ws import handle_meeting_ws
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Lazy Kafka imports — won't crash if Kafka is unavailable
try:
    from app.kafka_producer_enhanced import kafka_producer
    from app.kafka_consumer_enhanced import kafka_consumer
    KAFKA_AVAILABLE = True
except Exception as e:
    kafka_producer = None
    kafka_consumer = None
    KAFKA_AVAILABLE = False
    logging.warning(f"Kafka not available: {e}")

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/")
def home():
    return {"message": "AI Meeting Platform Running", "version": "2.0.0", "storage": "ChromaDB"}


# ── Meetings ──────────────────────────────────────────────────────────────────

@app.post("/api/meetings/start")
async def start_meeting(title: str, user_id: str):
    meeting_id = str(uuid.uuid4())
    meeting = ChromaStore.create_meeting(meeting_id, title, user_id)
    return {
        "meeting_id": meeting_id,
        "title":      title,
        "status":     "active",
        "created_at": meeting["created_at"],
    }


@app.post("/api/meetings/{meeting_id}/end")
async def end_meeting(meeting_id: str):
    meeting = ChromaStore.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    ended_at = datetime.utcnow().isoformat()
    created_at = meeting.get("created_at", ended_at)
    try:
        duration = int(
            (datetime.fromisoformat(ended_at) - datetime.fromisoformat(created_at)).total_seconds()
        )
    except Exception:
        duration = 0

    ChromaStore.update_meeting(
        meeting_id,
        status="completed",
        ended_at=ended_at,
        duration_seconds=duration,
    )
    return {"meeting_id": meeting_id, "status": "completed", "duration_seconds": duration}


@app.get("/api/meetings")
async def list_meetings(user_id: str):
    meetings = ChromaStore.list_meetings(user_id)
    return [
        {
            "id":               m["id"],
            "title":            m.get("title", ""),
            "status":           m.get("status", ""),
            "created_at":       m.get("created_at", ""),
            "duration_seconds": m.get("duration_seconds", 0),
        }
        for m in meetings
    ]


@app.get("/api/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    meeting = ChromaStore.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return {
        "id":               meeting["id"],
        "title":            meeting.get("title", ""),
        "status":           meeting.get("status", ""),
        "created_at":       meeting.get("created_at", ""),
        "ended_at":         meeting.get("ended_at") or None,
        "duration_seconds": meeting.get("duration_seconds", 0),
    }


# ── Transcripts ───────────────────────────────────────────────────────────────

@app.get("/api/meetings/{meeting_id}/transcript")
async def get_transcript(meeting_id: str):
    segments = ChromaStore.get_transcripts(meeting_id)
    full_text = " ".join(s["text"] for s in segments)
    return {
        "meeting_id":      meeting_id,
        "full_transcript": full_text,
        "segments":        segments,
        "segments_count":  len(segments),
    }


# ── Summary ───────────────────────────────────────────────────────────────────

@app.get("/api/meetings/{meeting_id}/summary")
async def get_summary(meeting_id: str):
    summary = ChromaStore.get_summary(meeting_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not yet generated")
    return {
        "meeting_id":   meeting_id,
        "summary":      summary["summary_text"],
        "key_points":   _loads(summary.get("key_points", "[]")),
        "action_items": _loads(summary.get("action_items", "[]")),
        "created_at":   summary.get("created_at", ""),
    }


# ── Report ────────────────────────────────────────────────────────────────────

@app.get("/api/meetings/{meeting_id}/report")
async def get_report(meeting_id: str):
    report = ChromaStore.get_report(meeting_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not yet generated")
    return {
        "meeting_id": meeting_id,
        "report":     report["full_report"],
        "recipients": _loads(report.get("recipients", "[]")),
        "sent":       report.get("sent", False),
        "sent_at":    report.get("sent_at") or None,
        "created_at": report.get("created_at", ""),
    }


@app.post("/api/meetings/{meeting_id}/generate-report")
async def generate_report(
    meeting_id: str,
    recipients: list = None,
    background_tasks: BackgroundTasks = None,
):
    meeting = ChromaStore.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    segments = ChromaStore.get_transcripts(meeting_id)
    full_transcript = " ".join(s["text"] for s in segments)
    if not full_transcript.strip():
        raise HTTPException(status_code=400, detail="No transcript available")

    # Generate summary via Ollama
    summary = await summarization_service.summarize_meeting(full_transcript)
    key_points   = summary.get("key_points", [])
    action_items = summary.get("action_items", [])

    # Persist summary
    ChromaStore.upsert_summary(
        meeting_id=meeting_id,
        summary_text=summary.get("executive_summary", ""),
        key_points=key_points,
        action_items=action_items,
    )

    # Persist report
    full_report_text = (
        f"Meeting: {meeting.get('title', '')}\n\n"
        f"{summary.get('executive_summary', '')}\n\n"
        f"Key Points: {key_points}\n\n"
        f"Action Items: {action_items}"
    )
    sent_at = ""
    sent = False
    if recipients:
        sent = True
        sent_at = datetime.utcnow().isoformat()

    ChromaStore.upsert_report(
        meeting_id=meeting_id,
        full_report=full_report_text,
        recipients=recipients or [],
        sent=sent,
        sent_at=sent_at,
    )

    # Send email in background
    if recipients and background_tasks:
        background_tasks.add_task(
            email_service.send_meeting_report,
            recipients,
            meeting.get("title", ""),
            summary.get("executive_summary", ""),
            key_points,
            action_items,
        )

    return {
        "meeting_id": meeting_id,
        "summary":    summary,
        "status":     "generated",
    }


# ── WebSocket ─────────────────────────────────────────────────────────────────

@app.websocket("/ws/meeting/{meeting_id}")
async def websocket_endpoint(meeting_id: str, websocket: WebSocket):
    await handle_meeting_ws(meeting_id=meeting_id, websocket=websocket)


# ── Lifecycle ─────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    logger.info("AI Meeting Platform started (ChromaDB + WebSocket)")
    if KAFKA_AVAILABLE:
        try:
            kafka_consumer.start()
            logger.info("Kafka consumers started")
        except Exception as e:
            logger.warning(f"Kafka consumers failed to start: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down...")
    if KAFKA_AVAILABLE and kafka_producer:
        kafka_producer.close()
