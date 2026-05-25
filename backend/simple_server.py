"""
Simple Meeting Transcription Server
No Kafka, No Ollama - Just WebSocket + ChromaDB
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import uuid
import json
from datetime import datetime
from typing import Dict, List
import chromadb

# Initialize ChromaDB with no embedding function (we'll handle embeddings separately)
from chromadb.config import Settings as ChromaSettings

chroma_client = chromadb.PersistentClient(
    path="./chroma_db",
    settings=ChromaSettings(anonymized_telemetry=False)
)

# In-memory storage for active connections
active_connections: Dict[str, List[WebSocket]] = {}

app = FastAPI(title="AI Meeting Platform - Simple")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper functions
def get_collection(name: str):
    """Get or create collection without embeddings (store text only)"""
    from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
    
    # Use a simple embedding function that doesn't require onnxruntime
    class SimpleEmbedding(DefaultEmbeddingFunction):
        def __call__(self, input):
            # Return dummy embeddings (just for storage, not for search)
            return [[0.0] * 384 for _ in input]
    
    return chroma_client.get_or_create_collection(
        name=name,
        embedding_function=SimpleEmbedding()
    )

def now():
    return datetime.utcnow().isoformat()

# Routes
@app.get("/")
def home():
    return {"message": "AI Meeting Platform Running", "version": "Simple 1.0"}

@app.post("/api/meetings/start")
async def start_meeting(title: str, user_id: str):
    meeting_id = str(uuid.uuid4())
    col = get_collection("meetings")
    
    meta = {
        "title": title,
        "user_id": user_id,
        "status": "active",
        "created_at": now(),
    }
    
    col.add(ids=[meeting_id], documents=[title], metadatas=[meta])
    
    return {
        "meeting_id": meeting_id,
        "title": title,
        "status": "active",
        "created_at": meta["created_at"],
    }

@app.post("/api/meetings/{meeting_id}/end")
async def end_meeting(meeting_id: str):
    col = get_collection("meetings")
    res = col.get(ids=[meeting_id])
    
    if not res["ids"]:
        return {"error": "Meeting not found"}, 404
    
    meta = res["metadatas"][0]
    meta["status"] = "completed"
    meta["ended_at"] = now()
    
    col.update(ids=[meeting_id], metadatas=[meta])
    
    return {"meeting_id": meeting_id, "status": "completed"}

@app.get("/api/meetings")
async def list_meetings(user_id: str):
    col = get_collection("meetings")
    res = col.get(where={"user_id": user_id})
    
    meetings = []
    for i, meta in zip(res["ids"], res["metadatas"]):
        meetings.append({
            "id": i,
            "title": meta.get("title", ""),
            "status": meta.get("status", ""),
            "created_at": meta.get("created_at", ""),
        })
    
    return meetings

@app.get("/api/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    col = get_collection("meetings")
    res = col.get(ids=[meeting_id])
    
    if not res["ids"]:
        return {"error": "Meeting not found"}, 404
    
    meta = res["metadatas"][0]
    return {
        "id": meeting_id,
        "title": meta.get("title", ""),
        "status": meta.get("status", ""),
        "created_at": meta.get("created_at", ""),
        "ended_at": meta.get("ended_at", ""),
    }

@app.get("/api/meetings/{meeting_id}/transcript")
async def get_transcript(meeting_id: str):
    col = get_collection("transcripts")
    res = col.get(where={"meeting_id": meeting_id})
    
    segments = []
    for doc, meta in zip(res["documents"], res["metadatas"]):
        segments.append({
            "text": doc,
            "speaker": meta.get("speaker", "Unknown"),
            "timestamp": meta.get("timestamp", ""),
        })
    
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
    
    print(f"✅ WebSocket connected: {meeting_id}")
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type")
            
            if msg_type == "text":
                # Text transcript from Web Speech API
                text = message.get("text", "")
                speaker = message.get("speaker", "Unknown")
                
                if text.strip():
                    # Save to ChromaDB
                    col = get_collection("transcripts")
                    tid = str(uuid.uuid4())
                    meta = {
                        "meeting_id": meeting_id,
                        "speaker": speaker,
                        "timestamp": now(),
                    }
                    col.add(ids=[tid], documents=[text], metadatas=[meta])
                    
                    # Broadcast to all connected clients
                    response = {
                        "type": "transcript",
                        "text": text,
                        "speaker": speaker,
                        "timestamp": meta["timestamp"],
                    }
                    
                    for conn in active_connections[meeting_id]:
                        try:
                            await conn.send_text(json.dumps(response))
                        except:
                            pass
                    
                    print(f"📝 [{speaker}]: {text[:50]}...")
            
            elif msg_type == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    
    except WebSocketDisconnect:
        print(f"❌ WebSocket disconnected: {meeting_id}")
        active_connections[meeting_id].remove(websocket)
        if not active_connections[meeting_id]:
            del active_connections[meeting_id]
    
    except Exception as e:
        print(f"⚠️ WebSocket error: {e}")
        try:
            active_connections[meeting_id].remove(websocket)
        except:
            pass

if __name__ == "__main__":
    print("=" * 60)
    print("🎙️  AI Meeting Platform - Simple Server")
    print("=" * 60)
    print("✅ No Kafka required")
    print("✅ No Ollama required")
    print("✅ Direct WebSocket + ChromaDB")
    print("=" * 60)
    print("🌐 Server: http://127.0.0.1:5000")
    print("🔌 WebSocket: ws://127.0.0.1:5000/ws/meeting/{meeting_id}")
    print("=" * 60)
    
    uvicorn.run(app, host="127.0.0.1", port=5000, log_level="info")
