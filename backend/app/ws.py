"""
WebSocket handler for real-time audio streaming.

Flow:
  Browser extension  →  WS /ws/meeting/{meeting_id}
       sends: { type, data, speaker }
  Server:
    1. Decode hex audio bytes
    2. Transcribe via Whisper
    3. Store in PostgreSQL + ChromaDB
    4. Publish to Kafka (transcript_events)
    5. Broadcast transcript back to all clients in the room
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from typing import Dict, List

from fastapi import WebSocket, WebSocketDisconnect
from app.models import ChromaStore
from app.services.transcription import transcription_service
from app.services.embedding import embedding_service

try:
    from app.kafka_producer_enhanced import kafka_producer
except Exception:
    kafka_producer = None

logger = logging.getLogger(__name__)

# ── room registry ────────────────────────────────────────────────────────────
# meeting_id → list of active WebSocket connections
_rooms: Dict[str, List[WebSocket]] = {}


def _join(meeting_id: str, ws: WebSocket) -> None:
    _rooms.setdefault(meeting_id, []).append(ws)


def _leave(meeting_id: str, ws: WebSocket) -> None:
    room = _rooms.get(meeting_id, [])
    if ws in room:
        room.remove(ws)
    if not room:
        _rooms.pop(meeting_id, None)


async def _broadcast(meeting_id: str, payload: dict, exclude: WebSocket | None = None) -> None:
    """Send payload to every connection in the room."""
    dead: List[WebSocket] = []
    for conn in list(_rooms.get(meeting_id, [])):
        if conn is exclude:
            continue
        try:
            await conn.send_json(payload)
        except Exception:
            dead.append(conn)
    for conn in dead:
        _leave(meeting_id, conn)


# ── main handler ─────────────────────────────────────────────────────────────

async def handle_meeting_ws(meeting_id: str, websocket: WebSocket) -> None:
    """
    Accepts a WebSocket connection and processes the audio stream.

    Expected client message schema
    ──────────────────────────────
    {
      "type":    "audio" | "ping" | "text",
      "data":    "<hex-encoded PCM bytes>",   # required for type=audio
      "text":    "<plain text>",              # required for type=text
      "speaker": "<display name>"             # optional, defaults to Unknown
    }
    """
    await websocket.accept()
    _join(meeting_id, websocket)
    logger.info("WS connected  meeting=%s  total=%d", meeting_id, len(_rooms.get(meeting_id, [])))

    try:
        while True:
            raw = await websocket.receive_text()

            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "detail": "Invalid JSON"})
                continue

            msg_type = msg.get("type", "")
            speaker  = msg.get("speaker", "Unknown")

            # ── keep-alive ───────────────────────────────────────────────────
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            # ── plain-text transcript (fallback / testing) ───────────────────
            if msg_type == "text":
                text = msg.get("text", "").strip()
                if text:
                    await _persist_and_broadcast(
                        meeting_id=meeting_id,
                        text=text,
                        speaker=speaker,
                    )
                continue

            # ── audio chunk ──────────────────────────────────────────────────
            if msg_type == "audio":
                hex_data = msg.get("data", "")
                if not hex_data:
                    continue

                try:
                    audio_bytes = bytes.fromhex(hex_data)
                except ValueError:
                    await websocket.send_json({"type": "error", "detail": "Bad hex data"})
                    continue

                if len(audio_bytes) < 512:
                    continue

                transcript_text = await transcription_service.transcribe_audio_stream(audio_bytes)

                if not transcript_text or transcript_text.startswith("["):
                    continue

                await _persist_and_broadcast(
                    meeting_id=meeting_id,
                    text=transcript_text,
                    speaker=speaker,
                )
                continue

            # Unknown message type — just ignore
            logger.debug("Unknown WS message type: %s", msg_type)

    except WebSocketDisconnect:
        logger.info("WS disconnected  meeting=%s", meeting_id)
    except Exception as exc:
        logger.exception("WS error  meeting=%s  error=%s", meeting_id, exc)
    finally:
        _leave(meeting_id, websocket)


# ── helpers ───────────────────────────────────────────────────────────────────

async def _persist_and_broadcast(
    meeting_id: str,
    text: str,
    speaker: str,
) -> None:
    """Store transcript in ChromaDB, publish to Kafka, broadcast to room."""

    transcript_id = str(uuid.uuid4())
    now = datetime.utcnow()

    # 1. ChromaDB (structured store)
    try:
        ChromaStore.add_transcript(
            meeting_id=meeting_id,
            text=text,
            speaker=speaker,
        )
    except Exception as exc:
        logger.error("ChromaDB transcript write failed: %s", exc)

    # 2. ChromaDB vector embeddings (optional — needs Ollama running)
    # Skipped if Ollama is not available
    try:
        await embedding_service.store_transcript(
            meeting_id=meeting_id,
            transcript_text=text,
            speaker=speaker,
        )
    except Exception as exc:
        pass  # Silently skip if Ollama not running

    # 3. Kafka (optional)
    if kafka_producer:
        try:
            await kafka_producer.send_transcript(
                meeting_id=meeting_id,
                text=text,
                speaker=speaker,
            )
        except Exception as exc:
            pass  # Kafka is optional

    # 4. Broadcast to all room members
    payload = {
        "type":       "transcript",
        "id":         transcript_id,
        "text":       text,
        "speaker":    speaker,
        "timestamp":  now.isoformat(),
        "meeting_id": meeting_id,
    }
    await _broadcast(meeting_id, payload)
    logger.info("Transcript  meeting=%s  speaker=%s  len=%d", meeting_id, speaker, len(text))
