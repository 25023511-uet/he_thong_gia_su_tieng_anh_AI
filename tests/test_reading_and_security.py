"""
Unit Tests for Reading Module, Security Hardening (XSS / Session Isolation), and Regression Checks.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# Đảm bảo đường dẫn gốc dự án nằm trong sys.path
_root_dir = Path(__file__).resolve().parent.parent
if str(_root_dir) not in sys.path:
    sys.path.insert(0, str(_root_dir))

import streamlit as _st

if not hasattr(_st, "session_state") or not isinstance(_st.session_state, dict):
    _st.session_state = {}
if not isinstance(getattr(_st, "markdown", None), MagicMock):
    _st.markdown = MagicMock()

from ai.adapters import DifyAdapter, LLMApiAdapter, MockLLMAdapter
from config.settings import AIConfig
from controllers.reading_controller import ReadingController
from models.dto import ChatResponseDTO, LLMResponse
from models.reading_models import ReadingPassage, ReadingQuestion, ReadingQuestionType
from services.reading_service import ReadingService
from ui.quiz_view import QuizView
from ui.reading_view import ReadingView
from ui.state_manager import SessionStateManager


class _StubReadingLLMAdapter(LLMApiAdapter):
    """Adapter giả lập trả về JSON đọc hiểu có trường hợp trùng ID và câu thiếu options."""

    def call_api_explain(self, prompt: str) -> LLMResponse:
        return LLMResponse(raw_text="{}", model_name="stub", latency_ms=1, success=True)

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        payload = {
            "title": "Academic Stub Passage",
            "topic": "Science",
            "questions": [
                {
                    "id": "q1",
                    "type": "MULTIPLE_CHOICE",
                    "stem": "What is the main idea?",
                    "options": {"A": "Opt A", "B": "Opt B", "C": "Opt C", "D": "Opt D"},
                    "correct_option": "B",
                    "explanation": "Vì đoạn A nêu rõ ý này.",
                },
                {
                    "id": "q1",  # cố ý trùng id để kiểm tra chống trùng
                    "type": "MULTIPLE_CHOICE",
                    "stem": "Second question with duplicate id?",
                    "options": {"A": "Yes", "B": "No"},
                    "correct_option": "A",
                    "explanation": "Dẫn chứng ở câu 2.",
                },
                {
                    "id": "q_invalid",
                    "type": "MULTIPLE_CHOICE",
                    "stem": "Broken question without options",
                    "options": {},
                    "correct_option": "A",
                    "explanation": "Nên bị lọc bỏ.",
                },
            ],
        }
        return LLMResponse(
            raw_text=json.dumps(payload, ensure_ascii=False),
            model_name="stub-llm",
            latency_ms=5,
            success=True,
        )

    def call_api_chat(self, query: str = "", conversation_id: str = "", user_id: str = "s", **kwargs) -> ChatResponseDTO:
        return ChatResponseDTO(answer="ok", conversation_id=conversation_id)


class _FailingReadingLLMAdapter(MockLLMAdapter):
    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        raise RuntimeError("Simulated API outage")


class _StubDifyAdapter(DifyAdapter):
    """Kiểm tra ReadingService định tuyến qua call_api_chat khi dùng DifyAdapter."""

    def __init__(self):
        cfg = AIConfig(provider="dify")
        super().__init__(config=cfg)
        self.chat_called = False
        self.quiz_called = False

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        self.quiz_called = True
        raise AssertionError("Không được gọi call_api_generate_quiz với DifyAdapter cho Reading prompt thuần")

    def call_api_chat(self, query: str = "", conversation_id: str = "", user_id: str = "s", **kwargs) -> ChatResponseDTO:
        self.chat_called = True
        payload = {
            "title": "Dify Generated Reading",
            "topic": "Ecology",
            "questions": [
                {
                    "id": "dq1",
                    "type": "TRUE_FALSE_NOT_GIVEN",
                    "stem": "Plants help purify water.",
                    "options": {"A": "TRUE", "B": "FALSE", "C": "NOT GIVEN"},
                    "correct_option": "A",
                    "explanation": "Đoạn 1 nêu rõ vai trò của thực vật.",
                }
            ],
        }
        return ChatResponseDTO(answer=json.dumps(payload, ensure_ascii=False), success=True)


# ==============================================================================
# 1. ReadingService Tests
# ==============================================================================


def test_reading_service_fallback_bank_and_lookup():
    service = ReadingService(llm_adapter=MockLLMAdapter(latency_ms=0))
    passages = service.get_all_fallback_passages()

    assert len(passages) == 3
    ids = {p.id for p in passages}
    assert ids == {"reading_01", "reading_02", "reading_03"}

    p1 = service.get_passage_by_id("reading_01")
    assert p1 is not None
    assert len(p1.questions) >= 5
    assert service.get_passage_by_id("not_found_id") is None


def test_reading_service_grading_scores():
    service = ReadingService(llm_adapter=MockLLMAdapter(latency_ms=0))
    p1 = service.get_passage_by_id("reading_01")
    assert p1 is not None

    # 100% đúng
    all_correct = {q.id: q.correct_option for q in p1.questions}
    res_full = service.grade_reading(p1, all_correct)
    assert res_full.total_questions == len(p1.questions)
    assert res_full.correct_count == len(p1.questions)
    assert res_full.score_10 == 10.0
    assert res_full.percentage == 100.0
    assert all(d.is_correct for d in res_full.details)

    # Trả lời một phần (1 câu đúng, 1 câu bỏ trống)
    partial = {p1.questions[0].id: p1.questions[0].correct_option}
    res_partial = service.grade_reading(p1, partial)
    assert res_partial.correct_count == 1
    assert res_partial.details[1].user_answer == "Chưa trả lời"
    assert res_partial.score_10 == round((1 / len(p1.questions)) * 10.0, 1)

    # Bài đọc 0 câu hỏi
    empty_passage = ReadingPassage(id="empty", title="Empty", topic="Test", level="A1", passage="Text", questions=[])
    res_empty = service.grade_reading(empty_passage, {})
    assert res_empty.score_10 == 0.0
    assert res_empty.percentage == 0.0
    assert res_empty.details == []


def test_reading_service_ai_generation_dedup_and_filtering():
    service = ReadingService(llm_adapter=_StubReadingLLMAdapter())
    sample_text = "Paragraph A. Scientists discovered an interesting correlation between memory and scent in 2024."

    prompt = service._build_reading_prompt(sample_text, ReadingQuestionType.MATCHING_FEATURES.value, 5, "IELTS 6.5")
    assert "MATCHING FEATURES" in prompt

    p_first = service.generate_reading_exercise(sample_text, ReadingQuestionType.MULTIPLE_CHOICE.value, 3, "IELTS 6.5")
    p_second = service.generate_reading_exercise(sample_text, ReadingQuestionType.MULTIPLE_CHOICE.value, 3, "IELTS 6.5")

    assert p_first.is_ai_generated is True
    assert p_first.id != p_second.id  # Không trùng passage id giữa 2 lần tạo
    assert len(p_first.questions) == 2  # Câu q_invalid không có options bị lọc bỏ
    q_ids = [q.id for q in p_first.questions]
    assert len(set(q_ids)) == len(q_ids)  # Không trùng q.id


def test_reading_service_fallback_on_error_and_dify_routing():
    failing_service = ReadingService(llm_adapter=_FailingReadingLLMAdapter(latency_ms=0))
    res_fallback = failing_service.generate_reading_exercise(
        passage_text="This is a valid English passage with enough length for fallback testing.",
        question_type=ReadingQuestionType.TRUE_FALSE_NOT_GIVEN.value,
    )
    assert res_fallback.is_ai_generated is False
    assert res_fallback.id == "reading_02"

    dify_stub = _StubDifyAdapter()
    dify_service = ReadingService(llm_adapter=dify_stub)
    res_dify = dify_service.generate_reading_exercise(
        passage_text="Reed beds are natural wetland ecosystems that purify contaminated rural wastewater.",
        question_type=ReadingQuestionType.TRUE_FALSE_NOT_GIVEN.value,
    )
    assert dify_stub.chat_called is True
    assert dify_stub.quiz_called is False
    assert res_dify.is_ai_generated is True
    assert res_dify.questions[0].correct_option == "A"


# ==============================================================================
# 2. ReadingController Tests
# ==============================================================================


def test_reading_controller_validation_and_flows():
    service = ReadingService(llm_adapter=_StubReadingLLMAdapter())
    ctrl = ReadingController(reading_service=service)

    passages_res = ctrl.get_fallback_passages()
    assert passages_res.success is True
    assert len(passages_res.data) == 3

    assert ctrl.get_passage_by_id("reading_01").success is True
    assert ctrl.get_passage_by_id("   ").success is False
    assert ctrl.get_passage_by_id("unknown_99").success is False

    # Validate passage_text & count
    assert ctrl.generate_exercise("").success is False
    assert ctrl.generate_exercise("Too short").success is False
    assert ctrl.generate_exercise("A" * 15001).success is False
    assert ctrl.generate_exercise("Valid English academic text with more than twenty characters.", count=0).success is False
    assert ctrl.generate_exercise("Valid English academic text with more than twenty characters.", count=16).success is False

    gen_ok = ctrl.generate_exercise(
        "Valid English academic text with sufficient length for reading analysis.",
        question_type=ReadingQuestionType.MULTIPLE_CHOICE.value,
        count=5,
    )
    assert gen_ok.success is True
    assert gen_ok.data is not None

    assert ctrl.grade_submission(None, {}).success is False  # type: ignore[arg-type]
    grade_ok = ctrl.grade_submission(gen_ok.data, {q.id: q.correct_option for q in gen_ok.data.questions})
    assert grade_ok.success is True
    assert grade_ok.data.score_10 == 10.0


# ==============================================================================
# 3. SessionStateManager & Session Isolation Tests
# ==============================================================================


def test_session_state_reading_and_logout_isolation():
    import streamlit as st

    st.session_state = {"sidebar_sac_nav_menu": "Tổng quan & Lộ trình"}
    SessionStateManager.initialize_state()

    for key in (
        "reading_active_passage",
        "reading_answers",
        "reading_result",
        "reading_mode",
        "reading_awaiting_selection",
        "reading_last_offline_id",
        "reading_notice",
    ):
        assert key in st.session_state

    SessionStateManager.navigate_to("READING")
    assert st.session_state["active_page"] == "READING"
    assert st.session_state["sidebar_sac_nav_menu"] == "Luyện Đọc hiểu (Reading)"

    # Giả lập dữ liệu nhạy cảm của User A đang mở
    dummy_passage = ReadingPassage(
        id="reading_01",
        title="Test",
        topic="Topic",
        level="6.5",
        passage="Content",
        questions=[ReadingQuestion(id="q1", type="MULTIPLE_CHOICE", stem="S?", options={"A": "1"}, correct_option="A")],
    )
    st.session_state["reading_active_passage"] = dummy_passage
    st.session_state["reading_answers"] = {"q1": "A"}
    st.session_state["reading_result"] = "graded"
    st.session_state["reading_radio_reading_01_q1"] = "A"
    st.session_state["radio_s1001_q_1"] = "A. opt"
    st.session_state["diag_radio_1"] = "B. opt"
    st.session_state["chatbot_messages"] = [{"role": "user", "content": "User A secret"}]
    st.session_state["chatbot_conversation_id"] = "conv-secret-user-a"
    st.session_state["last_topic_result"] = {"score": 90}
    st.session_state["reading_custom_passage_input"] = "Secret passage A"

    # Reset bài đọc giữ lại passage
    SessionStateManager.reset_reading_session_state(clear_passage=False)
    assert st.session_state["reading_active_passage"] is dummy_passage
    assert st.session_state["reading_answers"] == {}
    assert st.session_state["reading_result"] is None

    # Đăng xuất: xóa sạch toàn bộ dữ liệu người dùng cũ
    SessionStateManager.reset_all_user_session_state()
    assert st.session_state["current_user"] is None
    assert st.session_state["active_page"] == "DASHBOARD"
    assert st.session_state["reading_active_passage"] is None
    assert st.session_state["chatbot_conversation_id"] == ""
    assert len(st.session_state["chatbot_messages"]) == 1
    assert st.session_state["last_topic_result"] is None
    assert "reading_radio_reading_01_q1" not in st.session_state
    assert "radio_s1001_q_1" not in st.session_state
    assert "diag_radio_1" not in st.session_state
    assert "reading_custom_passage_input" not in st.session_state


# ==============================================================================
# 4. Security & Regression Tests (Logger, XSS Escaping, Passage Formatting)
# ==============================================================================


def test_ai_adapters_logger_and_xss_escaping():
    import ai.adapters as adapters_mod

    assert hasattr(adapters_mod, "logger")
    assert isinstance(adapters_mod.logger, logging.Logger)

    formatted_expl = QuizView._format_markdown_explanation("<script>alert(1)</script>**ok**\nLine 2")
    assert "<script>" not in formatted_expl
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in formatted_expl
    assert "<strong>ok</strong>" in formatted_expl
    assert "<br/>" in formatted_expl

    formatted_passage = ReadingView._format_passage_html("Title\nA. Hello <img src=x onerror=alert(1)>\nworld.")
    assert "<img" not in formatted_passage
    assert "&lt;img src=x onerror=alert(1)&gt;" in formatted_passage
    assert formatted_passage == "Title<br/><br/>A. Hello &lt;img src=x onerror=alert(1)&gt; world."
