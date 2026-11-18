"""
User Service Module
Xử lý các nghiệp vụ xác thực và quản lý tài khoản người dùng:
1. Đăng ký tài khoản mới (register)
2. Đăng nhập và xác thực mật khẩu (authenticate)
3. Cập nhật cặp điểm neo học tập (target_node & focus_node)
4. Đánh dấu hoàn thành bài kiểm tra đầu vào (mark_diagnostic_completed)
5. Hỗ trợ lưu trữ offline bền vững (Local JSON Storage) khi chạy offline không có MySQL.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

from models.enums import UserRole
from models.user import User
from utils.exceptions import EntityNotFoundError, ValidationError
from utils.security import hash_password

logger = logging.getLogger("PrepAI.UserService")


class UserService:
    """
    Dịch vụ Người dùng & Xác thực tài khoản (User & Authentication Service - REQ-01).
    Hỗ trợ 2 chế độ:
    - MySQL Production: Ghi/đọc trực tiếp qua UserRepository.
    - Offline Fallback / Dev Testing: Tự động lưu và đọc tài khoản từ file JSON cục bộ
      (data/local_users.json), bảo toàn tài khoản khi tắt máy/restart app mà không cần MySQL.
    """

    DEFAULT_STORAGE_FILE = Path(__file__).resolve().parent.parent / "data" / "local_users.json"

    def __init__(
        self,
        user_repo: Optional[Any] = None,
        storage_path: Optional[Union[str, Path]] = None,
    ):
        self._user_repo = user_repo
        self._in_memory_users: Dict[int, User] = {}
        self._next_id: int = 1

        # Xác định đường dẫn file lưu trữ offline
        if storage_path is not None:
            self._storage_path = Path(storage_path) if storage_path else None
        else:
            import sys
            if os.environ.get("PREPAI_TEST_MODE") == "1" or "PYTEST_CURRENT_TEST" in os.environ or "pytest" in sys.modules:
                self._storage_path = None
            else:
                self._storage_path = self.DEFAULT_STORAGE_FILE

        # Nạp dữ liệu offline nếu không có CSDL MySQL
        if self._user_repo is None and self._storage_path is not None:
            self._load_from_file()

    def _load_from_file(self) -> None:
        """Đọc danh sách tài khoản offline từ file JSON."""
        if not self._storage_path or not self._storage_path.is_file():
            return
        try:
            content = self._storage_path.read_text(encoding="utf-8").strip()
            if not content:
                return
            data = json.loads(content)
            users_list = data.get("users", [])
            for item in users_list:
                user = User.from_dict(item)
                if user.user_id is not None:
                    self._in_memory_users[user.user_id] = user
            max_id = max(self._in_memory_users.keys(), default=0)
            self._next_id = max(data.get("next_id", max_id + 1), max_id + 1)
            logger.info(f"Đã nạp {len(self._in_memory_users)} tài khoản offline từ {self._storage_path}")
        except Exception as exc:
            logger.warning(f"Lỗi khi nạp file tài khoản offline {self._storage_path}: {exc}")

    def _save_to_file(self) -> None:
        """Lưu danh sách tài khoản offline vào file JSON một cách an toàn."""
        if not self._storage_path:
            return
        try:
            self._storage_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "next_id": self._next_id,
                "users": [u.to_dict(include_sensitive=True) for u in self._in_memory_users.values()]
            }
            temp_file = self._storage_path.with_suffix(".tmp")
            temp_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            temp_file.replace(self._storage_path)
        except Exception as exc:
            logger.warning(f"Lỗi khi lưu file tài khoản offline {self._storage_path}: {exc}")

    def register(
        self,
        username: str,
        raw_password: str,
        full_name: str,
        role: UserRole = UserRole.STUDENT,
    ) -> User:
        """
        Đăng ký tài khoản học sinh mới.
        Kiểm tra trùng lặp username, kiểm tra độ dài mật khẩu và tự động băm mật khẩu.
        """
        clean_username = username.strip().lower()
        if not raw_password or len(raw_password) < 6:
            raise ValidationError("Mật khẩu phải có ít nhất 6 ký tự.", field_name="password")

        # Kiểm tra trùng username
        existing_user = self.get_user_by_username(clean_username)
        if existing_user is not None:
            raise ValidationError(
                f"Tên đăng nhập '{clean_username}' đã được sử dụng. Vui lòng chọn tên khác.",
                field_name="username",
            )

        hashed = hash_password(raw_password)
        new_user = User(
            username=clean_username,
            password_hash=hashed,
            full_name=full_name.strip(),
            role=role,
            has_completed_diagnostic=False,
        )
        new_user.validate()

        if self._user_repo is not None and hasattr(self._user_repo, "create_user"):
            return self._user_repo.create_user(new_user)

        # Lưu offline (RAM + Local JSON)
        new_user.user_id = self._next_id
        self._in_memory_users[self._next_id] = new_user
        self._next_id += 1
        self._save_to_file()
        return new_user

    def authenticate(self, username: str, raw_password: str) -> User:
        """
        Xác thực đăng nhập học sinh.
        Ném ngoại lệ ValidationError nếu sai tên đăng nhập hoặc mật khẩu.
        """
        clean_username = username.strip().lower()
        user = self.get_user_by_username(clean_username)

        if user is None:
            raise ValidationError("Tên đăng nhập hoặc mật khẩu không chính xác.", field_name="auth")

        if not user.verify_password(raw_password):
            raise ValidationError("Tên đăng nhập hoặc mật khẩu không chính xác.", field_name="auth")

        return user

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Truy xuất tài khoản học sinh theo user_id"""
        if self._user_repo is not None and hasattr(self._user_repo, "get_by_id"):
            return self._user_repo.get_by_id(user_id)
        return self._in_memory_users.get(user_id)

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Truy xuất tài khoản học sinh theo username"""
        clean_username = username.strip().lower()
        if self._user_repo is not None and hasattr(self._user_repo, "get_by_username"):
            return self._user_repo.get_by_username(clean_username)

        for u in self._in_memory_users.values():
            if u.username == clean_username:
                return u
        return None

    def update_learning_anchors(
        self,
        user_id: int,
        target_node_id: Optional[str],
        focus_node_id: Optional[str],
    ) -> User:
        """
        Cập nhật cặp điểm neo điều hướng học tập: target_node và focus_node
        """
        user = self.get_user_by_id(user_id)
        if user is None:
            raise EntityNotFoundError("User", user_id)

        user.update_anchors(target_node_id, focus_node_id)

        if self._user_repo is not None and hasattr(self._user_repo, "update_anchors"):
            self._user_repo.update_anchors(user_id, target_node_id, focus_node_id)
        else:
            self._save_to_file()

        return user

    def mark_diagnostic_completed(self, user_id: int) -> User:
        """
        Đánh dấu học sinh đã hoàn thành bài kiểm tra khảo sát đầu vào
        """
        user = self.get_user_by_id(user_id)
        if user is None:
            raise EntityNotFoundError("User", user_id)

        user.mark_diagnostic_completed()

        if self._user_repo is not None and hasattr(self._user_repo, "mark_diagnostic_completed"):
            self._user_repo.mark_diagnostic_completed(user_id)
        else:
            self._save_to_file()

        return user
