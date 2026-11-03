"""
Services Package: Tầng Nghiệp vụ cốt lõi (Business Logic Layer) của hệ thống.
Bao gồm:
- Module 1 (AI Cổ điển): Routing Strategies (A* Search, Greedy Routing)
- Module 2 (GenAI): AI Tutor Service, Diagnostic Service, Quiz Grading Service
"""

from services.ai_tutor_service import AITutorService
from services.diagnostic_service import DiagnosticService
from services.grading_service import QuizGradingService
from services.routing_strategies import (
    AStarRoutingStrategy,
    GreedyThresholdRoutingStrategy,
    RoutingStrategy,
)

__all__ = [
    # Module 1: Classical AI Routing Strategies
    "RoutingStrategy",
    "AStarRoutingStrategy",
    "GreedyThresholdRoutingStrategy",
    # Module 2: AI Tutor & Assessment Services
    "AITutorService",
    "DiagnosticService",
    "QuizGradingService",
]
