"""
Tutor Controller Module (PrepAI English)
Điều phối giải thích lỗi sai cá nhân hóa bằng Gia sư AI theo thời gian thực (REQ-07).
"""

from __future__ import annotations

from typing import Optional

from controllers.base import BaseController
from models.dto import ExplanationResult, ServiceResponse
from models.quiz_models import Question
from services.ai_tutor_service import AITutorService
from utils.exceptions import ValidationError


class TutorController(BaseController):
    """
    Bộ điều phối Gia sư AI (Tutor Controller - Module 3).
    Giao tiếp giữa QuizView và AITutorService (INT-06).
    """

    def __init__(self, ai_tutor_service: Optional[AITutorService] = None) -> None:
        super().__init__(logger_name="PrepAI.TutorController")
        self._ai_tutor_service = ai_tutor_service or AITutorService()

    def get_error_explanation(
        self,
        user_id: int,
        question_id: int,
        wrong_option: str,
        session_id: int,
        question: Optional[Question] = None,
        node_name: str = "",
    ) -> ServiceResponse[ExplanationResult]:
        """
        Yêu cầu Gia sư AI phân tích và giải thích vì sao học sinh chọn đáp án sai (INT-06).
        Tự động ghi nhật ký tương tác AI và áp dụng cơ chế Fallback an toàn nếu LLM timeout.
        """
        def _action() -> ExplanationResult:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            if question_id <= 0:
                raise ValidationError("question_id phải là số nguyên dương.", field_name="question_id")

            clean_wrong_opt = wrong_option.strip().upper() if wrong_option else ""
            if clean_wrong_opt not in {"A", "B", "C", "D"}:
                raise ValidationError(
                    f"Phương án sai '{wrong_option}' không hợp lệ (phải là A, B, C hoặc D).",
                    field_name="wrong_option",
                )

            return self._ai_tutor_service.explain_error(
                user_id=user_id,
                question_id=question_id,
                wrong_option=clean_wrong_opt,
                session_id=session_id,
                question=question,
                node_name=node_name,
            )

        return self._safe_execute("get_error_explanation", _action)
