"""
Floating Q&A Chatbot Widget Module (PrepAI English)
Cửa sổ Hỏi đáp Gia sư AI nổi cố định ở góc phải dưới màn hình,
duy trì lịch sử chat và conversation_id xuyên suốt các trang.
"""

from __future__ import annotations

import html
from typing import Any, Optional
import streamlit as st

from ui.state_manager import SessionStateManager


class FloatingChatbotWidget:
    """
    Component Cửa sổ Hỏi đáp Gia sư AI 1-1 (REQ-14 / INT-08).
    Kết nối trực tiếp với TutorController.chat_with_tutor().
    """

    def __init__(self, tutor_controller: Optional[Any] = None) -> None:
        self.tutor_controller = tutor_controller

    @staticmethod
    def _ensure_chat_state(user_full_name: str = "bạn") -> None:
        """Khởi tạo lịch sử tin nhắn và conversation_id trong st.session_state nếu chưa có"""
        if "chatbot_conversation_id" not in st.session_state:
            st.session_state["chatbot_conversation_id"] = ""

        if "chatbot_messages" not in st.session_state or not st.session_state["chatbot_messages"]:
            st.session_state["chatbot_messages"] = [
                {
                    "role": "assistant",
                    "content": (
                        f"👋 Xin chào **{user_full_name}**! Tôi là **Gia sư Ngữ pháp AI của PrepAI**.\n\n"
                        "Bạn có thắc mắc gì về cấu trúc câu, cách chia thì, trợ động từ hay câu bị động, "
                        "hãy đặt câu hỏi cho tôi ngay tại đây nhé!"
                    ),
                }
            ]

    def render(self, user_id: int, user_full_name: str = "Học viên") -> None:
        """Render nút bấm mở cửa sổ Chatbot nổi và khung hội thoại"""
        self._ensure_chat_state(user_full_name)

        with st.popover("💬 Hỏi đáp Gia sư AI (Q&A)", use_container_width=False):
            st.markdown(
                """
                <div style="border-bottom: 1px solid #E2E8F0; padding-bottom: 8px; margin-bottom: 10px;">
                    <div style="font-weight: 800; color: #1E3A8A; font-size: 0.98rem;">
                        🤖 Gia sư AI – Hỏi đáp Ngữ pháp 24/7
                    </div>
                    <div style="font-size: 0.75rem; color: #16A34A; font-weight: 600;">
                        ● Trực tuyến • Hỗ trợ giải đáp lý thuyết & bài tập
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("↗️ Mở rộng sang màn hình Nhắn tin 1-1", key="btn_expand_to_chat_page", use_container_width=True):
                SessionStateManager.navigate_to("CHAT")
                st.rerun()

            # Khung hiển thị lịch sử hội thoại cuộn
            chat_container = st.container(height=310)
            with chat_container:
                for msg in st.session_state["chatbot_messages"]:
                    safe_content = html.escape(str(msg.get("content", ""))).replace("\n", "<br/>")
                    if msg["role"] == "user":
                        st.markdown(
                            f"<div class='chat-bubble-user'>👤 {safe_content}</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"<div class='chat-bubble-ai'>🤖 {safe_content}</div>",
                            unsafe_allow_html=True,
                        )

            # Gợi ý câu hỏi nhanh (Quick Chips)
            st.markdown(
                "<div style='font-size: 0.75rem; font-weight: 700; color: #64748B; margin: 6px 0 4px 0;'>Gợi ý câu hỏi nhanh:</div>",
                unsafe_allow_html=True,
            )
            col_q1, col_q2 = st.columns(2)
            with col_q1:
                if st.button("💡 Mẹo nhớ Do vs Does?", key="chip_qa_do_does", use_container_width=True):
                    self._send_message(user_id, "Chỉ cho mình mẹo phân biệt nhanh khi nào dùng Do và Does với?")
            with col_q2:
                if st.button("❓ Công thức Câu bị động?", key="chip_qa_passive", use_container_width=True):
                    self._send_message(user_id, "Cấu trúc cơ bản của Câu bị động (Passive Voice) là gì?")

            # Ô nhập câu hỏi tự do
            user_query = st.chat_input("Nhập câu hỏi ngữ pháp của bạn...", key="input_floating_chatbot")
            if user_query and user_query.strip():
                self._send_message(user_id, user_query.strip())

    def _send_message(self, user_id: int, query_text: str) -> None:
        """Gửi câu hỏi xuống TutorController.chat_with_tutor() và cập nhật giao diện"""
        st.session_state["chatbot_messages"].append({"role": "user", "content": query_text})
        conv_id = st.session_state.get("chatbot_conversation_id", "")
        if conv_id in ("fallback-session", "mock-conv-001", "None") or not str(conv_id).strip():
            conv_id = ""

        reply_text = ""
        if self.tutor_controller and hasattr(self.tutor_controller, "chat_with_tutor"):
            res = self.tutor_controller.chat_with_tutor(
                user_id=user_id,
                message=query_text,
                conversation_id=conv_id,
            )
            if res.success and res.data:
                reply_text = res.data.answer
                if res.data.conversation_id:
                    st.session_state["chatbot_conversation_id"] = res.data.conversation_id
            else:
                reply_text = res.message or "Gia sư AI hiện đang bận, bạn vui lòng thử lại sau giây lát nhé."
        else:
            reply_text = (
                f"Gia sư AI đã nhận được câu hỏi: *'{query_text}'*.\n\n"
                "Hãy lưu ý xác định **Chủ ngữ (số ít/nhiều)** và **Trạng từ chỉ thời gian** trong câu để chia động từ chính xác nhé!"
            )

        st.session_state["chatbot_messages"].append({"role": "assistant", "content": reply_text})
        st.rerun()
