"""
User Domain Model Module
Biểu diễn thông tin tài khoản học sinh, vai trò và hai Điểm Neo điều hướng (target_node_id, focus_node_id).
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any, Dict, Optional

from models.base import BaseEntity
from models.enums import UserRole
from utils.exceptions import ValidationError


class User(BaseEntity):
    """
    Thực thể người dùng trong hệ thống (Học sinh / Quản trị viên).
    Kế thừa BaseEntity và đóng gói thông tin xác thực, mục tiêu học tập.
    """

    def __init__(
        self,
        username: str,
        full_name: str = "",
        password_hash: str = "",
        user_id: Optional[int] = None,
        role: UserRole = UserRole.STUDENT,
        has_completed_diagnostic: bool = False,
        target_node_id: Optional[str] = "N8",
        focus_node_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ) -> None:
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.user_id: Optional[int] = user_id
        self.username: str = username.strip() if username else ""
        self._password_hash: str = password_hash
        self.full_name: str = full_name.strip() if full_name else ""
        self.role: UserRole = role if isinstance(role, UserRole) else UserRole(role)
        self.has_completed_diagnostic: bool = bool(has_completed_diagnostic)
        self.target_node_id: Optional[str] = target_node_id
        self.focus_node_id: Optional[str] = focus_node_id

    @property
    def password_hash(self) -> str:
        """Thuộc tính đọc private password hash"""
        return self._password_hash

    def set_password(self, raw_password: str) -> None:
        """Băm và cập nhật mật khẩu mới"""
        if not raw_password or len(raw_password) < 6:
            raise ValidationError("Mật khẩu phải có độ dài tối thiểu 6 ký tự")
        self._password_hash = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
        self.mark_updated()

    def verify_password(self, raw_password: str) -> bool:
        """Kiểm tra mật khẩu thô với mã băm lưu trong CSDL"""
        if not self._password_hash:
            return False
        try:
            from utils.security import verify_password as sec_verify
            if sec_verify(raw_password, self._password_hash):
                return True
        except Exception:
            pass
        hashed = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
        return self._password_hash == hashed or self._password_hash == raw_password

    def update_anchors(self, target_node_id: Optional[str], focus_node_id: Optional[str]) -> None:
        """Cập nhật Điểm Neo học tập (Mục tiêu đang chinh phục và Bài học trọng tâm hôm nay)"""
        self.target_node_id = target_node_id
        self.focus_node_id = focus_node_id
        self.mark_updated()

    def mark_diagnostic_completed(self) -> None:
        """Đánh dấu học sinh đã hoàn thành bài kiểm tra đầu vào"""
        self.has_completed_diagnostic = True
        self.mark_updated()

    def validate(self) -> bool:
        """Kiểm tra tính toàn vẹn dữ liệu"""
        if not self.username or len(self.username) < 3:
            raise ValidationError("Tên đăng nhập phải chứa tối thiểu 3 ký tự")
        if not self.full_name:
            raise ValidationError("Họ và tên người dùng không được để trống")
        return True

    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Tuần tự hóa sang dictionary chuẩn JSON/UI"""
        data: Dict[str, Any] = {
            "user_id": self.user_id,
            "username": self.username,
            "full_name": self.full_name,
            "role": self.role.value if hasattr(self.role, "value") else str(self.role),
            "has_completed_diagnostic": self.has_completed_diagnostic,
            "target_node_id": self.target_node_id,
            "focus_node_id": self.focus_node_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_sensitive:
            data["password_hash"] = self._password_hash
        return data
