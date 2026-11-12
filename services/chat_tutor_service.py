"""
Chat Tutor Service Module
Quản lý nghiệp vụ AI Chatbot tư vấn hỗ trợ học tiếng Anh (Module 5):
- Hội thoại đa lượt (multi-turn) với AI qua Dify Chatbot API
- Tích hợp ngữ cảnh học tập của học sinh (focus_node, weakness_score)
- Ghi nhật ký tương tác AI (AI Usage Log — CHATBOT_QUERY)
- Fallback an toàn khi API gặp sự cố
"""

from __future__ import annotations

import time
import uuid
from typing import Any, List, Optional

from ai.adapters import LLMApiAdapter, get_llm_adapter
from ai.prompt_builder import PromptBuilder
from models.dto import ChatMessageDTO, ChatReplyResult
from models.enums import AIInteractionType, ValidationStatus
from models.quiz_models import AIInteractionLog
from utils.exceptions import AIServiceError


class ChatTutorService:
    """
    Dịch vụ AI Chatbot tư vấn hỗ trợ học tiếng Anh (Module 5).
    Điều phối luồng hội thoại đa lượt giữa học sinh và LLM API.

    Tương tự AITutorService nhưng dành riêng cho tính năng chat tự do,
    hỗ trợ duy trì ngữ cảnh hội thoại (conversation_id của Dify).
    """

    # Giới hạn số ký tự tối đa của lịch sử gửi kèm (tránh vượt context window)
    MAX_HISTORY_CHARS = 3000

    def __init__(
        self,
        llm_adapter: Optional[LLMApiAdapter] = None,
        ai_log_repo: Optional[Any] = None,
        prompt_builder: Optional[PromptBuilder] = None,
    ):
        self._adapter: LLMApiAdapter = llm_adapter or get_llm_adapter()
        self._ai_log_repo = ai_log_repo
        self._prompt_builder = prompt_builder or PromptBuilder()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_message(
        self,
        user_id: int,
        user_message: str,
        conversation_id: Optional[str] = None,
        focus_node_name: Optional[str] = None,
        target_node_name: Optional[str] = None,
        weakness_score: Optional[float] = None,
    ) -> ChatReplyResult:
        """
        Gửi tin nhắn của học sinh tới AI Chatbot và nhận phản hồi.

        Với lượt đầu tiên (conversation_id=None), hàm sẽ tự động gắn thêm
        đoạn ngữ cảnh học tập vào đầu tin nhắn để AI có thể cá nhân hóa câu trả lời.

        Args:
            user_id: ID học sinh đang sử dụng chatbot.
            user_message: Nội dung tin nhắn học sinh gõ vào.
            conversation_id: ID phiên hội thoại Dify — None cho lượt chat đầu tiên,
                             truyền giá trị từ lượt trước để tiếp tục hội thoại.
            focus_node_name: Tên nút kiến thức đang ôn tập (VD: "Thì Hiện tại đơn").
            target_node_name: Tên nút kiến thức mục tiêu (VD: "Câu bị động cơ bản").
            weakness_score: Điểm yếu tại focus_node (0.0–10.0).

        Returns:
            ChatReplyResult chứa phản hồi AI và conversation_id mới để tái sử dụng.
        """
        log_code = self._generate_log_code()

        # Gắn ngữ cảnh học tập vào lượt mở đầu hội thoại
        final_message = user_message
        if conversation_id is None:
            context_prefix = self._prompt_builder.build_chat_system_prompt(
                focus_node_name=focus_node_name,
                target_node_name=target_node_name,
                weakness_score=weakness_score,
            )
            if context_prefix:
                final_message = context_prefix + user_message

        try:
            llm_res = self._adapter.call_api_chat(
                user_message=final_message,
                conversation_id=conversation_id,
            )

            # Dify trả conversation_id mới qua error_message (tái sử dụng field)
            new_conv_id = llm_res.error_message or conversation_id

            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                model_name=llm_res.model_name,
                prompt_text=final_message,
                raw_response=llm_res.raw_text,
                validation_status=ValidationStatus.SUCCESS,
                latency_ms=llm_res.latency_ms,
                notes=f"Chatbot phản hồi thành công. conversation_id={new_conv_id}",
            )

            return ChatReplyResult(
                reply_text=llm_res.raw_text,
                conversation_id=new_conv_id,
                is_ai_generated=True,
                log_code=log_code,
            )

        except (AIServiceError, Exception) as exc:
            fallback_text = (
                "⚠️ Xin lỗi, Gia sư AI đang tạm thời bận. "
                "Vui lòng thử lại sau ít giây hoặc đặt câu hỏi khác.\n\n"
                f"*(Lỗi kỹ thuật: {type(exc).__name__})*"
            )

            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                model_name="fallback-chatbot",
                prompt_text=final_message,
                raw_response=str(exc),
                validation_status=ValidationStatus.FALLBACK_STATIC,
                latency_ms=0,
                notes=f"Lỗi Chatbot ({type(exc).__name__}): {str(exc)}. Hiển thị fallback.",
            )

            return ChatReplyResult(
                reply_text=fallback_text,
                conversation_id=conversation_id,  # Giữ nguyên conv_id cũ khi lỗi
                is_ai_generated=False,
                log_code=log_code,
            )

    def build_history_for_display(
        self, messages: List[ChatMessageDTO]
    ) -> List[ChatMessageDTO]:
        """
        Cắt bớt lịch sử hội thoại nếu quá dài để tránh vượt giới hạn hiển thị.
        Giữ lại các tin nhắn gần nhất từ cuối danh sách.

        Args:
            messages: Toàn bộ lịch sử hội thoại trong phiên.

        Returns:
            Danh sách tin nhắn đã được cắt bớt (nếu cần) phù hợp để hiển thị.
        """
        if not messages:
            return []

        total_chars = sum(len(m.content) for m in messages)
        if total_chars <= self.MAX_HISTORY_CHARS:
            return messages

        # Giữ lại từ cuối cho đến khi vừa đủ giới hạn
        trimmed: List[ChatMessageDTO] = []
        accumulated = 0
        for msg in reversed(messages):
            if accumulated + len(msg.content) > self.MAX_HISTORY_CHARS:
                break
            trimmed.insert(0, msg)
            accumulated += len(msg.content)

        return trimmed

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _generate_log_code() -> str:
        """Sinh mã nhật ký duy nhất dạng AI-CHAT-YYYYMMDD-XXXX"""
        unique_suffix = uuid.uuid4().hex[:6].upper()
        return f"AI-CHAT-{int(time.time())}-{unique_suffix}"

    def _record_ai_log(
        self,
        log_code: str,
        user_id: Optional[int],
        model_name: str,
        prompt_text: str,
        raw_response: Optional[str],
        validation_status: ValidationStatus,
        latency_ms: int,
        notes: str,
    ) -> None:
        """Ghi nhận log tương tác chatbot vào repository nếu được tiêm (DI)"""
        if self._ai_log_repo is not None and hasattr(self._ai_log_repo, "log_interaction"):
            try:
                log_entry = AIInteractionLog(
                    log_code=log_code,
                    user_id=user_id,
                    interaction_type=AIInteractionType.CHATBOT_QUERY,
                    model_name=model_name,
                    prompt_text=prompt_text,
                    raw_response=raw_response,
                    validation_status=validation_status,
                    latency_ms=latency_ms,
                    notes=notes,
                )
                self._ai_log_repo.log_interaction(log_entry)
            except Exception:
                pass  # Logging failure không được làm sập tính năng chat
