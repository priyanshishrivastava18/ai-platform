"""
Ultra Simple Meeting Transcription Server
No ChromaDB, No Kafka, No Ollama - Just WebSocket + In-Memory Storage
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import uuid
import json
from datetime import datetime
from typing import Dict, List

# In-memory storage
meetings_db: Dict[str, dict] = {}
transcripts_db: Dict[str, List[dict]] = {}
active_connections: Dict[str, List[WebSocket]] = {}

app = FastAPI(title="AI Meeting Platform - Ultra Simple")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def now():
    return datetime.utcnow().isoformat()

# Routes
@app.get("/")
def home():
    return {"message": "AI Meeting Platform Running", "version": "Ultra Simple 1.0", "meetings": len(meetings_db)}

@app.post("/api/meetings/start")
async def start_meeting(title: str, user_id: str):
    meeting_id = str(uuid.uuid4())
    
    meetings_db[meeting_id] = {
        "id": meeting_id,
        "title": title,
        "user_id": user_id,
        "status": "active",
        "created_at": now(),
        "ended_at": None,
    }
    
    transcripts_db[meeting_id] = []
    
    print(f"✅ Meeting created: {meeting_id} - {title}")
    
    return {
        "meeting_id": meeting_id,
        "title": title,
        "status": "active",
        "created_at": meetings_db[meeting_id]["created_at"],
    }

@app.post("/api/meetings/{meeting_id}/end")
async def end_meeting(meeting_id: str):
    if meeting_id not in meetings_db:
        return {"error": "Meeting not found"}, 404
    
    meetings_db[meeting_id]["status"] = "completed"
    meetings_db[meeting_id]["ended_at"] = now()
    
    print(f"🛑 Meeting ended: {meeting_id}")
    
    return {"meeting_id": meeting_id, "status": "completed"}

@app.get("/api/meetings")
async def list_meetings(user_id: str):
    user_meetings = [
        m for m in meetings_db.values()
        if m["user_id"] == user_id
    ]
    
    return user_meetings

@app.get("/api/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    if meeting_id not in meetings_db:
        return {"error": "Meeting not found"}, 404
    
    return meetings_db[meeting_id]

@app.get("/api/meetings/{meeting_id}/transcript")
async def get_transcript(meeting_id: str):
    if meeting_id not in transcripts_db:
        return {"error": "Meeting not found"}, 404
    
    segments = transcripts_db[meeting_id]
    full_text = " ".join(s["text"] for s in segments)
    
    return {
        "meeting_id": meeting_id,
        "full_transcript": full_text,
        "segments": segments,
        "segments_count": len(segments),
    }

# WebSocket endpoint
@app.websocket("/ws/meeting/{meeting_id}")
async def websocket_endpoint(meeting_id: str, websocket: WebSocket):
    await websocket.accept()
    
    # Add to active connections
    if meeting_id not in active_connections:
        active_connections[meeting_id] = []
    active_connections[meeting_id].append(websocket)
    
    print(f"✅ WebSocket connected: {meeting_id} (Total: {len(active_connections[meeting_id])})")
    
    # Send welcome message
    await websocket.send_text(json.dumps({
        "type": "connected",
        "message": "Connected to meeting",
        "meeting_id": meeting_id
    }))
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            
            if msg_type == "text":
                # Text transcript from Web Speech API
                text = message.get("text", "").strip()
                speaker = message.get("speaker", "Unknown")
                
                if text:
                    # Save to in-memory storage
                    timestamp = now()
                    transcript_entry = {
                        "text": text,
                        "speaker": speaker,
                        "timestamp": timestamp,
                    }
                    
                    if meeting_id not in transcripts_db:
                        transcripts_db[meeting_id] = []
                    
                    transcripts_db[meeting_id].append(transcript_entry)
                    
                    # Broadcast to all connected clients
                    response = {
                        "type": "transcript",
                        "text": text,
                        "speaker": speaker,
                        "timestamp": timestamp,
                    }
                    
                    for conn in active_connections[meeting_id]:
                        try:
                            await conn.send_text(json.dumps(response))
                        except:
                            pass
                    
                    print(f"📝 [{speaker}]: {text[:80]}...")
            
            elif msg_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    
    except WebSocketDisconnect:
        print(f"❌ WebSocket disconnected: {meeting_id}")
        if meeting_id in active_connections:
            active_connections[meeting_id].remove(websocket)
            if not active_connections[meeting_id]:
                del active_connections[meeting_id]
    
    except Exception as e:
        print(f"⚠️ WebSocket error: {e}")
        try:
            if meeting_id in active_connections:
                active_connections[meeting_id].remove(websocket)
        except:
            pass

if __name__ == "__main__":
    print("=" * 70)
    print("🎙️  AI Meeting Platform - Ultra Simple Server")
    print("=" * 70)
    print("✅ No ChromaDB - In-memory storage")
    print("✅ No Kafka - Direct WebSocket")
    print("✅ No Ollama - Pure transcription")
    print("=" * 70)
    print("🌐 Server: http://127.0.0.1:5000")
    print("🔌 WebSocket: ws://127.0.0.1:5000/ws/meeting/{meeting_id}")
    print("📊 API Docs: http://127.0.0.1:5000/docs")
    print("=" * 70)
    print()
    
    uvicorn.run(app, host="127.0.0.1", port=5000, log_level="info")
