"""
Knowledge Graph Repository Module (Module 4 - Architecture Spec)
Truy vấn Đồ thị tri thức (nút và quan hệ tiên quyết) theo Hợp đồng INT-04.
"""

from repositories.knowledge_node_repository import (
    KnowledgeGraphRepository,
    KnowledgeNodeRepository,
)

__all__ = ["KnowledgeGraphRepository", "KnowledgeNodeRepository"]
