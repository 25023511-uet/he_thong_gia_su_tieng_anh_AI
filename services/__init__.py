"""
Services Package: Tầng Nghiệp vụ cốt lõi (Business Logic Layer) của hệ thống.
Bao gồm:
- User & Authentication:
    + UserService
- Module 1 (AI Cổ điển & Điều hướng):
    + NavigationService
    + ProgressService
    + RoutingStrategy (AStarRoutingStrategy, GreedyThresholdRoutingStrategy)
- Module 2 (GenAI & Khảo thí):
    + AITutorService
    + DiagnosticService
    + QuizGradingService
"""

from services.ai_tutor_service import AITutorService
from services.diagnostic_service import DiagnosticService
from services.grading_service import QuizGradingService
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from services.routing_strategies import (
    AStarRoutingStrategy,
    GreedyThresholdRoutingStrategy,
    RoutingStrategy,
)
from services.speaking_service import SpeakingService
from services.user_service import UserService

__all__ = [
    # User & Auth
    "UserService",
    # Module 1: Classical AI Navigation & Knowledge Graph Services
    "NavigationService",
    "ProgressService",
    "RoutingStrategy",
    "AStarRoutingStrategy",
    "GreedyThresholdRoutingStrategy",
    # Module 2: Generative AI & Assessment Services
    "AITutorService",
    "DiagnosticService",
    "QuizGradingService",
    "SpeakingService",
]
