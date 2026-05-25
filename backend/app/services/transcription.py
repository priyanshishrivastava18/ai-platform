"""
Transcription service for AI Meeting Platform
"""

import tempfile
import os
import logging
import asyncio

logger = logging.getLogger(__name__)

# Load Whisper model
try:
    import whisper

    logger.info("Loading Whisper model...")
    _model = whisper.load_model("base")

    _WHISPER_AVAILABLE = True
    logger.info("Whisper model loaded successfully")

except Exception as e:
    _model = None
    _WHISPER_AVAILABLE = False
    logger.warning(f"Whisper not available: {e}")


class TranscriptionService:

    async def transcribe_audio(self, audio_data: bytes) -> dict:

        if not _WHISPER_AVAILABLE:
            return {
                "text": "[Whisper not installed]",
                "language": "en",
                "segments": []
            }

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".wav"
            ) as temp_audio:

                temp_audio.write(audio_data)
                temp_path = temp_audio.name

            # Run blocking Whisper call in thread
            result = await asyncio.to_thread(
                _model.transcribe,
                temp_path,
                language="en",
                fp16=False
            )

            return {
                "text": result.get("text", "").strip(),
                "language": result.get("language", "en"),
                "segments": result.get("segments", [])
            }

        except Exception as e:
            logger.error(f"Transcription error: {e}")

            return {
                "error": str(e),
                "text": "",
                "language": "en",
                "segments": []
            }

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)

    async def transcribe_audio_stream(self, audio_chunk: bytes) -> str:

        if not _WHISPER_AVAILABLE:
            return ""

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".wav"
            ) as temp_audio:

                temp_audio.write(audio_chunk)
                temp_path = temp_audio.name

            result = await asyncio.to_thread(
                _model.transcribe,
                temp_path,
                language="en",
                fp16=False
            )

            text = result.get("text", "").strip()

            logger.info(f"Transcript: {text}")

            return text

        except Exception as e:
            logger.error(f"Streaming transcription error: {e}")
            return ""

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


transcription_service = TranscriptionService()