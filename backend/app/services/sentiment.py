from transformers import pipeline
import numpy as np
from typing import List, Dict

class SentimentAnalysisService:
    def __init__(self):
        """Initialize sentiment analysis with transformers"""
        self.sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="distilbert-base-uncased-finetuned-sst-2-english",
            device=-1  # CPU, use 0 for GPU
        )
    
    async def analyze_sentiment(self, text: str) -> Dict:
        """
        Analyze sentiment of text
        Returns: {"label": "POSITIVE|NEGATIVE", "score": 0.0-1.0}
        """
        try:
            result = self.sentiment_pipeline(text[:512])  # Limit to 512 tokens
            return {
                "label": result[0]["label"],
                "score": float(result[0]["score"]),
                "text_length": len(text)
            }
        except Exception as e:
            return {
                "label": "NEUTRAL",
                "score": 0.5,
                "error": str(e)
            }
    
    async def analyze_sentiment_batch(self, texts: List[str]) -> List[Dict]:
        """Analyze multiple texts in batch"""
        results = []
        for text in texts:
            result = await self.analyze_sentiment(text)
            results.append(result)
        return results
    
    def get_overall_sentiment(self, sentiments: List[Dict]) -> Dict:
        """Calculate overall sentiment for meeting"""
        if not sentiments:
            return {"label": "NEUTRAL", "average_score": 0.5}
        
        positive_count = sum(1 for s in sentiments if s.get("label") == "POSITIVE")
        negative_count = sum(1 for s in sentiments if s.get("label") == "NEGATIVE")
        scores = [s.get("score", 0.5) for s in sentiments]
        
        average_score = np.mean(scores)
        total = len(sentiments)
        
        return {
            "label": "POSITIVE" if average_score > 0.6 else "NEGATIVE" if average_score < 0.4 else "NEUTRAL",
            "average_score": float(average_score),
            "positive_percentage": float(positive_count / total * 100),
            "negative_percentage": float(negative_count / total * 100),
            "neutral_percentage": float((total - positive_count - negative_count) / total * 100),
            "total_segments": total
        }

# Singleton instance
sentiment_service = SentimentAnalysisService()
