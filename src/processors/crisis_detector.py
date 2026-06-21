"""Crisis detection for negative sentiment spikes"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class CrisisDetector:
    """Detect crisis situations from sentiment"""

    def __init__(self, threshold: float = -0.7):
        self.threshold = threshold
        self.alert_history = []

    def detect(self, sentiment: Dict[str, Any]) -> bool:
        """Detect if sentiment indicates crisis"""
        score = sentiment.get("score", 0)

        if score <= self.threshold:
            logger.warning(f"Crisis detected! Sentiment score: {score}")
            self.alert_history.append({
                "sentiment": sentiment,
                "detected_at": "now"
            })
            return True

        return False
