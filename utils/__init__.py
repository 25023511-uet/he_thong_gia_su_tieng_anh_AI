"""
Utils package: Chứa các tiện ích, ngoại lệ, logging và bảo mật dùng chung.
"""

from utils.exceptions import (
    AIServiceError,
    AIServiceUnavailableError,
    AIRateLimitError,
    AIResponseFormatError,
    AppError,
    DatabaseConnectionError,
    DatabaseError,
    DuplicateSubmissionError,
    EntityNotFound,
    EntityNotFoundError,
    GraphCycleError,
    InsufficientQuestionsError,
    ValidationError,
)
from utils.security import hash_password, verify_password

__all__ = [
    # Exceptions
    "AppError",
    "ValidationError",
    "EntityNotFoundError",
    "EntityNotFound",
    "DuplicateSubmissionError",
    "InsufficientQuestionsError",
    "DatabaseError",
    "DatabaseConnectionError",
    "AIServiceError",
    "AIRateLimitError",
    "AIServiceUnavailableError",
    "AIResponseFormatError",
    "GraphCycleError",
    # Security
    "hash_password",
    "verify_password",
]
