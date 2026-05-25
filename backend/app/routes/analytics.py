"""
Advanced Analytics API Routes — ChromaDB backed (no SQLAlchemy)
"""

from fastapi import APIRouter, HTTPException
from typing import List
import json
import uuid
from datetime import datetime

from app.models import ChromaStore, _loads
from app.services.sentiment import sentiment_service
from app.services.topic_clustering import topic_clustering_service
from app.services.rag import rag_service
from app.services.anomaly_detection import anomaly_detection_service
from app.config import settings

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


# ── Sentiment ─────────────────────────────────────────────────────────────────

@router.get("/meetings/{meeting_id}/sentiment")
async def get_meeting_sentiment(meeting_id: str):
    sentiments = ChromaStore.get_sentiments(meeting_id)
    if not sentiments:
        raise HTTPException(status_code=404, detail="No sentiment data found")

    overall = sentiment_service.get_overall_sentiment(
        [{"label": s["label"], "score": s["score"]} for s in sentiments]
    )
    return {
        "meeting_id":      meeting_id,
        "sentiment_data":  sentiments,
        "overall_sentiment": overall,
    }


@router.post("/meetings/{meeting_id}/sentiment/analyze")
async def analyze_sentiment_segment(meeting_id: str, text: str):
    result = await sentiment_service.analyze_sentiment(text)
    ChromaStore.add_sentiment(
        meeting_id=meeting_id,
        label=result["label"],
        score=result["score"],
        text_segment=text,
    )
    return result


# ── Speakers ──────────────────────────────────────────────────────────────────

@router.get("/meetings/{meeting_id}/speakers")
async def get_speaker_analytics(meeting_id: str):
    speakers = ChromaStore.get_speaker_stats(meeting_id)
    if not speakers:
        raise HTTPException(status_code=404, detail="No speaker data found")

    total_time = sum(s.get("speaking_time_seconds", 0) for s in speakers)
    top = max(speakers, key=lambda x: x.get("engagement_score", 0), default=None)
    return {
        "meeting_id":         meeting_id,
        "speakers":           speakers,
        "total_speakers":     len(speakers),
        "total_speaking_time":total_time,
        "top_speaker":        top["speaker_name"] if top else None,
    }


# ── Topics ────────────────────────────────────────────────────────────────────

@router.get("/meetings/{meeting_id}/topics")
async def get_topics(meeting_id: str):
    topics = ChromaStore.get_topics(meeting_id)
    if not topics:
        raise HTTPException(status_code=404, detail="No topics found")
    return {"meeting_id": meeting_id, "topics": topics, "total_topics": len(topics)}


@router.post("/meetings/{meeting_id}/topics/cluster")
async def cluster_topics(meeting_id: str):
    segments = ChromaStore.get_transcripts(meeting_id)
    if not segments:
        raise HTTPException(status_code=400, detail="No transcripts found")
    texts = [s["text"] for s in segments]
    return await topic_clustering_service.cluster_topics(texts)


# ── RAG / Q&A ─────────────────────────────────────────────────────────────────

@router.post("/meetings/{meeting_id}/qa")
async def answer_question(meeting_id: str, question: str):
    meeting = ChromaStore.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return await rag_service.answer_question(meeting_id, question)


@router.get("/meetings/{meeting_id}/followup-questions")
async def get_followup_questions(meeting_id: str):
    summary = ChromaStore.get_summary(meeting_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")
    questions = await rag_service.generate_followup_questions(
        meeting_id, summary["summary_text"]
    )
    return {"meeting_id": meeting_id, "followup_questions": questions}


@router.get("/meetings/{meeting_id}/next-steps")
async def get_next_steps(meeting_id: str):
    summary = ChromaStore.get_summary(meeting_id)
    if not summary:
        raise HTTPException(status_code=404, detail="Summary not found")
    action_items = _loads(summary.get("action_items", "[]"))
    action_texts = [a.get("item", "") if isinstance(a, dict) else str(a) for a in action_items]
    steps = await rag_service.generate_next_steps(meeting_id, action_texts)
    return {"meeting_id": meeting_id, "next_steps": steps}


# ── Anomalies ─────────────────────────────────────────────────────────────────

@router.get("/meetings/{meeting_id}/anomalies")
async def get_anomalies(meeting_id: str):
    anomalies = ChromaStore.get_anomalies(meeting_id)
    return {
        "meeting_id":          meeting_id,
        "anomalies":           anomalies,
        "total_anomalies":     len(anomalies),
        "high_severity_count": sum(1 for a in anomalies if a.get("severity") == "high"),
    }


@router.post("/meetings/{meeting_id}/anomalies/detect")
async def detect_anomalies(meeting_id: str):
    sentiments = ChromaStore.get_sentiments(meeting_id)
    speakers   = ChromaStore.get_speaker_stats(meeting_id)
    topics     = ChromaStore.get_topics(meeting_id)

    result = await anomaly_detection_service.detect_all_anomalies(
        sentiments=[s["score"] for s in sentiments],
        speaker_stats={"speakers": [{"name": s.get("speaker_name"), "speaking_time_seconds": s.get("speaking_time_seconds", 0), "engagement_score": s.get("engagement_score", 0)} for s in speakers]},
        topics=[{"label": t.get("topic_label"), "document_count": t.get("document_count", 0)} for t in topics],
    )
    return {"meeting_id": meeting_id, "anomalies": result}


# ── Summary ───────────────────────────────────────────────────────────────────

@router.get("/meetings/{meeting_id}/analytics-summary")
async def get_analytics_summary(meeting_id: str):
    meeting = ChromaStore.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    sentiments = ChromaStore.get_sentiments(meeting_id)
    speakers   = ChromaStore.get_speaker_stats(meeting_id)
    topics     = ChromaStore.get_topics(meeting_id)
    anomalies  = ChromaStore.get_anomalies(meeting_id)

    overall = sentiment_service.get_overall_sentiment(
        [{"label": s["label"], "score": s["score"]} for s in sentiments]
    )
    top_speaker = max(speakers, key=lambda x: x.get("engagement_score", 0), default=None)

    return {
        "meeting_id": meeting_id,
        "title":      meeting.get("title"),
        "status":     meeting.get("status"),
        "analytics": {
            "sentiment": overall,
            "speakers":  {"total": len(speakers), "top_speaker": top_speaker.get("speaker_name") if top_speaker else None},
            "topics":    {"total": len(topics)},
            "anomalies": {"total": len(anomalies), "high_severity": sum(1 for a in anomalies if a.get("severity") == "high")},
        },
    }
