from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
import numpy as np
from typing import List, Dict
import json

class TopicClusteringService:
    def __init__(self, n_topics: int = 5):
        """Initialize topic clustering"""
        self.n_topics = n_topics
        self.vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        self.kmeans = None
        self.topics = {}
    
    async def cluster_topics(self, texts: List[str]) -> Dict:
        """
        Cluster texts into topics using TF-IDF + KMeans
        Returns: {"topics": [...], "keywords": [...]}
        """
        if len(texts) < self.n_topics:
            return {
                "topics": [{"id": i, "label": f"Topic {i+1}", "documents": [texts[i] if i < len(texts) else ""]} 
                          for i in range(len(texts))],
                "keywords": []
            }
        
        try:
            # Vectorize texts
            tfidf_matrix = self.vectorizer.fit_transform(texts)
            
            # Cluster
            self.kmeans = KMeans(n_clusters=min(self.n_topics, len(texts)), random_state=42, n_init=10)
            labels = self.kmeans.fit_predict(tfidf_matrix)
            
            # Extract topics and keywords
            topics = []
            feature_names = self.vectorizer.get_feature_names_out()
            
            for i in range(len(set(labels))):
                # Get top keywords for this topic
                center = self.kmeans.cluster_centers_[i]
                top_indices = center.argsort()[-5:][::-1]
                keywords = [feature_names[idx] for idx in top_indices]
                
                # Get documents in this topic
                doc_indices = np.where(labels == i)[0]
                documents = [texts[idx] for idx in doc_indices[:3]]  # Top 3 docs
                
                topics.append({
                    "id": i,
                    "label": " + ".join(keywords[:2]).title(),
                    "keywords": keywords,
                    "document_count": len(doc_indices),
                    "sample_documents": documents
                })
            
            return {
                "topics": topics,
                "total_documents": len(texts),
                "cluster_distribution": self._get_distribution(labels)
            }
        
        except Exception as e:
            return {
                "error": str(e),
                "topics": [],
                "keywords": []
            }
    
    def _get_distribution(self, labels):
        """Get distribution of documents across clusters"""
        from collections import Counter
        dist = Counter(labels)
        return {f"topic_{k}": v for k, v in dict(dist).items()}
    
    async def get_topic_timeline(self, texts_with_timestamps: List[Dict]) -> List[Dict]:
        """
        Get topics over time
        Input: [{"text": "...", "timestamp": "..."}]
        """
        if not texts_with_timestamps:
            return []
        
        try:
            texts = [item["text"] for item in texts_with_timestamps]
            result = await self.cluster_topics(texts)
            
            timeline = []
            for item, topic_id in zip(texts_with_timestamps, self.kmeans.labels_):
                timeline.append({
                    "timestamp": item["timestamp"],
                    "text": item["text"],
                    "topic_id": int(topic_id)
                })
            
            return timeline
        except Exception as e:
            return []

# Singleton instance
topic_clustering_service = TopicClusteringService(n_topics=5)
