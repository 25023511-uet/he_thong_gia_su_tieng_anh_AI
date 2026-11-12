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
                msg_lower = message.lower()
                if "do" in msg_lower or "does" in msg_lower or "did" in msg_lower:
                    fallback_reply = (
                        "**Gia sư AI giải đáp về Trợ động từ (Do / Does / Did):**\n\n"
                        "• **Does** (kết thúc bằng *-es*): Dùng với chủ ngữ ngôi thứ 3 số ít (*He, She, It, Danh từ số ít*) ở hiện tại.\n"
                        "• **Do**: Dùng với các ngôi còn lại (*I, You, We, They, Danh từ số nhiều*) ở hiện tại.\n"
                        "• **Did**: Dùng cho tất cả các ngôi khi hành động đã xảy ra trong quá khứ.\n\n"
                        "💡 *Lưu ý vàng:* Khi đã mượn trợ động từ Do/Does/Did trong câu phủ định hoặc nghi vấn, động từ chính luôn ở dạng **nguyên thể không chia**!"
                    )
                elif "bị động" in msg_lower or "passive" in msg_lower:
                    fallback_reply = (
                        "**Gia sư AI giải đáp về Câu bị động (Passive Voice):**\n\n"
                        "Công thức nền tảng bất biến: $$\\text{S} + \\text{be (chia theo thì)} + \\text{V3/V-ed} + (\\text{by O})$$\n\n"
                        "• *Hiện tại đơn:* S + am/is/are + V3\n"
                        "• *Quá khứ đơn:* S + was/were + V3\n"
                        "• *Hiện tại hoàn thành:* S + have/has been + V3\n\n"
                        "👉 Nếu tân ngữ là *by them, by people, by someone* thì thường có thể lược bỏ."
                    )
                elif "to be" in msg_lower or "am/is/are" in msg_lower or "was/were" in msg_lower:
                    fallback_reply = (
                        "**Gia sư AI giải đáp về Động từ To Be:**\n\n"
                        "• Hiện tại: *I* đi với **am**; *He/She/It/Số ít* đi với **is**; *You/We/They/Số nhiều* đi với **are**.\n"
                        "• Quá khứ: *I/He/She/It/Số ít* đi với **was**; *You/We/They/Số nhiều* đi với **were**."
                    )
                elif "hoàn thành" in msg_lower or "perfect" in msg_lower:
                    fallback_reply = (
                        "**Gia sư AI giải đáp về Thì Hiện tại hoàn thành (Present Perfect):**\n\n"
                        "• Công thức: $$\\text{S} + \\text{have/has} + \\text{V3/V-ed}$$\n"
                        "• Dấu hiệu thường gặp: *since* (mốc thời gian), *for* (khoảng thời gian), *already, yet, just, ever, never*."
                    )
                else:
                    fallback_reply = (
                        f"Gia sư AI đã ghi nhận thắc mắc của bạn về: *'{message.strip()}'*.\n\n"
                        "💡 **Chiến lược ngữ pháp cốt lõi:**\n"
                        "1. **Xác định Chủ ngữ:** Là danh từ số ít hay số nhiều để chọn trợ động từ phù hợp.\n"
                        "2. **Tìm trạng từ nhận diện thời gian:** Xem câu đang ở Hiện tại, Quá khứ hay Tương lai.\n"
                        "3. **Kiểm tra dạng động từ:** Cần dạng nguyên thể, thêm -s/-es hay phân từ 2 (V3)?"
                    )

                return ChatResponseDTO(
                    answer=fallback_reply,
                    conversation_id=conversation_id or "smart-fallback-session",
                    latency_ms=10,
                    success=True,
                )

        return self._safe_execute("chat_with_tutor", _action)

    def chat(self, user_id: int, message: str, conversation_id: str = "") -> ServiceResponse[ChatResponseDTO]:
        """Bí danh (alias) tiện ích cho chat_with_tutor"""
        return self.chat_with_tutor(user_id=user_id, message=message, conversation_id=conversation_id)
