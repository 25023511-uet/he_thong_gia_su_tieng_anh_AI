"""
Chat View Module (PrepAI English)
Màn hình Nhắn tin Trực tiếp Hỏi đáp 1-1 với Gia sư Ngữ pháp AI (REQ-14 / INT-08).
Giao diện Chat chuẩn Commercial EdTech SaaS tương tự ChatGPT / Claude / Messenger.
"""

from __future__ import annotations

from typing import Any, Optional
import streamlit as st


class ChatTutorView:
    """
    Giao diện Nhắn tin trực tiếp toàn màn hình với Gia sư AI.
    Kết nối với TutorController.chat_with_tutor() và duy trì ngữ cảnh conversation_id nhiều lượt.
    """

    def __init__(self, tutor_controller: Optional[Any] = None) -> None:
        self.tutor_controller = tutor_controller

    @staticmethod
    def _ensure_chat_state(user_full_name: str = "Học viên") -> None:
        """Đảm bảo khởi tạo lịch sử tin nhắn và conversation_id trong session_state"""
        if "chatbot_conversation_id" not in st.session_state:
            st.session_state["chatbot_conversation_id"] = ""

        if "chatbot_messages" not in st.session_state or not st.session_state["chatbot_messages"]:
            st.session_state["chatbot_messages"] = [
                {
                    "role": "assistant",
                    "content": (
                        f"👋 Xin chào **{user_full_name}**! Tôi là **Gia sư Ngữ pháp AI** của PrepAI.\n\n"
                        "Tôi có thể hỗ trợ bạn trực tiếp:\n"
                        "- 💡 **Giải thích lý thuyết:** Quy tắc các thì, trợ động từ, câu bị động, động từ bất quy tắc...\n"
                        "- 🔍 **Giải bài tập:** Phân tích câu hỏi khó, chỉ ra bẫy ngữ pháp và lý do đúng/sai.\n"
                        "- 🎯 **Mẹo ghi nhớ:** Công thức rút gọn, dấu hiệu nhận biết nhanh khi làm bài trắc nghiệm.\n\n"
                        "Bạn muốn trao đổi về chủ đề ngữ pháp nào hôm nay? Hãy nhắn tin cho tôi ở khung bên dưới nhé!"
                    ),
                }
            ]

    def render(self, user_id: int, user_full_name: str = "Học viên") -> None:
        """Render giao diện nhắn tin trực tiếp toàn màn hình"""
        self._ensure_chat_state(user_full_name)

        # 1. Header giao diện Nhắn tin trực tiếp
        col_header, col_action = st.columns([3.5, 1.2])
        with col_header:
            st.markdown(
                """
                <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 12px;">
                    <div style="font-size: 2.2rem; background: #EEF2FF; padding: 6px 12px; border-radius: 12px; border: 1px solid #C7D2FE;">
                        🤖
                    </div>
                    <div>
                        <div style="font-size: 1.45rem; font-weight: 800; color: #0F172A; line-height: 1.2;">
                            Nhắn tin Trực tiếp với Gia sư AI
                        </div>
                        <div style="font-size: 0.85rem; color: #16A34A; font-weight: 600; display: flex; align-items: center; gap: 6px; margin-top: 3px;">
                            <span style="display: inline-block; width: 8px; height: 8px; background-color: #22C55E; border-radius: 50%;"></span>
                            Đang trực tuyến • Sẵn sàng giải đáp ngữ pháp 24/7
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_action:
            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            if st.button("🗑️ Xóa đoạn chat", key="btn_clear_chat", use_container_width=True, help="Bắt đầu phiên hội thoại mới"):
                st.session_state["chatbot_messages"] = []
                st.session_state["chatbot_conversation_id"] = ""
                st.rerun()

        st.markdown("<hr style='margin: 4px 0 16px 0; border: none; border-top: 1px solid #E2E8F0;'/>", unsafe_allow_html=True)

        # 2. Vùng hiển thị lịch sử tin nhắn
        messages_container = st.container()
        with messages_container:
            for msg in st.session_state["chatbot_messages"]:
                avatar = "👤" if msg["role"] == "user" else "🤖"
                with st.chat_message(msg["role"], avatar=avatar):
                    st.markdown(msg["content"])

        # 3. Gợi ý chủ đề nhanh nếu cuộc trò chuyện còn mới
        if len(st.session_state["chatbot_messages"]) <= 2:
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            st.markdown(
                "<div style='font-size: 0.8rem; font-weight: 700; color: #64748B; margin-bottom: 8px;'>💡 Gợi ý câu hỏi phổ biến:</div>",
                unsafe_allow_html=True,
            )
            col_q1, col_q2, col_q3 = st.columns(3)
            with col_q1:
                if st.button("⚡ Phân biệt Do / Does / Did", key="quick_chip_1", use_container_width=True):
                    self._send_message(user_id, "Chỉ cho mình mẹo phân biệt nhanh khi nào dùng Do, Does và Did?")
            with col_q2:
                if st.button("📘 Cấu trúc Câu bị động", key="quick_chip_2", use_container_width=True):
                    self._send_message(user_id, "Tóm tắt công thức và cách chuyển đổi câu chủ động sang câu bị động (Passive Voice)?")
            with col_q3:
                if st.button("🎯 Hiện tại đơn vs Tiếp diễn", key="quick_chip_3", use_container_width=True):
                    self._send_message(user_id, "Làm sao để không bị nhầm lẫn giữa thì Hiện tại đơn và Hiện tại tiếp diễn?")

        # 4. Ô nhập tin nhắn trực tiếp ở đáy màn hình
        user_query = st.chat_input("Nhập câu hỏi hoặc bài tập bạn muốn trao đổi với Gia sư AI...")
        if user_query and user_query.strip():
            self._send_message(user_id, user_query.strip())

    def _send_message(self, user_id: int, query_text: str) -> None:
        """Gửi tin nhắn tới TutorController và cập nhật giao diện"""
        st.session_state["chatbot_messages"].append({"role": "user", "content": query_text})
        conv_id = st.session_state.get("chatbot_conversation_id", "")
        if conv_id in ("fallback-session", "mock-conv-001", "None") or not str(conv_id).strip():
            conv_id = ""

        reply_text = ""
        if self.tutor_controller and hasattr(self.tutor_controller, "chat_with_tutor"):
            with st.spinner("Gia sư AI đang soạn câu trả lời..."):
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
                        st.session_state["chatbot_conversation_id"] = ""
                else:
                    reply_text = res.message or "Gia sư AI hiện đang bận, bạn vui lòng thử lại sau giây lát nhé."
        else:
            reply_text = (
                f"Gia sư AI đã ghi nhận câu hỏi của bạn: *'{query_text}'*.\n\n"
                "💡 **Mẹo:** Bạn hãy chú ý xác định **Chủ ngữ** và **Dấu hiệu nhận biết thời gian** để áp dụng cấu trúc ngữ pháp chính xác nhé!"
            )

        st.session_state["chatbot_messages"].append({"role": "assistant", "content": reply_text})
        st.rerun()
