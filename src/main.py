"""
Social Media & Brand Monitoring Agent
Enterprise-grade social media monitoring with AI-powered sentiment analysis
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import List, Optional
from datetime import datetime, timedelta
import logging

from config import settings
from models.schemas import (
    MonitorRequest, MonitorResponse, SentimentAnalysis,
    AnalyticsQuery, ResponseGenerationRequest, ResponseGenerationResponse
)
from services.kafka_service import KafkaService
from services.database_service import DatabaseService
from processors.sentiment_analyzer import SentimentAnalyzer
from processors.crisis_detector import CrisisDetector
from collectors.twitter_collector import TwitterCollector
from collectors.reddit_collector import RedditCollector

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global services
kafka_service = None
db_service = None
sentiment_analyzer = None
crisis_detector = None
collectors = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup services"""
    global kafka_service, db_service, sentiment_analyzer, crisis_detector, collectors

    logger.info("Initializing Social Media Agent...")

    # Initialize services
    kafka_service = KafkaService(settings.KAFKA_BOOTSTRAP_SERVERS)
    db_service = DatabaseService(settings.DATABASE_URL)
    await db_service.init_db()

    sentiment_analyzer = SentimentAnalyzer(settings.SENTIMENT_MODEL)
    crisis_detector = CrisisDetector(threshold=settings.CRISIS_THRESHOLD)

    # Initialize collectors
    if settings.TWITTER_BEARER_TOKEN:
        collectors['twitter'] = TwitterCollector(settings.TWITTER_BEARER_TOKEN)
    if settings.REDDIT_CLIENT_ID:
        collectors['reddit'] = RedditCollector(
            settings.REDDIT_CLIENT_ID,
            settings.REDDIT_CLIENT_SECRET
        )

    logger.info("Social Media Agent initialized successfully")

    yield

    # Cleanup
    logger.info("Shutting down Social Media Agent...")
    if kafka_service:
        kafka_service.close()
    if db_service:
        await db_service.close()


app = FastAPI(
    title="Social Media & Brand Monitoring Agent",
    description="Enterprise-grade social media monitoring with AI-powered sentiment analysis",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "Social Media Agent",
        "status": "running",
        "version": "1.0.0",
        "platforms": list(collectors.keys()),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/monitor/start", response_model=MonitorResponse)
async def start_monitoring(request: MonitorRequest, background_tasks: BackgroundTasks):
    """
    Start monitoring social media platforms for specified keywords

    Args:
        request: MonitorRequest with keywords, platforms, and languages

    Returns:
        MonitorResponse with monitoring session details
    """
    try:
        logger.info(f"Starting monitoring for keywords: {request.keywords}")

        # Validate platforms
        invalid_platforms = [p for p in request.platforms if p not in collectors]
        if invalid_platforms:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid or unconfigured platforms: {invalid_platforms}"
            )

        # Create monitoring session
        session_id = f"session_{datetime.utcnow().timestamp()}"

        # Start background monitoring tasks
        for platform in request.platforms:
            collector = collectors[platform]
            background_tasks.add_task(
                monitor_platform,
                collector=collector,
                keywords=request.keywords,
                session_id=session_id
            )

        # Save session to database
        await db_service.create_monitoring_session(
            session_id=session_id,
            keywords=request.keywords,
            platforms=request.platforms,
            languages=request.languages
        )

        return MonitorResponse(
            session_id=session_id,
            status="started",
            keywords=request.keywords,
            platforms=request.platforms,
            started_at=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"Error starting monitoring: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def monitor_platform(collector, keywords: List[str], session_id: str):
    """Background task to monitor a platform"""
    try:
        async for post in collector.stream_posts(keywords):
            # Analyze sentiment
            sentiment = await sentiment_analyzer.analyze(post['text'])
            post['sentiment'] = sentiment

            # Check for crisis
            is_crisis = crisis_detector.detect(sentiment)
            if is_crisis:
                logger.warning(f"Crisis detected for session {session_id}")
                await send_crisis_alert(post, session_id)

            # Send to Kafka
            kafka_service.produce(
                topic=settings.KAFKA_TOPIC,
                key=post['id'],
                value=post
            )

            # Save to database
            await db_service.save_post(post, session_id)

    except Exception as e:
        logger.error(f"Error monitoring platform: {e}")


@app.post("/monitor/stop/{session_id}")
async def stop_monitoring(session_id: str):
    """Stop a monitoring session"""
    try:
        await db_service.stop_monitoring_session(session_id)
        return {"status": "stopped", "session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/monitor/status/{session_id}")
async def get_monitoring_status(session_id: str):
    """Get status of a monitoring session"""
    try:
        status = await db_service.get_session_status(session_id)
        return status
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Session not found: {session_id}")


@app.get("/analytics/sentiment")
async def get_sentiment_analytics(
    keyword: str,
    timeframe: str = "7d",
    platform: Optional[str] = None
):
    """
    Get sentiment analytics for a keyword

    Args:
        keyword: Keyword to analyze
        timeframe: Time range (1h, 24h, 7d, 30d)
        platform: Optional platform filter
    """
    try:
        # Parse timeframe
        hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}[timeframe]
        start_time = datetime.utcnow() - timedelta(hours=hours)

        # Query database
        analytics = await db_service.get_sentiment_analytics(
            keyword=keyword,
            start_time=start_time,
            platform=platform
        )

        return analytics

    except KeyError:
        raise HTTPException(status_code=400, detail=f"Invalid timeframe: {timeframe}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/mentions")
async def get_mention_statistics(
    keyword: str,
    timeframe: str = "7d"
):
    """Get mention statistics for a keyword"""
    try:
        hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}[timeframe]
        start_time = datetime.utcnow() - timedelta(hours=hours)

        stats = await db_service.get_mention_stats(keyword, start_time)
        return stats

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/influencers")
async def get_top_influencers(
    keyword: str,
    limit: int = 10,
    timeframe: str = "7d"
):
    """Identify top influencers for a keyword"""
    try:
        hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}[timeframe]
        start_time = datetime.utcnow() - timedelta(hours=hours)

        influencers = await db_service.get_top_influencers(
            keyword=keyword,
            start_time=start_time,
            limit=limit
        )

        return influencers

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/responses/generate", response_model=ResponseGenerationResponse)
async def generate_response(request: ResponseGenerationRequest):
    """
    Generate AI-powered response suggestion

    Args:
        request: ResponseGenerationRequest with post context

    Returns:
        ResponseGenerationResponse with suggested response
    """
    try:
        from services.response_generator import ResponseGenerator

        generator = ResponseGenerator(settings.OLLAMA_BASE_URL)
        response = await generator.generate_response(
            post_text=request.post_text,
            sentiment=request.sentiment,
            context=request.context,
            tone=request.tone
        )

        return ResponseGenerationResponse(
            suggested_response=response,
            confidence=0.85,
            tone=request.tone
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def send_crisis_alert(post: dict, session_id: str):
    """Send crisis alert via webhook"""
    try:
        if settings.ALERT_WEBHOOK_URL:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    settings.ALERT_WEBHOOK_URL,
                    json={
                        "text": f"🚨 Crisis Alert - Session {session_id}",
                        "attachments": [{
                            "title": "Negative sentiment detected",
                            "text": post['text'][:500],
                            "color": "danger"
                        }]
                    }
                )
    except Exception as e:
        logger.error(f"Error sending crisis alert: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
