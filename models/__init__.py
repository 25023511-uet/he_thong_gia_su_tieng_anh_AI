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
from models.quiz_models import (
    AIInteractionLog,
    Question,
    QuizAnswer,
    QuizSession,
)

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
    "Question",
    "QuizAnswer",
    "QuizSession",
    "AIInteractionLog",
    # DTOs
    "ServiceResponse",
    "LLMResponse",
    "ExplanationResult",
    "QuizGradingResult",
    "DiagnosticSummary",
    "GeneratedQuestionDTO",
]

