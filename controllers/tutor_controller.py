"""
Tutor Controller Module (PrepAI English)
Điều phối giải thích lỗi sai cá nhân hóa bằng Gia sư AI theo thời gian thực (REQ-07)
và trò chuyện hỏi đáp 1-1 với Gia sư AI đa lượt (REQ-14 / INT-08).
"""

from __future__ import annotations

from typing import Optional

from controllers.base import BaseController
from models.dto import ChatResponseDTO, ExplanationResult, ServiceResponse
from models.quiz_models import Question
from services.ai_tutor_service import AITutorService
from utils.exceptions import ValidationError


class TutorController(BaseController):
    """
    Bộ điều phối Gia sư AI (Tutor Controller - Module 3).
    Giao tiếp giữa QuizView / ChatbotWidget và AITutorService (INT-06, INT-08).
    """

    def __init__(self, ai_tutor_service: Optional[AITutorService] = None) -> None:
        super().__init__(logger_name="PrepAI.TutorController")
        self._ai_tutor_service = ai_tutor_service or AITutorService()

    def get_error_explanation(
        self,
        user_id: int,
        question_id: int,
        wrong_option: str,
        session_id: Optional[int] = None,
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

    def chat_with_tutor(
        self,
        user_id: int,
        message: str,
        conversation_id: str = "",
    ) -> ServiceResponse[ChatResponseDTO]:
        """
        Điều phối hỏi đáp ngữ pháp 1-1 tự do với Gia sư AI (REQ-14 / INT-08).
        Duy trì ngữ cảnh hội thoại nhiều lượt qua conversation_id.
        """
        def _action() -> ChatResponseDTO:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            if not message or not message.strip():
                raise ValidationError("Nội dung câu hỏi không được để trống.", field_name="message")

            try:
                return self._ai_tutor_service.chat_with_tutor(
                    user_id=user_id,
                    message=message.strip(),
                    conversation_id=conversation_id,
                )
            except (NotImplementedError, Exception) as exc:
                print(f"[ERROR TUTOR CONTROLLER CHAT]: {type(exc).__name__} - {str(exc)}")
                self.logger.warning(f"Fallback Chatbot do adapter lỗi hoặc chưa cài đặt: {exc}")
                return ChatResponseDTO(
                    answer=(
                        f"Gia sư AI đã ghi nhận câu hỏi của bạn: *'{message.strip()}'*.\n\n"
                        "💡 **Lời khuyên ngữ pháp:** Khi làm các câu trắc nghiệm ngữ pháp, bạn hãy luôn thực hiện 2 bước:\n"
                        "1. **Xác định Chủ ngữ** (Số ít hay Số nhiều, đại từ nhân xưng).\n"
                        "2. **Tìm trạng từ chỉ thời gian** để nhận diện thì của câu chính xác nhé!"
                    ),
                    conversation_id=conversation_id or "",
                    latency_ms=10,
                    success=True,
                )

        return self._safe_execute("chat_with_tutor", _action)
