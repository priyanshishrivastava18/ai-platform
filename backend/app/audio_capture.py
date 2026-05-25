"""
Real-time audio capture service
Captures microphone / VB-CABLE audio
and streams chunks for Whisper transcription
"""

import sounddevice as sd
import soundfile as sf
import numpy as np
import queue
import asyncio
import io
import wave
import logging

from services.transcription import transcription_service

logger = logging.getLogger(__name__)

# Audio settings
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION = 5  # seconds

# Select your device id
# Replace after checking sd.query_devices()
DEVICE_ID = 18

audio_queue = queue.Queue()


class AudioCaptureService:

    def __init__(self):
        self.is_recording = False

    def audio_callback(self, indata, frames, time, status):

        if status:
            logger.warning(status)

        audio_queue.put(indata.copy())

    async def start_recording(self):

        logger.info("Starting audio capture...")

        self.is_recording = True

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            callback=self.audio_callback,
            device=DEVICE_ID,
            dtype='float32'
        ):

            logger.info("Audio stream started")

            chunk_frames = []

            while self.is_recording:

                try:
                    audio_data = audio_queue.get(timeout=1)

                    chunk_frames.append(audio_data)

                    current_duration = (
                        len(chunk_frames) *
                        len(audio_data)
                    ) / SAMPLE_RATE

                    if current_duration >= CHUNK_DURATION:

                        combined_audio = np.concatenate(
                            chunk_frames,
                            axis=0
                        )

                        wav_bytes = self.convert_to_wav(
                            combined_audio
                        )

                        transcript = await transcription_service.transcribe_audio_stream(
                            wav_bytes
                        )

                        if transcript.strip():
                            logger.info(f"Transcript: {transcript}")

                            print("\n📝 Transcript:")
                            print(transcript)

                        chunk_frames = []

                except queue.Empty:
                    continue

                except Exception as e:
                    logger.error(f"Audio processing error: {e}")

    def stop_recording(self):

        logger.info("Stopping recording...")
        self.is_recording = False

    def convert_to_wav(self, audio_array):

        buffer = io.BytesIO()

        with wave.open(buffer, 'wb') as wf:

            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)

            audio_int16 = (
                audio_array * 32767
            ).astype(np.int16)

            wf.writeframes(audio_int16.tobytes())

        buffer.seek(0)

        return buffer.read()


audio_capture_service = AudioCaptureService()


async def main():

    try:
        await audio_capture_service.start_recording()

    except KeyboardInterrupt:
        audio_capture_service.stop_recording()
        print("\nRecording stopped")


if __name__ == "__main__":

    asyncio.run(main())