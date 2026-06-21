"""Pydantic models for request/response validation"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class MonitorRequest(BaseModel):
    """Request to start monitoring"""
    keywords: List[str] = Field(..., description="Keywords to monitor")
    platforms: List[str] = Field(..., description="Platforms to monitor")
    languages: List[str] = Field(default=["en"], description="Languages to filter")


class MonitorResponse(BaseModel):
    """Response for monitoring session"""
    session_id: str
    status: str
    keywords: List[str]
    platforms: List[str]
    started_at: datetime


class SentimentAnalysis(BaseModel):
    """Sentiment analysis result"""
    score: float = Field(..., ge=-1.0, le=1.0)
    label: str  # positive, negative, neutral
    confidence: float = Field(..., ge=0.0, le=1.0)


class ResponseGenerationRequest(BaseModel):
    """Request to generate response"""
    post_text: str
    sentiment: str
    context: Optional[str] = None
    tone: str = "professional"


class ResponseGenerationResponse(BaseModel):
    """Generated response"""
    suggested_response: str
    confidence: float
    tone: str
