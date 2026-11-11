"""
Auth Controller Module (PrepAI English)
Điều phối xác thực tài khoản học sinh, đăng nhập và đăng ký theo REQ-01.
"""

from __future__ import annotations

from typing import Optional

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.enums import UserRole
from models.user import User
from services.user_service import UserService
from utils.exceptions import ValidationError


class AuthController(BaseController):
    """
    Bộ điều phối Xác thực Người dùng (Authentication Controller - REQ-01).
    Giao tiếp giữa AuthView và UserService.
    """

    def __init__(self, user_service: Optional[UserService] = None) -> None:
        super().__init__(logger_name="PrepAI.AuthController")
        self._user_service: UserService = user_service or UserService()

    def login(self, username: str, password: str) -> ServiceResponse[User]:
        """
        Xác thực đăng nhập học sinh bằng tên đăng nhập và mật khẩu.
        """
        def _action() -> User:
            clean_username = username.strip() if username else ""
            if not clean_username:
                raise ValidationError("Tên đăng nhập không được để trống.", field_name="username")
            if not password:
                raise ValidationError("Mật khẩu không được để trống.", field_name="password")

            return self._user_service.authenticate(username=clean_username, raw_password=password)

        return self._safe_execute("login", _action)

    def register(self, username: str, password: str, full_name: str) -> ServiceResponse[User]:
        """
        Đăng ký tài khoản học sinh mới.
        """
        def _action() -> User:
            clean_username = username.strip() if username else ""
            clean_full_name = full_name.strip() if full_name else ""

            if not clean_username:
                raise ValidationError("Tên đăng nhập không được để trống.", field_name="username")
            if not clean_full_name:
                raise ValidationError("Họ và tên không được để trống.", field_name="full_name")
            if not password or len(password) < 6:
                raise ValidationError("Mật khẩu phải có độ dài tối thiểu 6 ký tự.", field_name="password")

            return self._user_service.register(
                username=clean_username,
                raw_password=password,
                full_name=clean_full_name,
                role=UserRole.STUDENT,
            )

        return self._safe_execute("register", _action)
