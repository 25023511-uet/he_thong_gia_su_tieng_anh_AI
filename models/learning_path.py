"""
Learning Path Domain Models Module
Định nghĩa các thực thể và DTO liên quan tới Lộ trình học tập thích ứng (Adaptive Learning Path):
1. PrerequisiteCheckResult: Kết quả kiểm tra điều kiện tiên quyết (check_prerequisite)
2. LearningPathResult: Kết quả điều hướng của thuật toán A* / Greedy
3. LearningPathStep: Chi tiết từng bước trên lộ trình học
4. LearningPath: Thực thể Lộ trình học tập của học sinh
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from models.base import BaseEntity
from utils.exceptions import ValidationError


@dataclass
class PrerequisiteCheckResult:
    """
    Kết quả trả về từ hàm check_prerequisite() của Module 1.
    """
    target_node_id: str
    direct_prerequisites: List[str]
    all_ancestors: List[str]
    weak_nodes: List[str]                  # Danh sách các nút tổ tiên có weakness > pass_threshold
    total_cost: float                      # Tổng điểm yếu của các nút tiên quyết trực tiếp
    cost_threshold: float = 6.00           # Ngưỡng chi phí tối đa cho phép
    is_eligible: bool = False              # True nếu Cost <= 6.0 và không có nút tổ tiên nào bị hổng
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_node_id": self.target_node_id,
            "direct_prerequisites": self.direct_prerequisites,
            "all_ancestors": self.all_ancestors,
            "weak_nodes": self.weak_nodes,
            "total_cost": self.total_cost,
            "cost_threshold": self.cost_threshold,
            "is_eligible": self.is_eligible,
            "reason": self.reason,
        }


@dataclass
class LearningPathResult:
    """
    Kết quả tính toán đường đi của thuật toán A* Search / Greedy Routing.
    """
    target_node_id: str
    focus_node_id: str                     # Nút trọng tâm đầu tiên cần học
    ordered_node_ids: List[str]            # Dãy nút học tuần tự: [n1, n2, ..., target]
    total_cost: float
    algorithm_used: str = "ASTAR"          # "ASTAR" | "GREEDY"
    is_target_unlocked: bool = False
    decision_message: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_node_id": self.target_node_id,
            "focus_node_id": self.focus_node_id,
            "ordered_node_ids": self.ordered_node_ids,
            "total_cost": self.total_cost,
            "algorithm_used": self.algorithm_used,
            "is_target_unlocked": self.is_target_unlocked,
            "decision_message": self.decision_message,
        }


class LearningPathStep(BaseEntity):
    """
    Một bước cụ thể trên Lộ trình học tập (ví dụ: Bước 1 học N2, Bước 2 học N4...).
    """

    def __init__(
        self,
        step_order: int,
        node_id: str,
        snapshot_weakness: float = 0.0,
        step_status: str = "PENDING",       # "PENDING" | "CURRENT_FOCUS" | "COMPLETED"
        step_id: Optional[int] = None,
        path_id: Optional[int] = None,
        node_name: str = "",
        estimated_cost: Optional[float] = None,
        is_completed: bool = False,
    ):
        super().__init__()
        self.step_id: Optional[int] = step_id
        self.path_id: Optional[int] = path_id
        self.step_order: int = step_order
        self.node_id: str = node_id.strip().upper()
        self.snapshot_weakness: float = snapshot_weakness
        self.step_status: str = step_status
        self.node_name: str = node_name
        self.estimated_cost: float = snapshot_weakness if estimated_cost is None else estimated_cost
        self.is_completed: bool = is_completed

    def validate(self) -> bool:
        if self.step_order <= 0:
            raise ValidationError("step_order phải lớn hơn 0.", field_name="step_order")
        if not self.node_id:
            raise ValidationError("node_id không được để trống.", field_name="node_id")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "path_id": self.path_id,
            "step_order": self.step_order,
            "node_id": self.node_id,
            "snapshot_weakness": self.snapshot_weakness,
            "step_status": self.step_status,
            "node_name": self.node_name,
            "estimated_cost": self.estimated_cost,
            "is_completed": self.is_completed,
        }


class LearningPath(BaseEntity):
    """
    Thực thể Lộ trình học tập được sinh bởi thuật toán điều hướng A* / Greedy.
    """

    def __init__(
        self,
        user_id: int,
        target_node_id: str,
        focus_node_id: str,
        ordered_node_ids: List[str],
        total_cost: float = 0.0,
        algorithm_used: str = "ASTAR",
        is_target_unlocked: bool = False,
        decision_message: str = "",
        steps: Optional[List[LearningPathStep]] = None,
        is_active: bool = True,
        path_id: Optional[int] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        total_estimated_cost: Optional[float] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.path_id: Optional[int] = path_id
        self.user_id: int = user_id
        self.target_node_id: str = target_node_id.strip().upper()
        self.focus_node_id: str = focus_node_id.strip().upper()
        self.ordered_node_ids: List[str] = [n.strip().upper() for n in ordered_node_ids]
        self.total_cost: float = total_cost if total_estimated_cost is None else total_estimated_cost
        self.algorithm_used: str = algorithm_used.upper()
        self.is_target_unlocked: bool = is_target_unlocked
        self.decision_message: str = decision_message
        self.steps: List[LearningPathStep] = steps if steps is not None else []
        self.is_active: bool = is_active

    @property
    def total_estimated_cost(self) -> float:
        return self.total_cost

    @total_estimated_cost.setter
    def total_estimated_cost(self, value: float) -> None:
        self.total_cost = value

    def validate(self) -> bool:
        if self.user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
        if not self.target_node_id:
            raise ValidationError("target_node_id không được để trống.", field_name="target_node_id")
        if not self.focus_node_id:
            raise ValidationError("focus_node_id không được để trống.", field_name="focus_node_id")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "path_id": self.path_id,
            "user_id": self.user_id,
            "target_node_id": self.target_node_id,
            "focus_node_id": self.focus_node_id,
            "ordered_node_ids": self.ordered_node_ids,
            "total_cost": self.total_cost,
            "total_estimated_cost": self.total_cost,
            "algorithm_used": self.algorithm_used,
            "is_target_unlocked": self.is_target_unlocked,
            "decision_message": self.decision_message,
            "steps_count": len(self.steps),
            "steps": [step.to_dict() for step in self.steps],
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

