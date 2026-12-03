"""
UI State Manager Module (PrepAI English)
Quản lý trạng thái Streamlit (st.session_state), tiêm mã CSS tùy biến theo chuẩn DESIGN.md & PRODUCT.md.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional, Tuple

import streamlit as st

from app.container import AppContainer, bootstrap_application
from models.dto import ExplanationResult, QuizGradingResult
from models.learning_path import LearningPath
from models.quiz_models import QuizSession
from models.user import User


def _is_live_streamlit_runtime() -> bool:
    """Kiểm tra xem ứng dụng có đang chạy trong Streamlit runtime thật (không phải pytest) hay không."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return False
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


if hasattr(st, "cache_resource") and callable(st.cache_resource):
    @st.cache_resource(show_spinner=False)
    def _cached_bootstrap_application() -> AppContainer:
        return bootstrap_application()
else:
    def _cached_bootstrap_application() -> AppContainer:
        return bootstrap_application()


def _get_app_container() -> AppContainer:
    """Dùng chung AppContainer qua cache_resource khi chạy thật, tách biệt khi chạy pytest."""
    if _is_live_streamlit_runtime():
        return _cached_bootstrap_application()
    return bootstrap_application()


class SessionStateManager:
    """
    Quản lý tập trung toàn bộ session state và kiểu hiển thị cho giao diện Streamlit.
    Tuân thủ nghiêm ngặt nguyên lý Đóng gói (Encapsulation) và chống lỗi mất trạng thái sau mỗi lần rerun.
    """

    @classmethod
    def initialize_state(cls) -> None:
        """
        Khởi tạo an toàn các khóa session_state bắt buộc cho ứng dụng:
        - "app_container": instance của AppContainer từ app/container.py
        - "current_user": Optional[User] từ models/user.py
        - "active_page": "DASHBOARD" | "QUIZ" | "PROGRESS", mặc định "DASHBOARD"
        - "selected_target_node_id": Optional[str], mặc định "N8"
        - "current_learning_path": Optional[LearningPath] từ models/learning_path.py
        - "active_quiz_session": Optional[QuizSession] từ models/quiz_models.py
        - "draft_answers": dict[int, str]
        - "quiz_submitted": bool, mặc định False
        - "last_grading_result": Optional[QuizGradingResult] từ models/dto.py
        - "ai_explanations_cache": dict[int, ExplanationResult] từ models/dto.py
        """
        if "app_container" not in st.session_state or st.session_state["app_container"] is None:
            st.session_state["app_container"] = _get_app_container()

        if "current_user" not in st.session_state:
            st.session_state["current_user"] = None

        if "active_page" not in st.session_state:
            st.session_state["active_page"] = "DASHBOARD"

        if "selected_target_node_id" not in st.session_state:
            st.session_state["selected_target_node_id"] = "N8"

        if "current_learning_path" not in st.session_state:
            st.session_state["current_learning_path"] = None

        if "active_quiz_session" not in st.session_state:
            st.session_state["active_quiz_session"] = None

        if "draft_answers" not in st.session_state:
            st.session_state["draft_answers"] = {}

        if "quiz_submitted" not in st.session_state:
            st.session_state["quiz_submitted"] = False

        if "last_grading_result" not in st.session_state:
            st.session_state["last_grading_result"] = None

        if "ai_explanations_cache" not in st.session_state:
            st.session_state["ai_explanations_cache"] = {}

        if "active_diagnostic_session" not in st.session_state:
            st.session_state["active_diagnostic_session"] = None

        if "chatbot_messages" not in st.session_state or not st.session_state["chatbot_messages"]:
            st.session_state["chatbot_messages"] = [
                {
                    "role": "assistant",
                    "content": "👋 Xin chào! Tôi là **Gia sư Ngữ pháp AI của PrepAI**.\n\nBạn có bất kỳ thắc mắc nào về bài học, cấu trúc câu, trợ động từ hay các thì, hãy hỏi tôi ở đây nhé!",
                    "is_default_greeting": True,
                }
            ]

        if "nav_menu_epoch" not in st.session_state:
            st.session_state["nav_menu_epoch"] = 0

        if "flash_notice" not in st.session_state:
            st.session_state["flash_notice"] = None

        if "chatbot_conversation_id" not in st.session_state:
            st.session_state["chatbot_conversation_id"] = ""

        if "last_read_aloud_result" not in st.session_state:
            st.session_state["last_read_aloud_result"] = None

        if "last_topic_result" not in st.session_state:
            st.session_state["last_topic_result"] = None

        if "reading_active_passage" not in st.session_state:
            st.session_state["reading_active_passage"] = None

        if "reading_answers" not in st.session_state:
            st.session_state["reading_answers"] = {}

        if "reading_result" not in st.session_state:
            st.session_state["reading_result"] = None

        if "reading_mode" not in st.session_state:
            st.session_state["reading_mode"] = "FALLBACK"

        if "reading_awaiting_selection" not in st.session_state:
            st.session_state["reading_awaiting_selection"] = False

        if "reading_last_offline_id" not in st.session_state:
            st.session_state["reading_last_offline_id"] = None

        if "reading_notice" not in st.session_state:
            st.session_state["reading_notice"] = None

        if "reading_ai_explanations" not in st.session_state:
            st.session_state["reading_ai_explanations"] = {}

        if "reading_start_time" not in st.session_state:
            st.session_state["reading_start_time"] = None

        if "reading_qa_history" not in st.session_state:
            st.session_state["reading_qa_history"] = []

        if "reading_active_test" not in st.session_state:
            st.session_state["reading_active_test"] = None

        if "reading_selected_passages" not in st.session_state:
            st.session_state["reading_selected_passages"] = []

        if "reading_in_progress" not in st.session_state:
            st.session_state["reading_in_progress"] = False

        if "reading_active_passage_idx" not in st.session_state:
            st.session_state["reading_active_passage_idx"] = 0

        if "reading_test_result" not in st.session_state:
            st.session_state["reading_test_result"] = None

        if "reading_duration_limit_sec" not in st.session_state:
            st.session_state["reading_duration_limit_sec"] = 3600

        if "reading_auto_submitted" not in st.session_state:
            st.session_state["reading_auto_submitted"] = False

        if "listening_active_exam" not in st.session_state:
            st.session_state["listening_active_exam"] = None

        if "listening_selected_sections" not in st.session_state:
            st.session_state["listening_selected_sections"] = []

        if "listening_in_progress" not in st.session_state:
            st.session_state["listening_in_progress"] = False

        if "listening_active_section_idx" not in st.session_state:
            st.session_state["listening_active_section_idx"] = 0

        if "listening_answers" not in st.session_state:
            st.session_state["listening_answers"] = {}

        if "listening_result" not in st.session_state:
            st.session_state["listening_result"] = None

        if "listening_ai_explanations" not in st.session_state:
            st.session_state["listening_ai_explanations"] = {}

        if "listening_start_time" not in st.session_state:
            st.session_state["listening_start_time"] = None

        if "listening_duration_limit_sec" not in st.session_state:
            st.session_state["listening_duration_limit_sec"] = 1800

        if "listening_auto_submitted" not in st.session_state:
            st.session_state["listening_auto_submitted"] = False

        if "listening_qa_history" not in st.session_state:
            st.session_state["listening_qa_history"] = []

        if "quiz_start_time" not in st.session_state:
            st.session_state["quiz_start_time"] = None

        if "quiz_elapsed_seconds" not in st.session_state:
            st.session_state["quiz_elapsed_seconds"] = None

        if "diag_start_time" not in st.session_state:
            st.session_state["diag_start_time"] = None

        if "diag_elapsed_seconds" not in st.session_state:
            st.session_state["diag_elapsed_seconds"] = None

    @classmethod
    def get_container(cls) -> AppContainer:
        """Lấy instance AppContainer từ session state"""
        if "app_container" not in st.session_state or st.session_state["app_container"] is None:
            cls.initialize_state()
        return st.session_state["app_container"]

    @classmethod
    def get_current_user(cls) -> Optional[User]:
        """Lấy đối tượng User đang đăng nhập hoặc None nếu chưa đăng nhập"""
        return st.session_state.get("current_user")

    @classmethod
    def set_current_user(cls, user: Optional[User]) -> None:
        """Cập nhật thông tin User đang đăng nhập vào session state"""
        st.session_state["current_user"] = user
        if user and getattr(user, "target_node_id", None):
            st.session_state["selected_target_node_id"] = user.target_node_id

    @classmethod
    def ensure_chat_state(cls, user_full_name: str = "Học viên") -> None:
        """Khởi tạo và cá nhân hóa lời chào Gia sư AI theo tên học viên đang đăng nhập."""
        if "chatbot_conversation_id" not in st.session_state:
            st.session_state["chatbot_conversation_id"] = ""

        safe_name = str(user_full_name or "Học viên").strip() or "Học viên"
        personalized_msg = {
            "role": "assistant",
            "content": (
                f"👋 Xin chào **{safe_name}**! Tôi là **Gia sư Ngữ pháp AI của PrepAI**.\n\n"
                "Tôi có thể hỗ trợ bạn trực tiếp:\n"
                "- 💡 **Giải thích lý thuyết:** Quy tắc các thì, trợ động từ, câu bị động, động từ bất quy tắc...\n"
                "- 🔍 **Giải bài tập:** Phân tích câu hỏi khó, chỉ ra bẫy ngữ pháp và lý do đúng/sai.\n"
                "- 🎯 **Mẹo ghi nhớ:** Công thức rút gọn, dấu hiệu nhận biết nhanh khi làm bài trắc nghiệm.\n\n"
                "Bạn muốn trao đổi về chủ đề nào hôm nay? Hãy nhắn cho tôi ở khung bên dưới nhé!"
            ),
        }

        msgs = st.session_state.get("chatbot_messages")
        if not msgs:
            st.session_state["chatbot_messages"] = [personalized_msg]
        elif len(msgs) == 1 and isinstance(msgs[0], dict) and msgs[0].get("is_default_greeting"):
            st.session_state["chatbot_messages"] = [personalized_msg]

    @classmethod
    def navigate_to(cls, page: str) -> None:
        """Chuyển hướng trang hiện tại ('DASHBOARD' | 'QUIZ' | 'PROGRESS' | 'DIAGNOSTIC' | 'CHAT' | 'KNOWLEDGE_GRAPH' | 'SPEAKING' | 'READING' | 'LISTENING')"""
        if page in ("DASHBOARD", "QUIZ", "PROGRESS", "DIAGNOSTIC", "CHAT", "KNOWLEDGE_GRAPH", "SPEAKING", "READING", "LISTENING"):
            st.session_state["active_page"] = page
            st.session_state["nav_menu_epoch"] = int(st.session_state.get("nav_menu_epoch", 0)) + 1
            # Đồng bộ trạng thái sac.menu nếu có trong session_state để tránh giật quay lại trang cũ
            menu_page_sync = {
                "DASHBOARD": "Tổng quan & Lộ trình",
                "QUIZ": "Phòng Luyện tập Thích ứng",
                "SPEAKING": "Luyện Nói Cùng AI",
                "READING": "Luyện Đọc hiểu (Reading)",
                "LISTENING": "Luyện Nghe hiểu (Listening)",
                "KNOWLEDGE_GRAPH": "Đồ thị Tri thức DAG",
                "CHAT": "Nhắn tin với Gia sư AI",
            }
            if page in menu_page_sync and "sidebar_sac_nav_menu" in st.session_state:
                st.session_state["sidebar_sac_nav_menu"] = menu_page_sync[page]

    @classmethod
    def reset_quiz_session_state(cls) -> None:
        """Đặt lại trạng thái phiên làm bài trắc nghiệm phục vụ bài tập mới"""
        st.session_state["active_quiz_session"] = None
        st.session_state["draft_answers"] = {}
        st.session_state["quiz_submitted"] = False
        st.session_state["last_grading_result"] = None
        st.session_state["ai_explanations_cache"] = {}
        st.session_state["quiz_start_time"] = None
        st.session_state["quiz_elapsed_seconds"] = None

    @classmethod
    def reset_reading_session_state(cls, clear_passage: bool = True) -> None:
        """Đặt lại trạng thái phiên luyện đọc hiểu (Reading Comprehension)."""
        clear_prefixes = ["reading_radio_", "reading_text_"]
        if clear_passage:
            st.session_state["reading_active_passage"] = None
            st.session_state["reading_active_test"] = None
            st.session_state["reading_selected_passages"] = []
            st.session_state["reading_in_progress"] = False
            st.session_state["reading_active_passage_idx"] = 0
            st.session_state["reading_duration_limit_sec"] = 3600
            st.session_state["reading_mode"] = "FALLBACK"
            st.session_state["reading_qa_history"] = []
            clear_prefixes.extend(["cb_reading_", "reading_qa_input_"])

        for key in list(st.session_state.keys()):
            if str(key).startswith(tuple(clear_prefixes)):
                del st.session_state[key]

        st.session_state["reading_answers"] = {}
        st.session_state["reading_result"] = None
        st.session_state["reading_test_result"] = None
        st.session_state["reading_ai_explanations"] = {}
        st.session_state["reading_start_time"] = None
        st.session_state["reading_notice"] = None
        st.session_state["reading_auto_submitted"] = False
        st.session_state["reading_confirm_early_submit"] = False
        if clear_passage and "_reading_active_controller" in st.session_state:
            del st.session_state["_reading_active_controller"]

    @classmethod
    def reset_listening_session_state(cls, clear_exam: bool = True) -> None:
        """Đặt lại trạng thái phiên luyện nghe IELTS (Listening Comprehension)."""
        clear_prefixes = ["listening_input_", "listening_radio_"]
        if clear_exam:
            st.session_state["listening_active_exam"] = None
            st.session_state["listening_selected_sections"] = []
            st.session_state["listening_in_progress"] = False
            st.session_state["listening_active_section_idx"] = 0
            st.session_state["listening_duration_limit_sec"] = 1800
            st.session_state["listening_qa_history"] = []
            clear_prefixes.extend(["sec_cb_", "listening_qa_input_", "listening_qa_sec_select_"])
            if "_listening_active_controller" in st.session_state:
                del st.session_state["_listening_active_controller"]

        for key in list(st.session_state.keys()):
            if str(key).startswith(tuple(clear_prefixes)):
                del st.session_state[key]

        st.session_state["listening_answers"] = {}
        st.session_state["listening_result"] = None
        st.session_state["listening_ai_explanations"] = {}
        st.session_state["listening_start_time"] = None
        st.session_state["listening_auto_submitted"] = False
        st.session_state["listening_confirm_early_submit"] = False

    @classmethod
    def reset_all_user_session_state(cls) -> None:
        """Xóa toàn bộ dữ liệu phiên của người dùng cũ khi đăng xuất để chống rò rỉ phiên."""
        st.session_state["current_user"] = None
        st.session_state["active_page"] = "DASHBOARD"
        st.session_state["selected_target_node_id"] = "N8"
        st.session_state["current_learning_path"] = None
        st.session_state["current_quiz_topic"] = None
        st.session_state["pending_ai_quiz_request"] = None

        cls.reset_quiz_session_state()
        cls.reset_reading_session_state(clear_passage=True)
        cls.reset_listening_session_state(clear_exam=True)
        st.session_state["reading_awaiting_selection"] = False
        st.session_state["reading_last_offline_id"] = None

        st.session_state["active_diagnostic_session"] = None
        st.session_state["diag_submitted"] = False
        st.session_state["diag_answers"] = {}
        st.session_state["last_diag_result"] = None
        st.session_state["diag_start_time"] = None
        st.session_state["diag_elapsed_seconds"] = None

        st.session_state["chatbot_messages"] = [
            {
                "role": "assistant",
                "content": "👋 Xin chào! Tôi là **Gia sư Ngữ pháp AI của PrepAI**.\n\nBạn có bất kỳ thắc mắc nào về bài học, cấu trúc câu, trợ động từ hay các thì, hãy hỏi tôi ở đây nhé!",
                "is_default_greeting": True,
            }
        ]
        st.session_state["chatbot_conversation_id"] = ""
        st.session_state["nav_menu_epoch"] = 0
        st.session_state["flash_notice"] = None

        st.session_state["last_read_aloud_result"] = None
        st.session_state["last_topic_result"] = None

        dynamic_prefixes = (
            "reading_radio_",
            "reading_text_",
            "reading_qa_input_",
            "cb_reading_",
            "listening_input_",
            "listening_radio_",
            "listening_qa_input_",
            "listening_qa_sec_select_",
            "lis_upload_",
            "sec_cb_",
            "radio_s",
            "diag_radio_",
        )
        dynamic_exact = {
            "reading_custom_passage_input",
            "reading_offline_selectbox",
            "reading_test_selectbox",
            "listening_exam_selectbox",
            "listening_search_input",
            "select_quiz_node",
            "quiz_generation_alert",
            "_prev_read_aloud_prompt_id",
            "_prev_topic_prompt_id",
        }
        for key in list(st.session_state.keys()):
            k_str = str(key)
            if k_str.startswith(dynamic_prefixes) or k_str in dynamic_exact:
                del st.session_state[key]

    @staticmethod
    def weakness_to_mastery_pct(weakness_score: float) -> int:
        """
        Quy đổi UserProgress.weakness_score (thang 0.0 – 10.0) sang Độ Vững Kiến Thức (Mastery %):
        mastery_pct = int(round((10.0 - weakness_score) * 10))
        """
        clamped_score = max(0.0, min(10.0, float(weakness_score)))
        return int(round((10.0 - clamped_score) * 10))

    @staticmethod
    def get_skill_status_label(
        weakness_score: float,
        is_unlocked: bool,
        is_focus: bool,
        pass_threshold: float = 3.5,
    ) -> Tuple[str, str]:
        """
        Phiên dịch trạng thái kỹ thuật thành nhãn thương mại tiếng Việt và CSS badge class:
        - Nếu là bài học trọng tâm: ("Bài học hôm nay", "skill-focus")
        - Nếu chưa mở khóa: ("Chưa mở khóa", "skill-locked")
        - Nếu đã mở khóa và điểm yếu <= ngưỡng đạt (3.5): ("Đã nắm vững", "skill-mastered")
        - Nếu đã mở khóa nhưng điểm yếu > ngưỡng đạt: ("Cần củng cố", "skill-review")
        """
        if is_focus:
            return "Bài học hôm nay", "skill-focus"
        if not is_unlocked:
            return "Chưa mở khóa", "skill-locked"
        if float(weakness_score) <= float(pass_threshold):
            return "Đã nắm vững", "skill-mastered"
        return "Cần củng cố", "skill-review"

    @classmethod
    def inject_custom_css(cls) -> None:
        """
        Tiêm toàn bộ hệ thống Token Thiết kế chuẩn DESIGN.md & Impeccable (Operate Mode):
        - Bảng màu: --bg-canvas, --bg-surface, --bg-sidebar, --brand-primary, --ai-coach-bg...
        - Typography: Plus Jakarta Sans & JetBrains Mono (tabular-nums)
        - Huy hiệu ngữ nghĩa: .skill-mastered, .skill-focus, .skill-review, .skill-locked
        - Chống AI Slop: Loại bỏ viền lòe loẹt, đổ bóng tự nhiên, không lồng thẻ quá mức.
        """
        css = """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --bg-canvas: #F8FAFC;
            --bg-surface: #FFFFFF;
            --bg-sidebar: #0F172A;
            --border-subtle: #E2E8F0;
            --text-primary: #0F172A;
            --text-secondary: #475569;
            --text-muted: #94A3B8;
            --brand-primary: #4F46E5;
            --brand-primary-blue: #2563EB;
            --brand-primary-hover: #1D4ED8;
            --brand-light: #EFF6FF;
            --ai-coach-bg: #F5F3FF;
            --ai-coach-accent: #6D28D9;
            --ai-coach-border: #BAE6FD;
            --skill-mastered-bg: #DCFCE7;
            --skill-focus-bg: #FEF3C7;
            --skill-review-bg: #FFE4E6;
            --skill-locked-bg: #F1F5F9;
            --font-sans: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
        }

        /* Nền tổng thể và font chữ chuẩn */
        .stApp {
            background-color: var(--bg-canvas) !important;
            font-family: var(--font-sans) !important;
            color: var(--text-primary);
        }

        /* Ẩn header mặc định và watermark của Streamlit */
        header[data-testid="stHeader"] {
            background-color: transparent !important;
        }
        #MainMenu, footer {
            visibility: hidden;
        }

        /* Thanh điều hướng bên trái (Commercial EdTech Sidebar) - Đồng bộ phong cách Slate Light */
        section[data-testid="stSidebar"] {
            background-color: #F8FAFC !important;
            border-right: 1px solid #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] div.stMarkdown,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span:not([data-testid="stIconMaterial"]):not([translate="no"]):not([class*="material"]),
        section[data-testid="stSidebar"] label {
            color: #0F172A !important;
            font-family: var(--font-sans) !important;
        }
        section[data-testid="stSidebar"] span[data-testid="stIconMaterial"] {
            color: #0F172A !important;
        }
        section[data-testid="stSidebar"] .stButton > button {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            transition: all 0.15s ease-in-out !important;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background-color: #F1F5F9 !important;
            border-color: #CBD5E1 !important;
            color: #2563EB !important;
        }

        /* Card Container tinh khiết, chống lồng thẻ */
        div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--border-subtle) !important;
            background-color: var(--bg-surface) !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px 0 rgba(15, 23, 42, 0.04) !important;
        }

        /* Tiêu đề & Phân cấp thị giác */
        h1, h2, h3, h4 {
            font-family: var(--font-sans) !important;
            color: var(--text-primary) !important;
            letter-spacing: -0.02em !important;
            font-weight: 700 !important;
        }
        h1 {
            font-size: 1.5rem !important; /* 24px */
            line-height: 1.3 !important;
        }
        h2 {
            font-size: 1.25rem !important; /* 20px */
        }
        h3 {
            font-size: 1.125rem !important; /* 18px */
            font-weight: 600 !important;
        }

        /* Tabs điều hướng chuẩn Brand Primary (#4F46E5) */
        div[data-baseweb="tab-list"] {
            background-color: transparent !important;
            border-bottom: 1px solid var(--border-subtle) !important;
            gap: 8px !important;
        }
        button[data-testid="stTab"] {
            background-color: transparent !important;
            padding: 10px 16px !important;
            border: none !important;
            transition: color 0.15s ease-in-out !important;
        }
        button[data-testid="stTab"] p {
            color: var(--text-secondary) !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
        }
        button[data-testid="stTab"]:hover p {
            color: var(--brand-primary) !important;
        }
        button[data-testid="stTab"][aria-selected="true"] p {
            color: var(--brand-primary) !important;
            font-weight: 700 !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: var(--brand-primary) !important;
            background: var(--brand-primary) !important;
            height: 2px !important;
            border-radius: 2px 2px 0 0 !important;
        }

        /* Ô nhập dữ liệu (Text / Password Inputs) - Nền trắng #FFFFFF, viền #E2E8F0, chữ #0F172A */
        label[data-testid="stWidgetLabel"],
        label[data-testid="stWidgetLabel"] p {
            color: var(--text-primary) !important;
            font-weight: 600 !important;
            font-size: 0.875rem !important;
            margin-bottom: 4px !important;
        }
        div[data-baseweb="input"],
        div[data-baseweb="base-input"],
        div[data-testid="stTextInput"] div[data-baseweb="input"] {
            background-color: #FFFFFF !important;
            background: #FFFFFF !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out !important;
        }
        div[data-baseweb="input"]:focus-within,
        div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
            border-color: var(--brand-primary) !important;
            box-shadow: 0 0 0 1px var(--brand-primary) !important;
        }
        div[data-baseweb="input"] input {
            color: #0F172A !important;
            background-color: transparent !important;
            font-family: var(--font-sans) !important;
            font-size: 0.95rem !important;
        }
        div[data-baseweb="input"] input::placeholder {
            color: var(--text-muted) !important;
            opacity: 1 !important;
        }
        div[data-baseweb="input"] button,
        div[data-baseweb="input"] svg {
            color: var(--text-secondary) !important;
            fill: var(--text-secondary) !important;
        }

        /* Nút hành động chính (Primary CTA & Form Submit Button) - Chuẩn Xanh Đơn sắc #2563EB */
        button[kind="primary"],
        .stButton > button[type="primary"],
        .stButton > button[kind="primary"],
        .stButton > button[data-testid="baseButton-primary"],
        div[data-testid="stFormSubmitButton"] > button,
        button[kind="primaryFormSubmit"] {
            background-color: #2563EB !important;
            background: #2563EB !important;
            border-color: #1D4ED8 !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
            font-family: var(--font-sans) !important;
            box-shadow: 0 1px 3px rgba(37, 99, 235, 0.25) !important;
            transition: all 0.2s ease !important;
        }
        button[kind="primary"]:hover,
        .stButton > button[type="primary"]:hover,
        .stButton > button[data-testid="baseButton-primary"]:hover,
        div[data-testid="stFormSubmitButton"] > button:hover {
            background-color: #1D4ED8 !important;
            background: #1D4ED8 !important;
            border-color: #1E40AF !important;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3) !important;
            color: #FFFFFF !important;
        }

        /* Nút phụ (Secondary Button) */
        .stButton > button[kind="secondary"],
        .stButton > button[data-testid="baseButton-secondary"],
        .stButton > button:not([kind="primary"]) {
            background-color: var(--bg-surface) !important;
            background: var(--bg-surface) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 8px !important;
            font-weight: 600 !important;
            font-family: var(--font-sans) !important;
            transition: all 0.15s ease-in-out !important;
        }
        .stButton > button[kind="secondary"]:hover,
        .stButton > button[data-testid="baseButton-secondary"]:hover,
        .stButton > button:not([kind="primary"]):hover {
            background-color: #F8FAFC !important;
            background: #F8FAFC !important;
            border-color: #CBD5E1 !important;
            color: #2563EB !important;
        }

        /* KPI Metric Cards - Chuẩn Xanh Đơn sắc */
        .metric-box-blue {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 16px 18px;
            transition: all 0.2s ease;
            box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        }
        .metric-box-blue:hover {
            border-color: #93C5FD;
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(37, 99, 235, 0.08);
        }
        .metric-label-blue {
            font-size: 0.75rem;
            color: #64748B;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.03em;
        }
        .metric-value-blue {
            font-size: 1.75rem;
            font-weight: 800;
            color: #0F172A;
            margin-top: 4px;
            font-feature-settings: "tnum";
        }

        /* Hero Recommendation Card - Xanh Đơn sắc */
        .hero-rec-blue {
            background: linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 100%);
            border: 1.5px solid #BFDBFE;
            border-radius: 14px;
            padding: 22px 24px;
            margin-bottom: 20px;
            position: relative;
            overflow: hidden;
        }
        .hero-rec-blue::before {
            content: "";
            position: absolute;
            top: 0; left: 0; width: 6px; height: 100%;
            background: #2563EB;
        }

        /* Topic Card v2 - Xanh Đơn sắc */
        .topic-card-v2-blue {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 16px;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            cursor: pointer;
        }
        .topic-card-v2-blue:hover {
            border-color: #2563EB;
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.1);
            transform: translateY(-3px);
        }
        .topic-card-focus-blue {
            border: 2px solid #2563EB !important;
            background: #F8FAFC;
            box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.12) !important;
        }

        /* AI Tutor Card - Xanh Đơn sắc (Tránh hoàn toàn màu tím) */
        .ai-tutor-box-blue {
            background: #F0F9FF;
            border: 1.5px solid #BAE6FD;
            border-radius: 14px;
            padding: 20px;
            margin-top: 16px;
        }
        .ai-tutor-badge-blue {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #E0F2FE;
            color: #0369A1;
            font-weight: 700;
            font-size: 0.8rem;
            padding: 4px 12px;
            border-radius: 9999px;
            margin-bottom: 12px;
        }

        /* 4 Semantic Skill Badges */
        .skill-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            line-height: 1;
            letter-spacing: 0.01em;
            border: 1px solid transparent;
            font-family: var(--font-sans);
        }

        /* 🟢 Đã nắm vững */
        .skill-mastered {
            background-color: #DCFCE7 !important;
            color: #15803D !important;
            border-color: #86EFAC !important;
        }

        /* 🟡 Bài học hôm nay */
        .skill-focus {
            background-color: #FEF3C7 !important;
            color: #B45309 !important;
            border-color: #FCD34D !important;
        }

        /* 🔴 Cần củng cố */
        .skill-review {
            background-color: #FFE4E6 !important;
            color: #BE123C !important;
            border-color: #FDA4AF !important;
        }

        /* ⚪ Chưa mở khóa */
        .skill-locked {
            background-color: #F1F5F9 !important;
            color: #475569 !important;
            border-color: #CBD5E1 !important;
        }

        /* Khung Gia sư AI (AI Coach Card) */
        .ai-tutor-card {
            background-color: var(--ai-coach-bg);
            border-left: 4px solid var(--ai-coach-accent);
            border-top: 1px solid var(--ai-coach-border);
            border-right: 1px solid var(--ai-coach-border);
            border-bottom: 1px solid var(--ai-coach-border);
            border-radius: 0 10px 10px 0;
            padding: 16px 20px;
            margin: 12px 0;
            color: var(--text-primary);
            font-size: 0.95rem;
            line-height: 1.65;
            max-width: 68ch;
        }
        .ai-tutor-card strong {
            color: var(--ai-coach-accent);
        }

        /* Tabular Numbers cho tỷ lệ phần trăm và câu hỏi */
        .tabular-nums {
            font-family: var(--font-mono) !important;
            font-variant-numeric: tabular-nums !important;
        }

        /* Thương hiệu PrepAI English bên sidebar */
        .brand-header {
            padding: 8px 0 16px 0;
            border-bottom: 1px solid #1E293B;
            margin-bottom: 16px;
        }
        .brand-logo-text {
            font-size: 1.25rem;
            font-weight: 800;
            color: #FFFFFF !important;
            letter-spacing: -0.03em;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .brand-tagline {
            font-size: 0.75rem;
            color: #94A3B8 !important;
            margin-top: 4px;
        }

        /* Card hồ sơ học viên trên sidebar */
        .learner-profile-card {
            background-color: #1E293B;
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 16px;
        }
        .learner-name {
            font-size: 0.9rem;
            font-weight: 700;
            color: #F8FAFC !important;
        }
        .learner-status {
            font-size: 0.75rem;
            color: #38BDF8 !important;
            margin-top: 2px;
        }

        /* Mini card hiển thị mục tiêu đang chinh phục */
        .target-goal-card {
            background-color: #1E293B;
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 20px;
        }
        .goal-label {
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #94A3B8 !important;
            font-weight: 700;
        }
        .goal-title {
            font-size: 0.85rem;
            color: #F8FAFC !important;
            font-weight: 600;
            margin-top: 4px;
        }
        /* FLOATING CHATBOT BUTTON & CHAT BUBBLES (DESIGN.md - scoped to anchor) */
        .st-key-floating_chatbot_anchor div[data-testid="stPopover"] {
            position: fixed !important;
            bottom: 24px !important;
            right: 28px !important;
            z-index: 999999 !important;
        }
        .st-key-floating_chatbot_anchor div[data-testid="stPopover"] > button {
            background: #2563EB !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 9999px !important;
            padding: 12px 20px !important;
            font-size: 0.95rem !important;
            font-weight: 700 !important;
            box-shadow: 0 8px 24px rgba(37, 99, 235, 0.35) !important;
            transition: all 0.2s ease !important;
        }
        .st-key-floating_chatbot_anchor div[data-testid="stPopover"] > button:hover {
            background: #1D4ED8 !important;
            transform: scale(1.05) !important;
            box-shadow: 0 12px 28px rgba(37, 99, 235, 0.45) !important;
        }
        .chat-bubble-user {
            background: #2563EB;
            color: white;
            padding: 10px 14px;
            border-radius: 14px 14px 2px 14px;
            margin: 6px 0;
            font-size: 0.88rem;
            max-width: 85%;
            margin-left: auto;
        }
        .chat-bubble-ai {
            background: #F1F5F9;
            color: #0F172A;
            border: 1px solid #E2E8F0;
            padding: 10px 14px;
            border-radius: 14px 14px 14px 2px;
            margin: 6px 0;
            font-size: 0.88rem;
            max-width: 90%;
            margin-right: auto;
            line-height: 1.5;
        }
        /* IELTS Tags Badge (Reading & Listening UI Specs) */
        .badge-tag {
            display: inline-block;
            background-color: #1E293B;
            color: #E2E8F0;
            border-radius: 12px;
            padding: 3px 10px;
            font-size: 0.76rem;
            font-weight: 600;
            margin: 2px 6px 2px 0;
        }
        </style>
        """
        st.markdown(css, unsafe_allow_html=True)
