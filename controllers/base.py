"""
Base Controller Module (PrepAI English)
Lớp cơ sở trừu tượng cho tầng Controller (Application Layer).
Chuẩn hóa xử lý ngoại lệ nghiệp vụ và đóng gói kết quả theo chuẩn ServiceResponse[T].
"""

from __future__ import annotations

import logging
from typing import Any, Callable, TypeVar, Union

from models.dto import ServiceResponse
from utils.exceptions import (
    AppError,
    EntityNotFoundError,
    ValidationError,
)

T = TypeVar("T")


class BaseController:
    """
    Lớp cơ sở cho các Controllers theo mô hình Modular Layered Architecture.
    """

    def __init__(self, logger_name: str = "PrepAI.Controller") -> None:
        self.logger = logging.getLogger(logger_name)

    @staticmethod
    def _normalize_user_id(user_id: Union[str, int]) -> str:
        """Chuẩn hóa user_id thành chuỗi định danh an toàn cho LLM/Dify."""
        if isinstance(user_id, int):
            return f"student_{user_id}"
        clean = str(user_id or "").strip()
        return clean or "student_01"

    def _safe_execute(self, action_name: str, func: Callable[[], T]) -> ServiceResponse[T]:
        """
        Thực thi an toàn một khối lệnh nghiệp vụ:
        Bắt các ngoại lệ miền nghiệp vụ (ValidationError, EntityNotFoundError, AppError)
        và trả về đối tượng ServiceResponse.fail thống nhất cho tầng Presentation (Streamlit UI).
        """
        try:
            result = func()
            return ServiceResponse.ok(result)
        except ValidationError as exc:
            self.logger.warning(f"[{action_name}] Lỗi xác thực dữ liệu: {exc.message}")
            return ServiceResponse.fail(
                message=exc.message,
                error_code=exc.error_code or "VALIDATION_ERROR",
                details={"field_name": exc.field_name},
            )
        except EntityNotFoundError as exc:
            self.logger.warning(f"[{action_name}] Không tìm thấy thực thể: {exc.message}")
            entity_name = getattr(exc, "entity_name", getattr(exc, "entity_type", "Entity"))
            identifier = getattr(exc, "identifier", getattr(exc, "entity_id", None))
            return ServiceResponse.fail(
                message=exc.message,
                error_code=exc.error_code or "NOT_FOUND",
                details={"entity_type": entity_name, "entity_id": identifier},
            )
        except AppError as exc:
            self.logger.error(f"[{action_name}] Lỗi nghiệp vụ ứng dụng: {exc.message}")
            return ServiceResponse.fail(
                message=exc.message,
                error_code=exc.error_code or "APP_ERROR",
            )
        except Exception as exc:
            self.logger.exception(f"[{action_name}] Lỗi hệ thống không lường trước: {exc}")
            return ServiceResponse.fail(
                message=f"Đã xảy ra lỗi nội bộ trong hệ thống: {str(exc)}",
                error_code="INTERNAL_SERVER_ERROR",
            )
