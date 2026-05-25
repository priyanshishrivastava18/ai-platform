/**
 * popup.js — AI Meeting Recorder
 * 
 * Uses Web Speech API (browser built-in) for real-time transcription.
 * Sends transcript text directly to backend via WebSocket.
 * No server-side Whisper/torch needed.
 */

"use strict";

const state = {
  isRecording: false,
  meetingId: null,
  startTime: null,
  ws: null,
  recognition: null,
  timerHandle: null,
  audioSource: "mic",
};

// DOM
const startBtn = document.getElementById("startBtn");
const stopBtn = document.getElementById("stopBtn");
const statusBar = document.getElementById("statusBar");
const meetingTitleEl = document.getElementById("meetingTitle");
const speakerEl = document.getElementById("speaker");
const apiUrlEl = document.getElementById("apiUrl");
const transcriptBox = document.getElementById("transcriptBox");
const clearBtn = document.getElementById("clearBtn");
const timerDisplay = document.getElementById("timerDisplay");
const platformBadge = document.getElementById("platformBadge");
const platformName = document.getElementById("platformName");
const dashboardLink = document.getElementById("dashboardLink");
const sourceBtns = document.querySelectorAll(".source-btn");

// Load settings
chrome.storage.local.get(["apiUrl", "speaker", "audioSource"], (r) => {
  if (r.apiUrl) apiUrlEl.value = r.apiUrl;
  else apiUrlEl.value = "http://127.0.0.1:5000"; // Default to port 5000
  if (r.speaker) speakerEl.value = r.speaker;
  if (r.audioSource) setSource(r.audioSource);
});

// Detect platform
chrome.runtime.sendMessage({ type: "DETECT_PLATFORM" }, (res) => {
  if (res && res.platform && res.platform !== "web") {
    platformName.textContent = res.platform.replace("_", " ").replace(/\b\w/g, c => c.toUpperCase());
    platformBadge.classList.add("visible");
    if (!meetingTitleEl.value) {
      meetingTitleEl.value = platformName.textContent + " Meeting";
    }
  }
});

// Source selector
sourceBtns.forEach(btn => btn.addEventListener("click", () => setSource(btn.dataset.source)));
function setSource(src) {
  state.audioSource = src;
  sourceBtns.forEach(b => b.classList.toggle("active", b.dataset.source === src));
  chrome.storage.local.set({ audioSource: src });
}

clearBtn.addEventListener("click", () => {
  transcriptBox.innerHTML = '<div class="empty">Transcript will appear here...</div>';
});

startBtn.addEventListener("click", startRecording);
stopBtn.addEventListener("click", stopRecording);

async function startRecording() {
  const title = meetingTitleEl.value.trim();
  const apiUrl = apiUrlEl.value.trim().replace(/\/$/, "");
  const speaker = speakerEl.value.trim() || "Unknown Speaker";

  if (!title) { setStatus("Enter a meeting title", "error"); return; }
  chrome.storage.local.set({ apiUrl, speaker });
  setStatus("Creating meeting...", "");
  startBtn.disabled = true;

  try {
    // 1. Create meeting
    const res = await fetch(`${apiUrl}/api/meetings/start?title=${encodeURIComponent(title)}&user_id=ext_${Date.now()}`, { method: "POST" });
    if (!res.ok) throw new Error(`Server ${res.status}`);
    const data = await res.json();
    state.meetingId = data.meeting_id;
    dashboardLink.href = `http://localhost:3002/meeting/${state.meetingId}`;

    // 2. Connect WebSocket
    const wsProto = apiUrl.startsWith("https") ? "wss" : "ws";
    const wsHost = apiUrl.replace(/^https?:\/\//, "");
    const wsUrl = `${wsProto}://${wsHost}/ws/meeting/${state.meetingId}`;

    state.ws = new WebSocket(wsUrl);
    state.ws.onopen = () => setStatus(`Connected! Listening...`, "recording", true);
    state.ws.onerror = () => setStatus("WebSocket error", "error");
    state.ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data);
        if (msg.type === "transcript") appendTranscript(msg.speaker, msg.text, msg.timestamp);
      } catch (_) {}
    };

    // 3. Start Speech Recognition (Web Speech API)
    startSpeechRecognition(speaker);

    // 4. Show recording banner on page
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (tabs[0]) chrome.tabs.sendMessage(tabs[0].id, { type: "showRecordingBanner", meetingTitle: title }).catch(() => {});
    });

    state.isRecording = true;
    state.startTime = Date.now();
    stopBtn.disabled = false;
    meetingTitleEl.disabled = true;
    startTimer();

  } catch (err) {
    setStatus(`Error: ${err.message}`, "error");
    startBtn.disabled = false;
    cleanup();
  }
}

function startSpeechRecognition(speaker) {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    setStatus("Speech API not supported in this browser", "error");
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.lang = "en-US";

  recognition.onresult = (event) => {
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) {
        const text = event.results[i][0].transcript.trim();
        if (text && state.ws && state.ws.readyState === WebSocket.OPEN) {
          // Send text (not audio) to backend
          state.ws.send(JSON.stringify({
            type: "text",
            text: text,
            speaker: speaker,
          }));
        }
      }
    }
  };

  recognition.onerror = (e) => {
    if (e.error === "no-speech") return; // Normal, just no speech detected
    console.error("Speech recognition error:", e.error);
    // Auto-restart on network errors
    if (state.isRecording && e.error !== "aborted") {
      setTimeout(() => {
        if (state.isRecording) recognition.start();
      }, 500);
    }
  };

  recognition.onend = () => {
    // Auto-restart if still recording
    if (state.isRecording) {
      setTimeout(() => {
        if (state.isRecording) recognition.start();
      }, 100);
    }
  };

  recognition.start();
  state.recognition = recognition;
}

async function stopRecording() {
  if (!state.isRecording) return;
  state.isRecording = false;
  stopBtn.disabled = true;
  setStatus("Stopping...", "");

  // Hide banner
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs[0]) chrome.tabs.sendMessage(tabs[0].id, { type: "hideRecordingBanner" }).catch(() => {});
  });

  cleanup();

  // End meeting
  const apiUrl = apiUrlEl.value.trim().replace(/\/$/, "");
  try {
    await fetch(`${apiUrl}/api/meetings/${state.meetingId}/end`, { method: "POST" });
    setStatus("Meeting ended! Opening dashboard...", "success");
    setTimeout(() => {
      chrome.tabs.create({ url: `http://localhost:3002/meeting/${state.meetingId}` });
    }, 1500);
  } catch {
    setStatus("Meeting ended (server unreachable)", "success");
  }

  startBtn.disabled = false;
  meetingTitleEl.disabled = false;
  timerDisplay.textContent = "";
}

function cleanup() {
  clearInterval(state.timerHandle);
  if (state.recognition) { state.recognition.abort(); state.recognition = null; }
  if (state.ws) { state.ws.close(); state.ws = null; }
}

function startTimer() {
  clearInterval(state.timerHandle);
  state.timerHandle = setInterval(() => {
    if (!state.isRecording) { clearInterval(state.timerHandle); return; }
    const s = Math.floor((Date.now() - state.startTime) / 1000);
    const m = Math.floor(s / 60);
    timerDisplay.textContent = `${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  }, 1000);
}

function setStatus(msg, type = "", showDot = false) {
  statusBar.className = type;
  statusBar.innerHTML = showDot ? `<span class="rec-dot"></span>${msg}` : msg;
}

function appendTranscript(speaker, text, timestamp) {
  const empty = transcriptBox.querySelector(".empty");
  if (empty) empty.remove();
  const seg = document.createElement("div");
  seg.className = "seg";
  const time = timestamp ? new Date(timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
  seg.innerHTML = `<div class="spk">${escHtml(speaker)}${time ? " · " + time : ""}</div><div class="txt">${escHtml(text)}</div>`;
  transcriptBox.appendChild(seg);
  transcriptBox.scrollTop = transcriptBox.scrollHeight;
}

function escHtml(s) { return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
