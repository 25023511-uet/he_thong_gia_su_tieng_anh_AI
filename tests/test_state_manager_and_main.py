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

# Mock streamlit nếu môi trường chưa cài đặt streamlit
if "streamlit" not in sys.modules:
    mock_st = MagicMock()
    mock_st.session_state = {}
    sys.modules["streamlit"] = mock_st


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
    assert st.session_state["selected_target_node_id"] == "N8"
    assert st.session_state["draft_answers"] == {}
    assert st.session_state["quiz_submitted"] is False
    assert st.session_state["ai_explanations_cache"] == {}


def test_weakness_to_mastery_pct_formatter():
    """Kiểm tra công thức toán học quy đổi Điểm yếu (0.0-10.0) sang Độ Vững Kiến thức (%)"""
    from ui.state_manager import SessionStateManager

    # Điểm yếu 3.5 -> Độ vững 65%
    assert SessionStateManager.weakness_to_mastery_pct(3.5) == 65
    # Điểm yếu 0.0 -> Độ vững 100%
    assert SessionStateManager.weakness_to_mastery_pct(0.0) == 100
    # Điểm yếu 10.0 -> Độ vững 0%
    assert SessionStateManager.weakness_to_mastery_pct(10.0) == 0
    # Điểm yếu 6.5 -> Độ vững 35%
    assert SessionStateManager.weakness_to_mastery_pct(6.5) == 35


def test_get_skill_status_label():
    """Kiểm tra 4 nhãn trạng thái thương mại tiếng Việt và CSS Badge Class"""
    from ui.state_manager import SessionStateManager

    # 1. Nút trọng tâm hôm nay (is_focus=True luôn ưu tiên cao nhất)
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=6.0, is_unlocked=True, is_focus=True
    )
    assert label == "Bài học hôm nay"
    assert badge == "skill-focus"

    # 2. Nút chưa mở khóa
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=2.0, is_unlocked=False, is_focus=False
    )
    assert label == "Chưa mở khóa"
    assert badge == "skill-locked"

    # 3. Nút đã nắm vững (weakness <= 3.5 và đã mở khóa)
    label, badge = SessionStateManager.get_skill_status_label(
        weakness_score=3.2, is_unlocked=True, is_focus=False, pass_threshold=3.5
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
        ".skill-mastered",
        ".skill-focus",
        ".skill-review",
        ".skill-locked",
        "Plus Jakarta Sans",
        "JetBrains Mono",
        "tabular-nums",
    ]

    for token in required_tokens:
        assert token in css_string, f"CSS bị thiếu token quan trọng: {token}"
