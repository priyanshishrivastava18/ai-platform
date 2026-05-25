"""
Kafka consumers using confluent-kafka with Aiven SSL.
Topics: transcript_events, summary_events, anomaly_events, action_item_events, speaker_events
"""
from confluent_kafka import Consumer, KafkaError
from app.config import settings
import json
import asyncio
import threading
import logging
from app.models import ChromaStore
from app.services.embedding import embedding_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _consumer_conf(group_id: str) -> dict:
    conf = {
        "bootstrap.servers":  settings.KAFKA_BROKER,
        "group.id":           group_id,
        "auto.offset.reset":  "earliest",
        "enable.auto.commit": True,
    }
    if settings.KAFKA_USE_SSL:
        conf.update({
            "security.protocol":        "SSL",
            "ssl.ca.location":          settings.KAFKA_CA_FILE,
            "ssl.certificate.location": settings.KAFKA_CERT_FILE,
            "ssl.key.location":         settings.KAFKA_KEY_FILE,
        })
    return conf


class EnhancedKafkaConsumerService:
    def __init__(self):
        self.running = False
        self.threads = []

    def _consume_loop(self, topic: str, group_id: str, handler):
        try:
            c = Consumer(_consumer_conf(group_id))
            c.subscribe([topic])
        except Exception as e:
            logger.error("Failed to create consumer for %s: %s", topic, e)
            return
        logger.info("Consumer started: topic=%s", topic)
        try:
            while self.running:
                msg = c.poll(timeout=1.0)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() != KafkaError._PARTITION_EOF:
                        logger.error("Kafka error: %s", msg.error())
                    continue
                try:
                    data = json.loads(msg.value().decode("utf-8"))
                    handler(data)
                except Exception as e:
                    logger.error("Handler error on %s: %s", topic, e)
        except Exception as e:
            logger.error("Consumer loop error %s: %s", topic, e)
        finally:
            c.close()
            logger.info("Consumer stopped: topic=%s", topic)

    # ── Handlers ──────────────────────────────────────────────────────────────

    def _handle_transcript(self, data: dict):
        meeting_id = data["meeting_id"]
        text       = data["text"]
        speaker    = data.get("speaker", "Unknown")
        duration   = data.get("duration", 0.0)
        ChromaStore.add_transcript(meeting_id=meeting_id, text=text,
                                   speaker=speaker, duration=duration)
        asyncio.run(embedding_service.store_transcript(
            meeting_id=meeting_id, transcript_text=text, speaker=speaker))
        logger.info("✓ Transcript: %s | %s", meeting_id, speaker)

    def _handle_summary(self, data: dict):
        summary = data.get("summary", {})
        ChromaStore.upsert_summary(
            meeting_id=data["meeting_id"],
            summary_text=summary.get("executive_summary", ""),
            key_points=summary.get("key_points", []),
            action_items=summary.get("action_items", []),
        )
        logger.info("✓ Summary: %s", data["meeting_id"])

    def _handle_anomaly(self, data: dict):
        ChromaStore.add_anomaly(
            meeting_id=data["meeting_id"],
            anomaly_type=data.get("anomaly_type", "unknown"),
            description=data.get("description", ""),
            severity=data.get("severity", "low"),
            details=data.get("details", {}),
        )
        logger.info("✓ Anomaly: %s", data["meeting_id"])

    def _handle_action_item(self, data: dict):
        # Store action items as part of meeting data
        logger.info("✓ Action Item: %s | %s", data["meeting_id"], data.get("item"))

    def _handle_speaker(self, data: dict):
        ChromaStore.add_speaker_stat(
            meeting_id=data["meeting_id"],
            speaker_name=data.get("speaker_name", "Unknown"),
            speaking_time=data.get("speaking_time", 0),
            speaking_pct=0,
            segment_count=data.get("segment_count", 0),
            avg_sentiment=0.5,
            total_words=data.get("total_words", 0),
            engagement_score=data.get("engagement_score", 0),
        )
        logger.info("✓ Speaker: %s | %s", data["meeting_id"], data.get("speaker_name"))

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self):
        if self.running:
            return
        self.running = True
        consumers = [
            (settings.KAFKA_TOPIC_TRANSCRIPT,   "ai-transcript",   self._handle_transcript),
            (settings.KAFKA_TOPIC_SUMMARY,      "ai-summary",      self._handle_summary),
            (settings.KAFKA_TOPIC_ANOMALY,      "ai-anomaly",      self._handle_anomaly),
            (settings.KAFKA_TOPIC_ACTION_ITEMS, "ai-action-items", self._handle_action_item),
            (settings.KAFKA_TOPIC_SPEAKER,      "ai-speaker",      self._handle_speaker),
        ]
        for topic, group, handler in consumers:
            t = threading.Thread(
                target=self._consume_loop,
                args=(topic, group, handler),
                daemon=True,
                name=f"Consumer-{topic}",
            )
            t.start()
            self.threads.append(t)
            logger.info("Started consumer: %s", topic)

    def stop(self):
        self.running = False
        for t in self.threads:
            t.join(timeout=5)
        logger.info("All consumers stopped")


kafka_consumer = EnhancedKafkaConsumerService()
