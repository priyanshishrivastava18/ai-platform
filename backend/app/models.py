"""
models.py — ChromaDB-backed data store (replaces PostgreSQL/SQLAlchemy)

Collections:
  meetings          — one doc per meeting, metadata holds all fields
  transcripts       — one doc per transcript segment
  sentiments        — one doc per sentiment record
  topics            — one doc per topic cluster
  speaker_stats     — one doc per speaker-per-meeting
  anomalies         — one doc per anomaly
  meeting_summaries — one doc per meeting summary
  reports           — one doc per report
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import chromadb
from app.config import settings


# ── ChromaDB client (singleton) ───────────────────────────────────────────────
_client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)


def _col(name: str):
    """Get-or-create a ChromaDB collection."""
    return _client.get_or_create_collection(name=name)


# ── helpers ───────────────────────────────────────────────────────────────────
def _now() -> str:
    return datetime.utcnow().isoformat()


def _dumps(v) -> str:
    if v is None:
        return "[]"
    if isinstance(v, str):
        return v
    return json.dumps(v)


def _loads(v) -> Any:
    if not v:
        return []
    try:
        return json.loads(v)
    except Exception:
        return v


# ── ChromaStore ───────────────────────────────────────────────────────────────
class ChromaStore:
    """
    Thin wrapper around ChromaDB collections.
    All data is stored as documents + metadata (no SQL).
    """

    # ── Meetings ──────────────────────────────────────────────────────────────
    @staticmethod
    def create_meeting(meeting_id: str, title: str, user_id: str) -> Dict:
        col = _col("meetings")
        now = _now()
        meta = {
            "title":            title,
            "user_id":          user_id,
            "status":           "active",
            "created_at":       now,
            "ended_at":         "",
            "duration_seconds": 0,
            "overall_sentiment":"NEUTRAL",
            "speaker_count":    0,
            "top_topic":        "",
            "anomaly_count":    0,
        }
        col.add(ids=[meeting_id], documents=[title], metadatas=[meta])
        return {"id": meeting_id, **meta}

    @staticmethod
    def get_meeting(meeting_id: str) -> Optional[Dict]:
        col = _col("meetings")
        res = col.get(ids=[meeting_id])
        if not res["ids"]:
            return None
        m = res["metadatas"][0]
        return {"id": meeting_id, **m}

    @staticmethod
    def update_meeting(meeting_id: str, **kwargs) -> Optional[Dict]:
        col = _col("meetings")
        res = col.get(ids=[meeting_id])
        if not res["ids"]:
            return None
        meta = {**res["metadatas"][0], **kwargs}
        col.update(ids=[meeting_id], metadatas=[meta])
        return {"id": meeting_id, **meta}

    @staticmethod
    def list_meetings(user_id: str) -> List[Dict]:
        col = _col("meetings")
        res = col.get(where={"user_id": user_id})
        return [{"id": i, **m} for i, m in zip(res["ids"], res["metadatas"])]

    # ── Transcripts ───────────────────────────────────────────────────────────
    @staticmethod
    def add_transcript(meeting_id: str, text: str, speaker: str = "Unknown",
                       duration: float = 0.0) -> Dict:
        col = _col("transcripts")
        tid = str(uuid.uuid4())
        meta = {
            "meeting_id":       meeting_id,
            "speaker":          speaker,
            "duration_seconds": duration,
            "timestamp":        _now(),
        }
        col.add(ids=[tid], documents=[text], metadatas=[meta])
        return {"id": tid, "text": text, **meta}

    @staticmethod
    def get_transcripts(meeting_id: str) -> List[Dict]:
        col = _col("transcripts")
        res = col.get(where={"meeting_id": meeting_id})
        return [
            {"id": i, "text": d, **m}
            for i, d, m in zip(res["ids"], res["documents"], res["metadatas"])
        ]

    # ── Sentiments ────────────────────────────────────────────────────────────
    @staticmethod
    def add_sentiment(meeting_id: str, label: str, score: float,
                      text_segment: str = "", transcript_id: str = "") -> Dict:
        col = _col("sentiments")
        sid = str(uuid.uuid4())
        meta = {
            "meeting_id":    meeting_id,
            "transcript_id": transcript_id,
            "label":         label,
            "score":         score,
            "timestamp":     _now(),
        }
        col.add(ids=[sid], documents=[text_segment[:500] or label], metadatas=[meta])
        return {"id": sid, **meta}

    @staticmethod
    def get_sentiments(meeting_id: str) -> List[Dict]:
        col = _col("sentiments")
        res = col.get(where={"meeting_id": meeting_id})
        return [{"id": i, **m} for i, m in zip(res["ids"], res["metadatas"])]

    # ── Topics ────────────────────────────────────────────────────────────────
    @staticmethod
    def add_topic(meeting_id: str, label: str, keywords: list,
                  document_count: int, sample_documents: list) -> Dict:
        col = _col("topics")
        tid = str(uuid.uuid4())
        meta = {
            "meeting_id":      meeting_id,
            "topic_label":     label,
            "keywords":        _dumps(keywords),
            "document_count":  document_count,
            "sample_documents":_dumps(sample_documents),
            "timestamp":       _now(),
        }
        col.add(ids=[tid], documents=[label], metadatas=[meta])
        return {"id": tid, **meta}

    @staticmethod
    def get_topics(meeting_id: str) -> List[Dict]:
        col = _col("topics")
        res = col.get(where={"meeting_id": meeting_id})
        return [{"id": i, **m} for i, m in zip(res["ids"], res["metadatas"])]

    # ── Speaker stats ─────────────────────────────────────────────────────────
    @staticmethod
    def add_speaker_stat(meeting_id: str, speaker_name: str,
                         speaking_time: float, speaking_pct: float,
                         segment_count: int, avg_sentiment: float,
                         total_words: int, engagement_score: float) -> Dict:
        col = _col("speaker_stats")
        sid = str(uuid.uuid4())
        meta = {
            "meeting_id":            meeting_id,
            "speaker_name":          speaker_name,
            "speaking_time_seconds": speaking_time,
            "speaking_percentage":   speaking_pct,
            "segment_count":         segment_count,
            "average_sentiment":     avg_sentiment,
            "total_words":           total_words,
            "engagement_score":      engagement_score,
            "timestamp":             _now(),
        }
        col.add(ids=[sid], documents=[speaker_name], metadatas=[meta])
        return {"id": sid, **meta}

    @staticmethod
    def get_speaker_stats(meeting_id: str) -> List[Dict]:
        col = _col("speaker_stats")
        res = col.get(where={"meeting_id": meeting_id})
        return [{"id": i, **m} for i, m in zip(res["ids"], res["metadatas"])]

    # ── Anomalies ─────────────────────────────────────────────────────────────
    @staticmethod
    def add_anomaly(meeting_id: str, anomaly_type: str, description: str,
                    severity: str, details: dict) -> Dict:
        col = _col("anomalies")
        aid = str(uuid.uuid4())
        meta = {
            "meeting_id":   meeting_id,
            "anomaly_type": anomaly_type,
            "description":  description,
            "severity":     severity,
            "details":      _dumps(details),
            "timestamp":    _now(),
        }
        col.add(ids=[aid], documents=[description or anomaly_type], metadatas=[meta])
        return {"id": aid, **meta}

    @staticmethod
    def get_anomalies(meeting_id: str) -> List[Dict]:
        col = _col("anomalies")
        res = col.get(where={"meeting_id": meeting_id})
        return [{"id": i, **m} for i, m in zip(res["ids"], res["metadatas"])]

    # ── Summaries ─────────────────────────────────────────────────────────────
    @staticmethod
    def upsert_summary(meeting_id: str, summary_text: str,
                       key_points: list, action_items: list,
                       followup_questions: list = None,
                       next_steps: list = None) -> Dict:
        col = _col("meeting_summaries")
        meta = {
            "meeting_id":        meeting_id,
            "key_points":        _dumps(key_points),
            "action_items":      _dumps(action_items),
            "followup_questions":_dumps(followup_questions or []),
            "next_steps":        _dumps(next_steps or []),
            "created_at":        _now(),
        }
        # Use meeting_id as the doc id so it's naturally unique per meeting
        existing = col.get(ids=[meeting_id])
        if existing["ids"]:
            col.update(ids=[meeting_id], documents=[summary_text], metadatas=[meta])
        else:
            col.add(ids=[meeting_id], documents=[summary_text], metadatas=[meta])
        return {"id": meeting_id, "summary_text": summary_text, **meta}

    @staticmethod
    def get_summary(meeting_id: str) -> Optional[Dict]:
        col = _col("meeting_summaries")
        res = col.get(ids=[meeting_id])
        if not res["ids"]:
            return None
        return {"id": meeting_id, "summary_text": res["documents"][0], **res["metadatas"][0]}

    # ── Reports ───────────────────────────────────────────────────────────────
    @staticmethod
    def upsert_report(meeting_id: str, full_report: str,
                      recipients: list, sent: bool = False,
                      sent_at: str = "") -> Dict:
        col = _col("reports")
        rid = str(uuid.uuid4())
        meta = {
            "meeting_id":  meeting_id,
            "recipients":  _dumps(recipients),
            "sent":        sent,
            "sent_at":     sent_at,
            "created_at":  _now(),
        }
        existing = col.get(ids=[meeting_id])
        if existing["ids"]:
            col.update(ids=[meeting_id], documents=[full_report], metadatas=[meta])
        else:
            col.add(ids=[meeting_id], documents=[full_report], metadatas=[meta])
        return {"id": meeting_id, "full_report": full_report, **meta}

    @staticmethod
    def get_report(meeting_id: str) -> Optional[Dict]:
        col = _col("reports")
        res = col.get(ids=[meeting_id])
        if not res["ids"]:
            return None
        return {"id": meeting_id, "full_report": res["documents"][0], **res["metadatas"][0]}


# ── module-level singleton ────────────────────────────────────────────────────
db = ChromaStore()
