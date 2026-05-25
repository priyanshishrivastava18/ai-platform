import os
from dotenv import load_dotenv

# Load backend/.env first, then root .env
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", "..", ".env"))

class Settings:
    # Kafka (local Docker or Aiven with SSL)
    KAFKA_BROKER    = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_CA_FILE   = os.getenv("KAFKA_CA_FILE", "")
    KAFKA_CERT_FILE = os.getenv("KAFKA_CERT_FILE", "")
    KAFKA_KEY_FILE  = os.getenv("KAFKA_KEY_FILE", "")
    # SSL only when all 3 cert env vars are set AND files exist
    KAFKA_USE_SSL   = bool(
        os.getenv("KAFKA_CA_FILE") and
        os.getenv("KAFKA_CERT_FILE") and
        os.getenv("KAFKA_KEY_FILE") and
        os.path.isfile(os.getenv("KAFKA_CA_FILE", ""))
    )
    
    # Kafka Topics (only these 5 exist on Aiven)
    KAFKA_TOPIC_TRANSCRIPT   = "transcript_events"
    KAFKA_TOPIC_SUMMARY      = "summary_events"
    KAFKA_TOPIC_ANOMALY      = "anomaly_events"
    KAFKA_TOPIC_ACTION_ITEMS = "action_item_events"
    KAFKA_TOPIC_SPEAKER      = "speaker_events"

    # Ollama (Free local LLM + embeddings)
    OLLAMA_BASE_URL    = os.getenv("OLLAMA_BASE_URL",    "http://localhost:11434")
    OLLAMA_MODEL       = os.getenv("OLLAMA_MODEL",       "llama3.2")
    OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

    # Email
    SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
    
    # ChromaDB
    CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")

    # Analytics
    MIN_SPEAKER_CONFIDENCE = float(os.getenv("MIN_SPEAKER_CONFIDENCE", 0.5))
    SENTIMENT_THRESHOLD = float(os.getenv("SENTIMENT_THRESHOLD", 0.6))
    ANOMALY_THRESHOLD = float(os.getenv("ANOMALY_THRESHOLD", 0.7))
    
    # App
    APP_NAME = "AI Meeting Platform"
    DEBUG = os.getenv("DEBUG", "False") == "True"

settings = Settings()

