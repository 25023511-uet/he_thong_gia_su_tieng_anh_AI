"""
Models Package: Chứa các Entity, Enums và DTOs dùng chung cho hệ thống.
"""

from models.base import BaseEntity
from models.dto import (
    DiagnosticSummary,
    ExplanationResult,
    GeneratedQuestionDTO,
    LLMResponse,
    QuizGradingResult,
    ServiceResponse,
)
from models.enums import (
    AIInteractionType,
    MasteryStatus,
    NodeColorStatus,
    QuestionSource,
    QuizType,
    SessionStatus,
    UserRole,
    ValidationStatus,
)
from models.learning_path import LearningPath, LearningPathStep, PrerequisiteCheckResult
from models.quiz_models import (
    AIInteractionLog,
    Question,
    QuizAnswer,
    QuizSession,
)
from models.user import User

__all__ = [
    # Base
    "BaseEntity",
    # Enums
    "UserRole",
    "QuizType",
    "SessionStatus",
    "QuestionSource",
    "AIInteractionType",
    "ValidationStatus",
    "NodeColorStatus",
    "MasteryStatus",
    # Domain Entities
    "User",
    "Question",
    "QuizAnswer",
    "QuizSession",
    "AIInteractionLog",
    "LearningPath",
    "LearningPathStep",
    "PrerequisiteCheckResult",
    # DTOs
    "ServiceResponse",
    "LLMResponse",
    "ExplanationResult",
    "QuizGradingResult",
    "DiagnosticSummary",
    "GeneratedQuestionDTO",
]
