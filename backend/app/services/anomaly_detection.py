from typing import List, Dict
import numpy as np
from app.config import settings

class AnomalyDetectionService:
    def __init__(self):
        """Initialize anomaly detection"""
        self.sentiment_threshold = settings.SENTIMENT_THRESHOLD
        self.anomaly_threshold = settings.ANOMALY_THRESHOLD
    
    async def detect_sentiment_anomalies(self, sentiments: List[float]) -> List[Dict]:
        """
        Detect anomalous sentiment spikes in conversation
        Returns list of anomaly timestamps/indices
        """
        if len(sentiments) < 3:
            return []
        
        sentiments = np.array(sentiments)
        mean = np.mean(sentiments)
        std = np.std(sentiments)
        
        anomalies = []
        for i, sentiment in enumerate(sentiments):
            z_score = abs((sentiment - mean) / std) if std > 0 else 0
            
            # Flag if z-score > 2 (more than 2 std devs from mean)
            if z_score > 2 and abs(sentiment - mean) > self.sentiment_threshold:
                anomalies.append({
                    "index": i,
                    "sentiment_score": float(sentiment),
                    "z_score": float(z_score),
                    "type": "negative_spike" if sentiment < mean else "positive_spike",
                    "severity": "high" if z_score > 3 else "medium"
                })
        
        return anomalies
    
    async def detect_silence_anomalies(self, speaking_times: List[float], threshold_seconds: float = 30) -> List[Dict]:
        """
        Detect unusual silences or gaps in conversation
        """
        anomalies = []
        for i, duration in enumerate(speaking_times):
            if duration < threshold_seconds:
                anomalies.append({
                    "index": i,
                    "duration_seconds": float(duration),
                    "type": "short_segment",
                    "severity": "low" if duration > 10 else "medium"
                })
        
        return anomalies
    
    async def detect_speaker_anomalies(self, speaker_stats: Dict) -> List[Dict]:
        """
        Detect unusual speaker patterns
        - Very quiet speakers
        - Very dominant speakers
        - Sudden speaker changes
        """
        anomalies = []
        speakers = speaker_stats.get("speakers", [])
        
        if not speakers:
            return anomalies
        
        speaking_times = [s["speaking_time_seconds"] for s in speakers]
        mean_time = np.mean(speaking_times)
        std_time = np.std(speaking_times)
        
        for speaker in speakers:
            time = speaker["speaking_time_seconds"]
            z_score = abs((time - mean_time) / std_time) if std_time > 0 else 0
            
            if z_score > 2:
                anomaly_type = "dominant_speaker" if time > mean_time else "quiet_speaker"
                anomalies.append({
                    "speaker": speaker["name"],
                    "speaking_time": time,
                    "z_score": float(z_score),
                    "type": anomaly_type,
                    "severity": "medium"
                })
        
        return anomalies
    
    async def detect_topic_anomalies(self, topics: List[Dict]) -> List[Dict]:
        """
        Detect unusual topic patterns
        - Very short topics
        - Rapid topic changes
        - Unclear/dispersed topics
        """
        anomalies = []
        
        if not topics:
            return anomalies
        
        doc_counts = [t.get("document_count", 0) for t in topics]
        mean_count = np.mean(doc_counts)
        std_count = np.std(doc_counts)
        
        for topic in topics:
            count = topic.get("document_count", 0)
            z_score = abs((count - mean_count) / std_count) if std_count > 0 else 0
            
            if z_score > 1.5:
                anomaly_type = "dominant_topic" if count > mean_count else "sparse_topic"
                anomalies.append({
                    "topic": topic.get("label", "Unknown"),
                    "document_count": count,
                    "z_score": float(z_score),
                    "type": anomaly_type,
                    "severity": "low"
                })
        
        return anomalies
    
    async def detect_all_anomalies(self, 
                                   sentiments: List[float] = None,
                                   speaking_times: List[float] = None,
                                   speaker_stats: Dict = None,
                                   topics: List[Dict] = None) -> Dict:
        """
        Comprehensive anomaly detection across all metrics
        """
        all_anomalies = {
            "sentiment_anomalies": [],
            "silence_anomalies": [],
            "speaker_anomalies": [],
            "topic_anomalies": [],
            "total_anomalies": 0,
            "severity_distribution": {"high": 0, "medium": 0, "low": 0}
        }
        
        if sentiments:
            all_anomalies["sentiment_anomalies"] = await self.detect_sentiment_anomalies(sentiments)
        
        if speaking_times:
            all_anomalies["silence_anomalies"] = await self.detect_silence_anomalies(speaking_times)
        
        if speaker_stats:
            all_anomalies["speaker_anomalies"] = await self.detect_speaker_anomalies(speaker_stats)
        
        if topics:
            all_anomalies["topic_anomalies"] = await self.detect_topic_anomalies(topics)
        
        # Count total anomalies and calculate severity distribution
        all_anomaly_lists = [
            all_anomalies["sentiment_anomalies"],
            all_anomalies["silence_anomalies"],
            all_anomalies["speaker_anomalies"],
            all_anomalies["topic_anomalies"]
        ]
        
        all_items = []
        for anomaly_list in all_anomaly_lists:
            all_items.extend(anomaly_list)
        
        all_anomalies["total_anomalies"] = len(all_items)
        
        for item in all_items:
            severity = item.get("severity", "low")
            all_anomalies["severity_distribution"][severity] += 1
        
        return all_anomalies

# Singleton instance
anomaly_detection_service = AnomalyDetectionService()
