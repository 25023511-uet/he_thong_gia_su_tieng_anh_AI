"""
User Progress Repository Module
Bí danh chuẩn theo kiến trúc đặc tả Module 4 (models/progress.py <-> user_progress table)
"""

from repositories.user_knowledge_state_repository import (
    UserKnowledgeStateRepository,
    UserProgressRepository,
)

__all__ = [
    "UserProgressRepository",
    "UserKnowledgeStateRepository",
]
