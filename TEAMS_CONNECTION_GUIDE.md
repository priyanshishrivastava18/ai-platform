# 🎯 Teams Meeting Connection Guide

## ✅ Current Status

### Backend: Running ✓
- **URL**: http://127.0.0.1:5000
- **Status**: Active (with Whisper memory warning - using Web Speech API instead)
- **WebSocket**: ws://127.0.0.1:5000/ws/meeting/{meeting_id}

### Frontend: Starting ✓
- **URL**: http://localhost:3002 (will open automatically)
- **Dashboard**: View all meetings and live transcripts

### Chrome Extension: Ready to Load ✓
- **Location**: `extension/` folder
- **Uses**: Web Speech API (browser built-in, no server-side Whisper needed)

---

## 🚀 Quick Start: Connect Teams Meeting in 3 Steps

### Step 1: Load Chrome Extension

1. Open Chrome and go to: `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right corner)
3. Click **Load unpacked**
4. Select folder: `C:\Users\priyanshi\Downloads\ai-platform\extension`
5. You should see "AI Meeting Recorder" extension loaded

### Step 2: Join Your Teams Meeting

1. Open Microsoft Teams in Chrome browser
2. Join any meeting (or start a test meeting)
3. Make sure you're in the meeting window

### Step 3: Start Recording

1. Click the **AI Meeting Recorder** extension icon in Chrome toolbar
2. You'll see:
   - **Platform detected**: "Microsoft Teams" badge
   - **Meeting title**: Auto-filled (you can change it)
   - **Speaker name**: Enter your name
   - **API URL**: Should be `http://127.0.0.1:5000` (already set)

3. Click **Start Recording** button
4. The extension will:
   - Create a meeting in the backend
   - Connect WebSocket for live streaming
   - Start capturing audio using Web Speech API
   - Show a red recording indicator on the Teams page

5. **Speak into your microphone** - the extension captures YOUR audio (not the entire Teams meeting audio)

6. Watch the transcript appear in:
   - Extension popup (real-time)
   - Frontend dashboard at http://localhost:3002

---

## 📊 View Live Transcript

### Option 1: Extension Popup
- Keep the extension popup open
- Transcript appears in real-time with speaker names and timestamps

### Option 2: Frontend Dashboard
1. Open http://localhost:3002
2. Click on your active meeting
3. See live transcript with:
   - Speaker labels
   - Timestamps
   - Auto-scroll
   - Connection status indicator

---

## 🎤 How Audio Capture Works

### Current Implementation: Web Speech API
- **What it captures**: Your microphone input (the speaker's voice)
- **How it works**: Browser's built-in speech recognition
- **Pros**: No server-side processing, works instantly, no memory issues
- **Cons**: Only captures what you say, not other participants

### Why Not Full Teams Audio?
- Chrome's `tabCapture` API can capture tab audio, but:
  - Requires additional permissions
  - Teams may block audio capture for privacy
  - More complex setup

### For Full Meeting Audio (Advanced):
If you need to capture ALL participants:
1. Use Teams recording feature (built-in)
2. Or use virtual audio cable (VB-Cable) to route system audio
3. Or use OBS with audio routing

---

## 🔧 Troubleshooting

### "Failed to start meeting"
**Solution**: Backend is running! The error was from a previous session. Try again:
1. Refresh the frontend page
2. Click "Start Meeting" in dashboard
3. Or use the Chrome extension (recommended)

### No transcript appearing
**Check**:
1. Microphone permissions granted to Chrome
2. Speaking clearly into microphone
3. WebSocket connected (check browser console: F12)
4. Backend logs show connection: Check terminal running uvicorn

### Extension not detecting Teams
**Solution**:
1. Make sure you're on `teams.microsoft.com` URL
2. Refresh the Teams page
3. Reload the extension

### Backend Whisper error
**Not a problem!** The extension uses Web Speech API (browser-based), so server-side Whisper is not needed. The warning can be ignored.

---

## 📝 Complete Workflow

```
┌─────────────────────────────────────────────────────────────┐
│  1. Join Teams Meeting (Chrome browser)                     │
│     https://teams.microsoft.com/...                         │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  2. Click Extension → Start Recording                        │
│     - Creates meeting via API                                │
│     - Connects WebSocket                                     │
│     - Starts Web Speech API                                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  3. Speak into Microphone                                    │
│     - Browser captures your voice                            │
│     - Converts to text (Web Speech API)                      │
│     - Sends to backend via WebSocket                         │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  4. Backend Processing (ws.py)                               │
│     - Receives transcript text                               │
│     - Stores in ChromaDB                                     │
│     - Generates embeddings (Ollama)                          │
│     - Publishes to Kafka topics                              │
│     - Broadcasts to all connected clients                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  5. View Live Transcript                                     │
│     - Extension popup: Real-time display                     │
│     - Frontend: http://localhost:3002/meeting/{id}           │
│     - Auto-scroll, speaker labels, timestamps                │
└─────────────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  6. Stop Recording                                           │
│     - Click "Stop Recording" in extension                    │
│     - Meeting ends, duration calculated                      │
│     - Dashboard opens automatically                          │
└─────────────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│  7. Generate AI Summary (Optional)                           │
│     - Click "Generate Report" in dashboard                   │
│     - Ollama (llama3.2) creates summary                      │
│     - Key points, action items extracted                     │
│     - Email report to recipients                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Testing Without Teams

You can test the system without joining a Teams meeting:

### Method 1: Use Extension on Any Page
1. Open any webpage in Chrome
2. Click extension icon
3. Enter meeting title and your name
4. Click "Start Recording"
5. Speak into microphone
6. Watch transcript appear

### Method 2: Use Frontend Dashboard
1. Go to http://localhost:3002
2. Enter meeting title
3. Click "Start Meeting"
4. Open the meeting detail page
5. Use extension to connect to that meeting ID

### Method 3: Direct WebSocket Test
```javascript
// Open browser console on any page
const ws = new WebSocket('ws://127.0.0.1:5000/ws/meeting/test-123');
ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'text',
    text: 'Hello from test',
    speaker: 'Test User'
  }));
};
ws.onmessage = (e) => console.log('Received:', e.data);
```

---

## 🔐 Important Notes

### Privacy
- Extension only captures YOUR microphone input
- Does not record other Teams participants (unless you use virtual audio routing)
- All data stored locally in ChromaDB

### Performance
- Web Speech API is lightweight (no GPU/memory issues)
- Backend can handle multiple concurrent meetings
- Ollama runs locally for AI summaries

### Limitations
- Only captures the speaker using the extension
- Requires Chrome browser (Web Speech API)
- Teams must be open in Chrome (not desktop app)

---

## 📦 What's Running

### Backend Services
- **FastAPI**: REST API + WebSocket server
- **ChromaDB**: Vector database for transcripts
- **Ollama**: Local LLM for summaries (llama3.2)
- **Kafka**: Event streaming (Docker)

### Frontend
- **React**: Dashboard UI
- **WebSocket**: Live transcript updates
- **TypeScript**: Type-safe components

### Extension
- **Web Speech API**: Browser-based transcription
- **WebSocket**: Real-time communication
- **Content Script**: Recording indicator banner

---

## 🎉 You're All Set!

1. ✅ Backend running on http://127.0.0.1:5000
2. ✅ Frontend starting on http://localhost:3002
3. ✅ Extension ready to load in Chrome
4. ✅ Teams meeting connection guide complete

**Next Step**: Load the extension and start your first recording!

---

## 🆘 Need Help?

### Check Backend Logs
```powershell
# Backend terminal shows:
# - WebSocket connections
# - Transcript processing
# - Kafka events
```

### Check Frontend Console
```
F12 in browser → Console tab
Look for:
- WebSocket connection status
- API call responses
- Any error messages
```

### Check Extension Console
```
1. Go to chrome://extensions/
2. Click "Inspect views: service worker" under AI Meeting Recorder
3. Check console for errors
```

---

**Happy Recording! 🎤✨**
