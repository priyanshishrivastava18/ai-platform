"""
Kafka producer using confluent-kafka with Aiven SSL.
Topics: transcript_events, summary_events, anomaly_events, action_item_events, speaker_events
"""
from confluent_kafka import Producer
from app.config import settings
import json
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


def _build_producer() -> Producer:
    conf = {
        "bootstrap.servers": settings.KAFKA_BROKER,
    }
    if settings.KAFKA_USE_SSL:
        conf.update({
            "security.protocol":        "SSL",
            "ssl.ca.location":          settings.KAFKA_CA_FILE,
            "ssl.certificate.location": settings.KAFKA_CERT_FILE,
            "ssl.key.location":         settings.KAFKA_KEY_FILE,
        })
    return Producer(conf)


def _delivery(err, msg):
    if err:
        logger.error("Kafka delivery failed: %s", err)


class EnhancedKafkaProducerService:
    def __init__(self):
        self._producer = None

    @property
    def producer(self):
        if self._producer is None:
            self._producer = _build_producer()
        return self._producer

    def _send(self, topic: str, value: dict):
        try:
            self.producer.produce(
                topic,
                value=json.dumps(value).encode("utf-8"),
                callback=_delivery,
            )
            self.producer.poll(0)
        except Exception as e:
            logger.warning("Kafka send failed: %s", e)

    # ── transcript_events ─────────────────────────────────────────────────────
    async def send_transcript(self, meeting_id: str, text: str,
                              speaker: str = "Unknown", duration: float = 0):
        import datetime
        self._send(settings.KAFKA_TOPIC_TRANSCRIPT, {
            "meeting_id": meeting_id, "text": text,
            "speaker": speaker, "duration": duration,
            "timestamp": str(datetime.datetime.utcnow()),
        })

    # ── summary_events ────────────────────────────────────────────────────────
    async def send_summary(self, meeting_id: str, summary: Dict):
        self._send(settings.KAFKA_TOPIC_SUMMARY, {
            "meeting_id": meeting_id, "summary": summary,
        })

    # ── anomaly_events ────────────────────────────────────────────────────────
    async def send_anomaly(self, meeting_id: str, anomaly_type: str,
                           description: str, severity: str, details: Dict):
        self._send(settings.KAFKA_TOPIC_ANOMALY, {
            "meeting_id": meeting_id, "anomaly_type": anomaly_type,
            "description": description, "severity": severity, "details": details,
        })

    # ── action_item_events ────────────────────────────────────────────────────
    async def send_action_item(self, meeting_id: str, item: str,
                               owner: str, priority: str = "medium"):
        self._send(settings.KAFKA_TOPIC_ACTION_ITEMS, {
            "meeting_id": meeting_id, "item": item,
            "owner": owner, "priority": priority,
        })

    # ── speaker_events ────────────────────────────────────────────────────────
    async def send_speaker_event(self, meeting_id: str, speaker_name: str,
                                 speaking_time: float, segment_count: int,
                                 total_words: int, engagement_score: float):
        self._send(settings.KAFKA_TOPIC_SPEAKER, {
            "meeting_id": meeting_id, "speaker_name": speaker_name,
            "speaking_time": speaking_time, "segment_count": segment_count,
            "total_words": total_words, "engagement_score": engagement_score,
        })

    def close(self):
        if self._producer:
            self._producer.flush()


kafka_producer = EnhancedKafkaProducerService()
