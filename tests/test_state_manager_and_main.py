"""
Unit Tests for SessionStateManager and Main UI Routing
Kiểm tra tính đúng đắn của SessionStateManager, các hàm quy đổi định dạng (Formatters),
và cấu trúc CSS token theo chuẩn DESIGN.md và PRODUCT.md.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

# Đảm bảo đường dẫn thư mục gốc luôn được ưu tiên
_root_dir = Path(__file__).resolve().parent.parent
if str(_root_dir) not in sys.path:
    sys.path.insert(0, str(_root_dir))

# Mock streamlit cho môi trường test
import streamlit as _st
if not hasattr(_st, "session_state") or not isinstance(_st.session_state, dict):
    _st.session_state = {}
if not isinstance(getattr(_st, "markdown", None), MagicMock):
    _st.markdown = MagicMock()


def test_session_state_initialization(monkeypatch):
    """Kiểm tra khởi tạo an toàn 10 khóa session_state bắt buộc"""
    import streamlit as st
    st.session_state = {}

    from ui.state_manager import SessionStateManager

    SessionStateManager.initialize_state()

    expected_keys = [
        "app_container",
        "current_user",
        "active_page",
        "selected_target_node_id",
        "current_learning_path",
        "active_quiz_session",
        "draft_answers",
        "quiz_submitted",
        "last_grading_result",
        "ai_explanations_cache",
    ]

    for key in expected_keys:
        assert key in st.session_state, f"Thiếu khóa bắt buộc: {key}"

    assert st.session_state["active_page"] == "DASHBOARD"

    # Kiểm tra navigate_to bao gồm KNOWLEDGE_GRAPH
    SessionStateManager.navigate_to("KNOWLEDGE_GRAPH")
    assert st.session_state["active_page"] == "KNOWLEDGE_GRAPH"
    SessionStateManager.navigate_to("QUIZ")
    assert st.session_state["active_page"] == "QUIZ"
    SessionStateManager.navigate_to("CHAT")
    assert st.session_state["active_page"] == "CHAT"
    SessionStateManager.navigate_to("DASHBOARD")
    assert st.session_state["active_page"] == "DASHBOARD"


def test_weakness_to_mastery_pct_converter():
    """Kiểm tra công thức quy đổi: mastery_pct = int(round((10.0 - weakness_score) * 10))"""
    from ui.state_manager import SessionStateManager

    # Điểm yếu 0.0 -> Thành thạo 100%
    assert SessionStateManager.weakness_to_mastery_pct(0.0) == 100

    # Điểm yếu 2.5 -> Thành thạo 75%
    assert SessionStateManager.weakness_to_mastery_pct(2.5) == 75

    # Điểm yếu 3.5 (ngưỡng an toàn) -> Thành thạo 65%
    assert SessionStateManager.weakness_to_mastery_pct(3.5) == 65

    # Điểm yếu 7.0 -> Thành thạo 30%
    assert SessionStateManager.weakness_to_mastery_pct(7.0) == 30

    # Điểm yếu 10.0 -> Thành thạo 0%
    assert SessionStateManager.weakness_to_mastery_pct(10.0) == 0

    # Kẹp giá trị ngoại vi
    assert SessionStateManager.weakness_to_mastery_pct(-1.0) == 100
    assert SessionStateManager.weakness_to_mastery_pct(15.0) == 0


def test_skill_badge_status_labels():
    """Kiểm tra các nhãn thương mại thân thiện theo DESIGN.md (không dùng thuật ngữ hàn lâm)"""
    from ui.state_manager import SessionStateManager

    # 1. Nút đang khóa
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=5.0, is_unlocked=False, is_focus=False
    )
    assert label == "Chưa mở khóa"
    assert badge == "skill-locked"

    # 2. Nút trọng tâm hôm nay (focus_node)
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=6.0, is_unlocked=True, is_focus=True
    )
    assert label == "Bài học hôm nay"
    assert badge == "skill-focus"

    # 3. Nút đã nắm vững (weakness <= 3.5 và đã mở khóa)
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=2.0, is_unlocked=True, is_focus=False, pass_threshold=3.5
    )
    assert label == "Đã nắm vững"
    assert badge == "skill-mastered"

    # 4. Nút cần củng cố (weakness > 3.5 và đã mở khóa)
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=7.5, is_unlocked=True, is_focus=False, pass_threshold=3.5
    )
    assert label == "Cần củng cố"
    assert badge == "skill-review"


def test_inject_custom_css_tokens():
    """Kiểm tra tính đầy đủ của Design Tokens trong CSS được tiêm vào Streamlit"""
    import streamlit as st
    if not isinstance(st.markdown, MagicMock):
        st.markdown = MagicMock()
    else:
        st.markdown.reset_mock()

    from ui.state_manager import SessionStateManager

    SessionStateManager.inject_custom_css()

    assert st.markdown.called
    css_string = st.markdown.call_args[0][0]

    required_tokens = [
        "--bg-canvas: #F8FAFC",
        "--bg-surface: #FFFFFF",
        "--bg-sidebar: #0F172A",
        "--brand-primary: #4F46E5",
        "--ai-coach-bg: #F5F3FF",
        "--ai-coach-accent: #6D28D9",
        "--skill-mastered-bg: #DCFCE7",
        "--skill-focus-bg: #FEF3C7",
        "--skill-review-bg: #FFE4E6",
        "--skill-locked-bg: #F1F5F9",
    ]

    for token in required_tokens:
        assert token in css_string, f"Thiếu token thiết kế bắt buộc: {token}"

    # Đảm bảo Popover nổi được cô lập theo anchor, không kéo nhầm Popover trên Dashboard
    assert ".st-key-floating_chatbot_anchor div[data-testid=\"stPopover\"]" in css_string
    assert "\n        div[data-testid=\"stPopover\"] {" not in css_string

    # Đảm bảo CSS sidebar không ghi đè font-family lên Material Symbols icon (tránh lỗi keyboard_double)
    assert 'span:not([data-testid="stIconMaterial"])' in css_string
    assert 'section[data-testid="stSidebar"] span,' not in css_string


def test_overall_score_banner_no_markdown_code_block_trap(monkeypatch):
    """Kiểm tra render_overall_score_banner không tạo dòng trống trước thẻ HTML thụt lề >= 4 spaces"""
    import re
    import ui.ielts_shared as shared_mod

    captured_html = []
    monkeypatch.setattr(shared_mod.st, "markdown", lambda body, **kw: captured_html.append(str(body)))

    shared_mod.render_overall_score_banner(
        title="KẾT QUẢ BÀI THI: IELTS ACADEMIC READING ACTUAL TEST 01",
        band_score=3.0,
        score_10=1.5,
        correct_count=2,
        total_questions=13,
        percentage=15.4,
        time_taken_seconds=None,
        summary_feedback="Bạn đạt IELTS Reading Band 3.0 với 2/13 câu đúng.",
        auto_submitted=False,
    )

    assert len(captured_html) == 1
    rendered = captured_html[0]
    assert "Bạn đạt IELTS Reading Band 3.0 với 2/13 câu đúng." in rendered
    assert not re.search(r"\n\s*\n\s{4,}<", rendered)


def test_chat_tutor_view_state_management():
    """Kiểm tra khởi tạo và duy trì trạng thái hội thoại cá nhân hóa của ChatTutorView"""
    import streamlit as st
    from ui.state_manager import SessionStateManager

    st.session_state = {}
    SessionStateManager.initialize_state()
    assert st.session_state["nav_menu_epoch"] == 0
    SessionStateManager.navigate_to("READING")
    assert st.session_state["nav_menu_epoch"] == 1

    from ui.chat_view import ChatTutorView

    chat_view = ChatTutorView()
    # Khi mới initialize_state, tin nhắn đầu là default greeting -> phải tự thay bằng tên học viên
    chat_view._ensure_chat_state("Nguyễn Học Viên")

    assert "chatbot_conversation_id" in st.session_state
    assert "chatbot_messages" in st.session_state
    assert len(st.session_state["chatbot_messages"]) == 1
    assert st.session_state["chatbot_messages"][0]["role"] == "assistant"
    assert "Nguyễn Học Viên" in st.session_state["chatbot_messages"][0]["content"]
