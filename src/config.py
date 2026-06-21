"""Configuration management using pydantic-settings"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False

    # Social Platform APIs
    TWITTER_BEARER_TOKEN: Optional[str] = None
    LINKEDIN_API_KEY: Optional[str] = None
    REDDIT_CLIENT_ID: Optional[str] = None
    REDDIT_CLIENT_SECRET: Optional[str] = None
    INSTAGRAM_ACCESS_TOKEN: Optional[str] = None
    FACEBOOK_ACCESS_TOKEN: Optional[str] = None

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/social_media"
    TIMESCALE_HOST: str = "localhost"
    TIMESCALE_PORT: int = 5432
    TIMESCALE_DB: str = "social_media"
    TIMESCALE_USER: str = "postgres"
    TIMESCALE_PASSWORD: str = "postgres"

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_TOPIC: str = "social-media-stream"

    # AI Models
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    SENTIMENT_MODEL: str = "distilbert-base-uncased-finetuned-sst-2-english"

    # Monitoring
    CRISIS_THRESHOLD: float = -0.7
    ALERT_WEBHOOK_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
