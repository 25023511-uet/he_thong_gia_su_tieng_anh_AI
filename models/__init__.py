"""
Models Package: Chứa các Entity, Enums và DTOs dùng chung cho hệ thống.
"""

from models.base import BaseEntity
from models.dto import (
    ChatResponseDTO,
    DashboardViewModel,
    DiagnosticSummary,
    ExplanationResult,
    GeneratedQuestionDTO,
    LLMResponse,
    NaturalExpressionImprovementDTO,
    QuizGradingResult,
    ServiceResponse,
    SpeakingEvaluationResult,
    SpeechTranscriptionResult,
    WordPronunciationDTO,
)
from models.enums import (
    AIInteractionType,
    MasteryStatus,
    NodeColorStatus,
    QuestionSource,
    QuizType,
    SessionStatus,
    SpeakingPracticeMode,
    UserRole,
    ValidationStatus,
    WordPronunciationStatus,
)
from models.graph_models import (
    KnowledgeGraph,
    KnowledgeNode,
)
from models.learning_path import (
    LearningPath,
    LearningPathResult,
    LearningPathStep,
    PrerequisiteCheckResult,
)
from models.progress import (
    UserProgress,
    WeaknessHistoryEntry,
)
from models.quiz_models import (
    AIInteractionLog,
    Question,
    QuizAnswer,
    QuizSession,
)
from models.user import User
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestion,
    ReadingQuestionResult,
    ReadingQuestionType,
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
    "SpeakingPracticeMode",
    "WordPronunciationStatus",
    # User Model
    "User",
    # Module 1: Graph & Navigation Models
    "KnowledgeNode",
    "KnowledgeGraph",
    "UserProgress",
    "WeaknessHistoryEntry",
    "LearningPath",
    "LearningPathStep",
    "PrerequisiteCheckResult",
    "LearningPathResult",
    # Module 2: Quiz & AI Models
    "Question",
    "QuizAnswer",
    "QuizSession",
    "AIInteractionLog",
    # DTOs
    "ChatResponseDTO",
    "ServiceResponse",
    "LLMResponse",
    "ExplanationResult",
    "QuizGradingResult",
    "DiagnosticSummary",
    "GeneratedQuestionDTO",
    "DashboardViewModel",
    "SpeechTranscriptionResult",
    "WordPronunciationDTO",
    "NaturalExpressionImprovementDTO",
    "SpeakingEvaluationResult",
]
