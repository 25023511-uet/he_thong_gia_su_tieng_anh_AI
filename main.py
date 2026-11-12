"""
Main Application Entry Point (PrepAI English)
Commercial EdTech SaaS Platform for Personalized English Grammar Tutoring.
Follows PRODUCT.md and DESIGN.md (Operate Mode).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Đảm bảo đường dẫn thư mục gốc dự án luôn nằm trong sys.path
_current_dir = Path(__file__).resolve().parent
if str(_current_dir) not in sys.path:
    sys.path.insert(0, str(_current_dir))

# Nạp file .env ngay từ đầu khi Streamlit khởi động
try:
    from dotenv import load_dotenv
    _env_path = _current_dir / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=True)
except Exception:
    pass

import streamlit as st

from ui.auth_view import AuthView
from ui.chatbot_widget import FloatingChatbotWidget
from ui.dashboard_view import DashboardView
from ui.chat_view import ChatTutorView
from ui.quiz_view import QuizView
from ui.state_manager import SessionStateManager


def main() -> None:
    """Điểm khởi chạy ứng dụng chính"""
    # 1. Cấu hình trang Streamlit chuẩn thương mại
    st.set_page_config(
        page_title="PrepAI English – Gia sư Ngữ pháp Cá nhân hóa",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # 2. Khởi tạo trạng thái an toàn & Tiêm CSS theo Token DESIGN.md
    SessionStateManager.initialize_state()
    SessionStateManager.inject_custom_css()

    container = SessionStateManager.get_container()
    current_user = SessionStateManager.get_current_user()

    # 3. Kiểm tra xác thực người dùng
    if current_user is None:
        auth_view = AuthView(auth_controller=container.auth_controller)
        auth_view.render()
        return

    # 4. Giao diện Thanh điều hướng bên trái (Commercial EdTech Left Sidebar)
    with st.sidebar:
        # A. Brand Header
        st.markdown(
            """
            <div class="brand-header">
                <div class="brand-logo-text">
                    <span>🎓</span> PrepAI English
                </div>
                <div class="brand-tagline">
                    Gia sư Ngữ pháp Cá nhân hóa
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # B. Learner Profile Card
        st.markdown(
            f"""
            <div class="learner-profile-card">
                <div class="learner-name">👤 {current_user.full_name}</div>
                <div class="learner-status">✨ Học viên PrepAI Premium</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # C. Current Goal Mini-Card (Đồng bộ 8 Chuyên đề chuẩn hóa theo Knowledge Graph DAG)
        target_id = st.session_state.get("selected_target_node_id", "N8")
        target_name_map = {
            "N1": "N1 • Động từ To Be (am/is/are)",
            "N2": "N2 • Trợ động từ (Do/Does/Did)",
            "N3": "N3 • Động từ Bất quy tắc & V3",
            "N4": "N4 • Thì Hiện tại đơn",
            "N5": "N5 • Thì Hiện tại tiếp diễn",
            "N6": "N6 • Thì Quá khứ đơn",
            "N7": "N7 • Thì Hiện tại hoàn thành",
            "N8": "N8 • Câu bị động cơ bản",
        }
        target_display = target_name_map.get(target_id, f"{target_id} • Chuyên đề mục tiêu")

        st.markdown(
            f"""
            <div class="target-goal-card">
                <div class="goal-label">Mục tiêu đang chinh phục</div>
                <div class="goal-title">🎯 {target_display}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # D. Clean Navigation Menu
        active_page = st.session_state.get("active_page", "DASHBOARD")

        nav_options = [
            ("DASHBOARD", "🏠 Tổng quan & Lộ trình"),
            ("QUIZ", "✍️ Phòng Luyện tập"),
            ("CHAT", "💬 Nhắn tin với Gia sư AI"),
        ]

        st.markdown(
            """
            <div style="font-size: 0.75rem; text-transform: uppercase; color: #64748B; font-weight: 700; margin-bottom: 8px;">
                Điều hướng học tập
            </div>
            """,
            unsafe_allow_html=True,
        )

        for page_key, label in nav_options:
            is_active = (active_page == page_key)
            button_type = "primary" if is_active else "secondary"
            if st.button(label, key=f"nav_{page_key}", type=button_type, use_container_width=True):
                if active_page != page_key:
                    SessionStateManager.navigate_to(page_key)
                    st.rerun()

        st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True)

        # E. Logout Button
        if st.button("🚪 Đăng xuất", key="btn_logout", use_container_width=True):
            SessionStateManager.set_current_user(None)
            SessionStateManager.navigate_to("DASHBOARD")
            st.rerun()

    # 5. Định tuyến màn hình nội dung chính (Main Content Routing)
    user_id = current_user.user_id or 1
    if active_page == "QUIZ":
        quiz_view = QuizView(
            quiz_controller=container.quiz_controller,
            tutor_controller=container.tutor_controller,
        )
        quiz_view.render(user_id=user_id)
    elif active_page == "CHAT":
        chat_view = ChatTutorView(tutor_controller=container.tutor_controller)
        chat_view.render(user_id=user_id, user_full_name=current_user.full_name)
    else:
        dashboard_view = DashboardView(
            dashboard_controller=container.dashboard_controller,
            navigation_controller=container.navigation_controller,
        )
        dashboard_view.render(user_id=user_id)

    # 6. Hiển thị Cửa sổ AI Chatbot Hỏi đáp nổi toàn cục trên các màn hình khác (ẩn khi đang ở trang CHAT)
    if active_page != "CHAT":
        chatbot_widget = FloatingChatbotWidget(tutor_controller=container.tutor_controller)
        chatbot_widget.render(user_id=user_id, user_full_name=current_user.full_name)


if __name__ == "__main__":
    main()
