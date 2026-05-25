"""
Direct Teams Audio Capture Script
Captures system audio (VB Cable) and sends to backend for transcription
"""
import pyaudio
import wave
import requests
import json
import websocket
import threading
import time
from datetime import datetime

# Configuration
API_URL = "http://127.0.0.1:5000"
MEETING_TITLE = "Teams Meeting - Python Capture"
SPEAKER_NAME = "System Audio"

# Audio settings
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 2  # Stereo
RATE = 44100  # Sample rate

class TeamsAudioCapture:
    def __init__(self):
        self.meeting_id = None
        self.ws = None
        self.is_recording = False
        self.audio = pyaudio.PyAudio()
        self.stream = None
        
    def list_audio_devices(self):
        """List all available audio input devices"""
        print("\n" + "="*60)
        print("Available Audio Input Devices:")
        print("="*60)
        
        for i in range(self.audio.get_device_count()):
            info = self.audio.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                print(f"{i}: {info['name']}")
                print(f"   Channels: {info['maxInputChannels']}, Rate: {int(info['defaultSampleRate'])}")
        
        print("="*60)
        
    def create_meeting(self):
        """Create a new meeting via API"""
        try:
            response = requests.post(
                f"{API_URL}/api/meetings/start",
                params={
                    "title": MEETING_TITLE,
                    "user_id": f"python_{int(time.time())}"
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                self.meeting_id = data['meeting_id']
                print(f"✅ Meeting created: {self.meeting_id}")
                return True
            else:
                print(f"❌ Failed to create meeting: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Error creating meeting: {e}")
            return False
    
    def connect_websocket(self):
        """Connect to WebSocket for real-time transcription"""
        try:
            ws_url = f"ws://127.0.0.1:5000/ws/meeting/{self.meeting_id}"
            self.ws = websocket.WebSocketApp(
                ws_url,
                on_message=self.on_message,
                on_error=self.on_error,
                on_close=self.on_close,
                on_open=self.on_open
            )
            
            # Run WebSocket in separate thread
            ws_thread = threading.Thread(target=self.ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()
            
            time.sleep(1)  # Wait for connection
            return True
            
        except Exception as e:
            print(f"❌ WebSocket error: {e}")
            return False
    
    def on_open(self, ws):
        print("✅ WebSocket connected")
    
    def on_message(self, ws, message):
        data = json.loads(message)
        if data.get('type') == 'transcript':
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"\n📝 [{timestamp}] {data['speaker']}: {data['text']}")
    
    def on_error(self, ws, error):
        print(f"⚠️ WebSocket error: {error}")
    
    def on_close(self, ws, close_status_code, close_msg):
        print("❌ WebSocket closed")
    
    def send_text(self, text):
        """Send transcribed text to backend"""
        if self.ws and self.ws.sock and self.ws.sock.connected:
            message = {
                "type": "text",
                "text": text,
                "speaker": SPEAKER_NAME
            }
            self.ws.send(json.dumps(message))
    
    def start_recording(self, device_index=None):
        """Start capturing audio"""
        try:
            print("\n🎤 Starting audio capture...")
            
            # Open audio stream
            self.stream = self.audio.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=CHUNK
            )
            
            self.is_recording = True
            print("✅ Recording started! Press Ctrl+C to stop.")
            print("="*60)
            
            # Capture audio chunks
            frames = []
            chunk_duration = 5  # seconds
            chunks_per_segment = int(RATE / CHUNK * chunk_duration)
            
            while self.is_recording:
                try:
                    data = self.stream.read(CHUNK, exception_on_overflow=False)
                    frames.append(data)
                    
                    # Every 5 seconds, you could process audio here
                    # For now, we're using Web Speech API in browser
                    # This is just capturing raw audio
                    
                    if len(frames) >= chunks_per_segment:
                        # Could send audio to transcription service here
                        # For now, just reset frames
                        frames = []
                        
                except KeyboardInterrupt:
                    break
                except Exception as e:
                    print(f"⚠️ Audio capture error: {e}")
                    
        except Exception as e:
            print(f"❌ Failed to start recording: {e}")
    
    def stop_recording(self):
        """Stop recording and cleanup"""
        print("\n🛑 Stopping recording...")
        self.is_recording = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        if self.ws:
            self.ws.close()
        
        # End meeting
        if self.meeting_id:
            try:
                requests.post(f"{API_URL}/api/meetings/{self.meeting_id}/end")
                print("✅ Meeting ended")
            except:
                pass
        
        self.audio.terminate()
        print("✅ Cleanup complete")

def main():
    print("="*60)
    print("🎙️  Teams Audio Capture - Python Script")
    print("="*60)
    
    capture = TeamsAudioCapture()
    
    # List available devices
    capture.list_audio_devices()
    
    # Ask user to select device
    print("\nSelect audio input device:")
    print("- For VB Cable: Look for 'CABLE Output' or 'VB-Audio'")
    print("- For Microphone: Look for your mic name")
    
    try:
        device_index = int(input("\nEnter device number: "))
    except:
        device_index = None
        print("Using default device")
    
    # Create meeting
    if not capture.create_meeting():
        return
    
    # Connect WebSocket
    if not capture.connect_websocket():
        return
    
    # Start recording
    try:
        capture.start_recording(device_index)
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
    finally:
        capture.stop_recording()

if __name__ == "__main__":
    main()
