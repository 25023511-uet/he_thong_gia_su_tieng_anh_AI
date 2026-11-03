"""
User Progress & Weakness Domain Models Module
Quản lý Điểm yếu (weakness_score), trạng thái mở khóa (is_unlocked),
mã màu hiển thị giao diện và lịch sử tiến bộ của học sinh.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from models.base import BaseEntity
from models.enums import MasteryStatus, NodeColorStatus
from utils.exceptions import ValidationError


class UserProgress(BaseEntity):
    """
    Thực thể ghi nhận năng lực và tiến độ của học sinh tại một nút kiến thức cụ thể.
    Điểm yếu (weakness_score) được chuẩn hóa trong đoạn [0.00, 10.00]:
    - 0.00: Hoàn toàn thành thạo (Mastered)
    - <= 3.50: Đạt chuẩn (Passed / Safe)
    - > 3.50: Hổng kiến thức (Weak / Needs Review)
    - 10.00: Hổng kiến thức hoàn toàn
    """

    def __init__(
        self,
        user_id: int,
        node_id: str,
        weakness_score: float = 5.00,
        is_unlocked: bool = False,
        attempts_count: int = 0,
        progress_id: Optional[int] = None,
        last_practiced_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.progress_id: Optional[int] = progress_id
        self.user_id: int = user_id
        self.node_id: str = node_id.strip().upper()
        self._weakness_score: float = max(0.00, min(10.00, float(weakness_score)))
        self.is_unlocked: bool = is_unlocked
        self.attempts_count: int = max(0, attempts_count)
        self.last_practiced_at: Optional[datetime] = last_practiced_at

    @property
    def weakness_score(self) -> float:
        """Lấy giá trị điểm yếu hiện tại"""
        return self._weakness_score

    @weakness_score.setter
    def weakness_score(self, new_val: float) -> None:
        """Gán điểm yếu mới, tự động kẹp giá trị an toàn trong [0.00, 10.00]"""
        self._weakness_score = round(max(0.00, min(10.00, float(new_val))), 2)
        self.mark_updated()

    def is_passed(self, threshold: float = 3.50) -> bool:
        """Kiểm tra học sinh đã vượt qua ngưỡng an toàn của nút này hay chưa"""
        return self._weakness_score <= threshold

    @property
    def mastery_status(self) -> MasteryStatus:
        """Đánh giá trạng thái thành thạo của học sinh tại nút này"""
        if not self.is_unlocked:
            return MasteryStatus.LOCKED
        if self._weakness_score <= 2.00:
            return MasteryStatus.MASTERED
        if self._weakness_score <= 3.50:
            return MasteryStatus.IN_PROGRESS
        return MasteryStatus.WEAK_NEEDS_REVIEW

    def get_ui_color_code(self, is_focus: bool = False) -> str:
        """
        Xác định mã màu hiển thị trên giao diện Graphviz (DashboardView):
        - VÀNG (#FACA2B): Nút neo trọng tâm hiện tại (focus_node) thuật toán bắt ôn tập.
        - XÁM (#808495): Nút đang bị khóa (chưa đủ điều kiện tiên quyết).
        - XANH (#21C354): Nút đã đạt chuẩn an toàn (weakness <= 3.5).
        - ĐỎ (#FF4B4B): Nút bị hổng kiến thức (weakness > 3.5), cần củng cố lại.
        """
        if is_focus:
            return NodeColorStatus.YELLOW.value
        if not self.is_unlocked:
            return NodeColorStatus.GRAY.value
        if self.is_passed():
            return NodeColorStatus.GREEN.value
        return NodeColorStatus.RED.value

    def record_practice(self, new_weakness: float) -> None:
        """Ghi nhận một lần luyện tập mới và cập nhật điểm yếu"""
        self.weakness_score = new_weakness
        self.attempts_count += 1
        self.last_practiced_at = datetime.now()
        self.mark_updated()

    def validate(self) -> bool:
        if self.user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
        if not self.node_id:
            raise ValidationError("node_id không được để trống.", field_name="node_id")
        if not (0.00 <= self._weakness_score <= 10.00):
            raise ValidationError(
                f"weakness_score phải nằm trong khoảng [0.00, 10.00] (nhận được: {self._weakness_score})",
                field_name="weakness_score",
            )
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "progress_id": self.progress_id,
            "user_id": self.user_id,
            "node_id": self.node_id,
            "weakness_score": self.weakness_score,
            "is_unlocked": self.is_unlocked,
            "attempts_count": self.attempts_count,
            "mastery_status": self.mastery_status.value,
            "is_passed": self.is_passed(),
            "color_code": self.get_ui_color_code(),
            "last_practiced_at": self.last_practiced_at.isoformat() if self.last_practiced_at else None,
        }


class WeaknessHistoryEntry(BaseEntity):
    """
    Thực thể lưu vết biến thiên điểm yếu theo thời gian (Audit Log / Trend Chart).
    """

    def __init__(
        self,
        user_id: int,
        node_id: str,
        old_score: float,
        new_score: float,
        session_id: Optional[int] = None,
        history_id: Optional[int] = None,
        recorded_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=recorded_at)
        self.history_id: Optional[int] = history_id
        self.user_id: int = user_id
        self.node_id: str = node_id.strip().upper()
        self.session_id: Optional[int] = session_id
        self.old_score: float = old_score
        self.new_score: float = new_score
        self.recorded_at: datetime = recorded_at or datetime.now()

    def validate(self) -> bool:
        if self.user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
        if not self.node_id:
            raise ValidationError("node_id không được để trống.", field_name="node_id")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "history_id": self.history_id,
            "user_id": self.user_id,
            "node_id": self.node_id,
            "session_id": self.session_id,
            "old_score": self.old_score,
            "new_score": self.new_score,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }

