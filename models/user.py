"""
User Domain Model Module
Định nghĩa thực thể Người dùng / Học sinh (User Entity):
Quản lý tài khoản, mật khẩu băm, và 2 Điểm Neo điều hướng (target_node_id & focus_node_id).
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, Optional

from models.base import BaseEntity
from models.enums import UserRole
from utils.exceptions import ValidationError
from utils.security import hash_password, verify_password


class User(BaseEntity):
    """
    Thực thể Tài khoản học sinh trong hệ thống.
    Áp dụng tính Đóng gói (Encapsulation) để bảo vệ mật khẩu băm.
    """

    def __init__(
        self,
        username: str,
        password_hash: str = "",
        full_name: str = "",
        user_id: Optional[int] = None,
        role: UserRole = UserRole.STUDENT,
        has_completed_diagnostic: bool = False,
        target_node_id: Optional[str] = None,
        focus_node_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.user_id: Optional[int] = user_id
        self.username: str = username.strip().lower() if username else ""
        self._password_hash: str = password_hash
        self.full_name: str = full_name.strip() if full_name else ""
        self.role: UserRole = UserRole(role) if isinstance(role, str) else role
        self.has_completed_diagnostic: bool = bool(has_completed_diagnostic)
        self.target_node_id: Optional[str] = target_node_id.strip().upper() if target_node_id else None
        self.focus_node_id: Optional[str] = focus_node_id.strip().upper() if focus_node_id else None

    @property
    def password_hash(self) -> str:
        """Thuộc tính đọc mật khẩu băm (chỉ đọc)"""
        return self._password_hash

    def set_password(self, raw_password: str) -> None:
        """Thiết lập mật khẩu mới (tự động băm an toàn)"""
        if not raw_password or len(raw_password) < 6:
            raise ValidationError("Mật khẩu phải có độ dài tối thiểu 6 ký tự.", field_name="password")
        self._password_hash = hash_password(raw_password)
        self.mark_updated()

    def verify_password(self, raw_password: str) -> bool:
        """Kiểm tra mật khẩu nhập vào có trùng khớp với mật khẩu băm"""
        return verify_password(raw_password, self._password_hash)

    def update_anchors(self, target_node_id: Optional[str], focus_node_id: Optional[str]) -> None:
        """
        Cập nhật cặp Điểm Neo điều hướng học tập:
        - target_node_id: Đích đến học sinh muốn chinh phục (VD: 'N8')
        - focus_node_id: Nút trọng tâm thuật toán A* yêu cầu phải ôn trước (VD: 'N2')
        """
        self.target_node_id = target_node_id.strip().upper() if target_node_id else None
        self.focus_node_id = focus_node_id.strip().upper() if focus_node_id else None
        self.mark_updated()

    def mark_diagnostic_completed(self) -> None:
        """Đánh dấu học sinh đã hoàn thành bài kiểm tra đầu vào"""
        self.has_completed_diagnostic = True
        self.mark_updated()

    def validate(self) -> bool:
        if not self.username:
            raise ValidationError("Tên đăng nhập không được để trống.", field_name="username")
        if len(self.username) < 3 or len(self.username) > 50:
            raise ValidationError("Tên đăng nhập phải có độ dài từ 3 đến 50 ký tự.", field_name="username")
        if not re.match(r"^[a-zA-Z0-9_.-]+$", self.username):
            raise ValidationError(
                "Tên đăng nhập chỉ được chứa chữ cái, chữ số, dấu gạch dưới, gạch ngang hoặc dấu chấm.",
                field_name="username",
            )
        if not self.full_name:
            raise ValidationError("Họ và tên không được để trống.", field_name="full_name")
        if not self._password_hash:
            raise ValidationError("Mật khẩu băm không được để trống.", field_name="password_hash")
        return True

    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Tuần tự hóa thành từ điển JSON, mặc định che giấu password_hash vì lý do bảo mật"""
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

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> User:
        """Tái tạo thực thể User từ từ điển JSON / Dict."""
        created_at = None
        if data.get("created_at"):
            try:
                created_at = datetime.fromisoformat(data["created_at"])
            except Exception:
                pass
        updated_at = None
        if data.get("updated_at"):
            try:
                updated_at = datetime.fromisoformat(data["updated_at"])
            except Exception:
                pass
        role_val = data.get("role", "STUDENT")
        try:
            role = UserRole(role_val)
        except Exception:
            role = UserRole.STUDENT

        return cls(
            user_id=data.get("user_id"),
            username=data.get("username", ""),
            password_hash=data.get("password_hash", ""),
            full_name=data.get("full_name", ""),
            role=role,
            has_completed_diagnostic=bool(data.get("has_completed_diagnostic", False)),
            target_node_id=data.get("target_node_id"),
            focus_node_id=data.get("focus_node_id"),
            created_at=created_at,
            updated_at=updated_at,
        )

