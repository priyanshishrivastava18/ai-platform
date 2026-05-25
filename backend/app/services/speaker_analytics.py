from typing import List, Dict
from collections import defaultdict, Counter
import json

class SpeakerAnalyticsService:
    def __init__(self):
        """Initialize speaker analytics"""
        self.speakers_data = defaultdict(lambda: {
            "total_speaking_time": 0,
            "segment_count": 0,
            "sentences": [],
            "sentiment_scores": []
        })
    
    async def track_speaker(self, speaker: str, duration: float, text: str, sentiment_score: float = 0.5):
        """Track speaker metrics"""
        self.speakers_data[speaker]["total_speaking_time"] += duration
        self.speakers_data[speaker]["segment_count"] += 1
        self.speakers_data[speaker]["sentences"].append(text)
        self.speakers_data[speaker]["sentiment_scores"].append(sentiment_score)
    
    async def get_speaker_stats(self, meeting_id: str) -> Dict:
        """Get detailed speaker statistics"""
        if not self.speakers_data:
            return {"speakers": [], "total_speakers": 0}
        
        total_time = sum(data["total_speaking_time"] for data in self.speakers_data.values())
        
        speakers = []
        for speaker, data in self.speakers_data.items():
            avg_sentiment = sum(data["sentiment_scores"]) / len(data["sentiment_scores"]) if data["sentiment_scores"] else 0.5
            
            speakers.append({
                "name": speaker,
                "speaking_time_seconds": data["total_speaking_time"],
                "speaking_percentage": (data["total_speaking_time"] / total_time * 100) if total_time > 0 else 0,
                "segment_count": data["segment_count"],
                "average_sentiment": round(avg_sentiment, 3),
                "total_words": sum(len(s.split()) for s in data["sentences"])
            })
        
        # Sort by speaking time
        speakers.sort(key=lambda x: x["speaking_time_seconds"], reverse=True)
        
        return {
            "speakers": speakers,
            "total_speakers": len(speakers),
            "total_speaking_time": total_time,
            "top_speaker": speakers[0]["name"] if speakers else None
        }
    
    async def get_speaker_engagement(self) -> Dict:
        """Calculate speaker engagement metrics"""
        if not self.speakers_data:
            return {}
        
        engagement_scores = {}
        for speaker, data in self.speakers_data.items():
            # Engagement = segment frequency + speaking time + sentiment
            segment_freq = data["segment_count"]
            avg_sentiment = sum(data["sentiment_scores"]) / len(data["sentiment_scores"]) if data["sentiment_scores"] else 0.5
            
            engagement = (segment_freq * 0.4) + (data["total_speaking_time"] * 0.3) + (avg_sentiment * 100 * 0.3)
            engagement_scores[speaker] = round(engagement, 2)
        
        return engagement_scores
    
    def clear_meeting_data(self):
        """Clear data for next meeting"""
        self.speakers_data.clear()

# Singleton instance
speaker_analytics_service = SpeakerAnalyticsService()
