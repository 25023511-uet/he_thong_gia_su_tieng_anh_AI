"""
Learning Path Domain Model Module
Biểu diễn kết quả giải thuật điều hướng học tập thích ứng (A* / Greedy) và kiểm tra điều kiện tiên quyết.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from models.base import BaseEntity


class LearningPathStep:
    """Đại diện cho một bước học cụ thể trong lộ trình"""

    def __init__(
        self,
        node_id: str,
        node_name: str,
        step_order: int,
        estimated_cost: float = 0.0,
        is_completed: bool = False,
    ) -> None:
        self.node_id = node_id
        self.node_name = node_name
        self.step_order = step_order
        self.estimated_cost = estimated_cost
        self.is_completed = is_completed

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "step_order": self.step_order,
            "estimated_cost": self.estimated_cost,
            "is_completed": self.is_completed,
        }


class LearningPath(BaseEntity):
    """
    Thực thể Lộ trình Học tập (Learning Path).
    Lưu trữ chuỗi các chuyên đề cần hoàn thành để mở khóa chuyên đề mục tiêu.
    """

    def __init__(
        self,
        user_id: int,
        target_node_id: str,
        focus_node_id: str,
        ordered_node_ids: List[str],
        total_estimated_cost: float = 0.0,
        algorithm_used: str = "ASTAR",
        decision_message: str = "",
        is_target_unlocked: bool = False,
        path_id: Optional[int] = None,
        steps: Optional[List[LearningPathStep]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ) -> None:
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.path_id: Optional[int] = path_id
        self.user_id: int = user_id
        self.target_node_id: str = target_node_id
        self.focus_node_id: str = focus_node_id
        self.ordered_node_ids: List[str] = ordered_node_ids or []
        self.total_estimated_cost: float = total_estimated_cost
        self.algorithm_used: str = algorithm_used
        self.decision_message: str = decision_message
        self.is_target_unlocked: bool = is_target_unlocked
        self.steps: List[LearningPathStep] = steps or []

    def validate(self) -> bool:
        if not self.target_node_id:
            raise ValueError("Mã chuyên đề mục tiêu (target_node_id) không được để trống")
        if not self.focus_node_id:
            raise ValueError("Mã chuyên đề trọng tâm (focus_node_id) không được để trống")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path_id": self.path_id,
            "user_id": self.user_id,
            "target_node_id": self.target_node_id,
            "focus_node_id": self.focus_node_id,
            "ordered_node_ids": self.ordered_node_ids,
            "total_estimated_cost": round(self.total_estimated_cost, 2),
            "algorithm_used": self.algorithm_used,
            "decision_message": self.decision_message,
            "is_target_unlocked": self.is_target_unlocked,
            "steps": [step.to_dict() for step in self.steps],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PrerequisiteCheckResult:
    """Kết quả kiểm tra điều kiện tiên quyết trước khi mở khóa chuyên đề mục tiêu"""

    def __init__(
        self,
        target_node_id: str,
        direct_prerequisites: List[str],
        all_ancestors: List[str],
        weak_nodes: List[str],
        total_cost: float,
        is_eligible: bool,
    ) -> None:
        self.target_node_id = target_node_id
        self.direct_prerequisites = direct_prerequisites
        self.all_ancestors = all_ancestors
        self.weak_nodes = weak_nodes
        self.total_cost = total_cost
        self.is_eligible = is_eligible

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_node_id": self.target_node_id,
            "direct_prerequisites": self.direct_prerequisites,
            "all_ancestors": self.all_ancestors,
            "weak_nodes": self.weak_nodes,
            "total_cost": round(self.total_cost, 2),
            "is_eligible": self.is_eligible,
        }
