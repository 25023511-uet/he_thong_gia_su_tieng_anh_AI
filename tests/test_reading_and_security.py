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

    assert len(passages) >= 3
    ids = {p.id for p in passages}
    assert {"reading_01", "reading_02", "reading_03"}.issubset(ids)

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
        question_type=ReadingQuestionType.MATCHING_INFORMATION.value,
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
    assert len(passages_res.data) >= 3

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
        "reading_active_test",
        "reading_selected_passages",
        "reading_in_progress",
        "reading_test_result",
        "reading_answers",
        "reading_result",
        "reading_mode",
        "reading_awaiting_selection",
        "reading_last_offline_id",
        "reading_notice",
        "listening_active_exam",
        "listening_selected_sections",
        "listening_in_progress",
        "listening_answers",
        "listening_result",
        "listening_ai_explanations",
    ):
        assert key in st.session_state

    SessionStateManager.navigate_to("READING")
    assert st.session_state["active_page"] == "READING"
    assert st.session_state["sidebar_sac_nav_menu"] == "Luyện Đọc hiểu (Reading)"

    SessionStateManager.navigate_to("LISTENING")
    assert st.session_state["active_page"] == "LISTENING"
    assert st.session_state["sidebar_sac_nav_menu"] == "Luyện Nghe hiểu (Listening)"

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
    st.session_state["reading_in_progress"] = True
    st.session_state["reading_answers"] = {"q1": "A"}
    st.session_state["reading_result"] = "graded"
    st.session_state["reading_test_result"] = "graded_test"
    st.session_state["reading_radio_reading_01_q1"] = "A"
    st.session_state["reading_text_reading_01_q2"] = "answer"
    st.session_state["cb_reading_test_01_reading_01"] = True
    st.session_state["listening_in_progress"] = True
    st.session_state["listening_answers"] = {"lis_01_q01": "Jenny"}
    st.session_state["listening_input_listening_ielts_01_lis_01_q01"] = "Jenny"
    st.session_state["sec_cb_listening_ielts_01_1"] = True
    st.session_state["radio_s1001_q_1"] = "A. opt"
    st.session_state["diag_radio_1"] = "B. opt"
    st.session_state["chatbot_messages"] = [{"role": "user", "content": "User A secret"}]
    st.session_state["chatbot_conversation_id"] = "conv-secret-user-a"
    st.session_state["last_topic_result"] = {"score": 90}
    st.session_state["reading_custom_passage_input"] = "Secret passage A"

    # Reset bài đọc giữ lại passage/test đang chọn
    SessionStateManager.reset_reading_session_state(clear_passage=False)
    assert st.session_state["reading_active_passage"] is dummy_passage
    assert st.session_state["reading_in_progress"] is True
    assert st.session_state["reading_answers"] == {}
    assert st.session_state["reading_result"] is None
    assert st.session_state["reading_test_result"] is None

    # Đăng xuất: xóa sạch toàn bộ dữ liệu người dùng cũ
    SessionStateManager.reset_all_user_session_state()
    assert st.session_state["current_user"] is None
    assert st.session_state["active_page"] == "DASHBOARD"
    assert st.session_state["reading_active_passage"] is None
    assert st.session_state["reading_in_progress"] is False
    assert st.session_state["listening_active_exam"] is None
    assert st.session_state["listening_in_progress"] is False
    assert st.session_state["listening_answers"] == {}
    assert st.session_state["chatbot_conversation_id"] == ""
    assert len(st.session_state["chatbot_messages"]) == 1
    assert st.session_state["last_topic_result"] is None
    assert "reading_radio_reading_01_q1" not in st.session_state
    assert "reading_text_reading_01_q2" not in st.session_state
    assert "cb_reading_test_01_reading_01" not in st.session_state
    assert "listening_input_listening_ielts_01_lis_01_q01" not in st.session_state
    assert "sec_cb_listening_ielts_01_1" not in st.session_state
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

    safe_ai_md = ReadingView._format_safe_markdown("<script>x</script>\n**Tip:** *scan*")
    assert "<script>" not in safe_ai_md
    assert "&lt;script&gt;x&lt;/script&gt;" in safe_ai_md
    assert "<strong>Tip:</strong>" in safe_ai_md
    assert "<em>scan</em>" in safe_ai_md


# ==============================================================================
# 5. New Reading Flow (AI Explain, Passage Q&A, Timer & Gemini max_output_tokens)
# ==============================================================================


def test_reading_controller_new_workflow_methods():
    service = ReadingService(llm_adapter=_StubReadingLLMAdapter())
    ctrl = ReadingController(reading_service=service)

    all_res = ctrl.get_all_passages()
    assert all_res.success is True
    assert len(all_res.data) >= 3

    p1 = all_res.data[0]
    grade_res = ctrl.grade_submission(
        passage=p1,
        user_answers={q.id: q.correct_option for q in p1.questions},
        time_taken_seconds=125,
    )
    assert grade_res.success is True
    assert grade_res.data is not None
    assert grade_res.data.score_10 == 10.0
    assert grade_res.data.time_taken_seconds == 125

    expl_ok = ctrl.explain_question(
        passage=p1,
        question_id=p1.questions[0].id,
        user_answer="A",
        user_id=7,
    )
    assert expl_ok.success is True
    assert expl_ok.data is not None
    assert expl_ok.data.question_id == p1.questions[0].id

    assert ctrl.explain_question(None, p1.questions[0].id, "A").success is False  # type: ignore[arg-type]
    assert ctrl.explain_question(p1, "   ", "A").success is False

    qa_ok = ctrl.ask_ai_about_passage(p1, "Explain paragraph A", user_id=7)
    assert qa_ok.success is True
    assert qa_ok.data == "ok"

    assert ctrl.ask_ai_about_passage(p1, "   ").success is False
    assert ctrl.ask_ai_about_passage(p1, "x" * 2001).success is False


def test_reading_and_quiz_timer_helpers_and_state():
    import streamlit as st

    assert ReadingView._format_duration(45) == "45 giây"
    assert ReadingView._format_duration(125) == "2 phút 05 giây"
    assert QuizView._format_duration(45) == "45 giây"
    assert QuizView._format_duration(125) == "2 phút 05 giây"

    st.session_state = {}
    SessionStateManager.initialize_state()
    for key in (
        "reading_ai_explanations",
        "reading_start_time",
        "reading_qa_history",
        "quiz_start_time",
        "quiz_elapsed_seconds",
        "diag_start_time",
        "diag_elapsed_seconds",
    ):
        assert key in st.session_state

    st.session_state["reading_ai_explanations"] = {"q1": "cached"}
    st.session_state["reading_start_time"] = 100.0
    st.session_state["reading_qa_history"] = [{"role": "user", "content": "hi"}]
    st.session_state["quiz_start_time"] = 200.0
    st.session_state["quiz_elapsed_seconds"] = 33
    st.session_state["diag_start_time"] = 300.0
    st.session_state["diag_elapsed_seconds"] = 99

    SessionStateManager.reset_quiz_session_state()
    assert st.session_state["quiz_start_time"] is None
    assert st.session_state["quiz_elapsed_seconds"] is None

    SessionStateManager.reset_reading_session_state(clear_passage=False)
    assert st.session_state["reading_ai_explanations"] == {}
    assert st.session_state["reading_start_time"] is None
    assert len(st.session_state["reading_qa_history"]) == 1

    SessionStateManager.reset_all_user_session_state()
    assert st.session_state["reading_qa_history"] == []
    assert st.session_state["diag_start_time"] is None
    assert st.session_state["diag_elapsed_seconds"] is None


def test_gemini_adapter_chat_respects_max_output_tokens_kwarg():
    from ai.adapters import GeminiAdapter

    adapter = object.__new__(GeminiAdapter)
    adapter.model_name = "gemini-2.5-flash"
    adapter.temperature = 0.4
    adapter._chat_histories = {}

    captured = {}

    class _FakeModels:
        def generate_content(self, model, contents, config):
            captured["max_output_tokens"] = config.get("max_output_tokens")
            return type("_Resp", (), {"text": "Gemini chat ok"})()

    adapter._client = type("_Client", (), {"models": _FakeModels()})()
    adapter._execute_with_retry = lambda call_fn: (call_fn("gemini-2.5-flash"), "gemini-2.5-flash")

    res = adapter.call_api_chat(query="Explain", user_id="student_1", max_output_tokens=1200)
    assert res.success is True
    assert res.answer == "Gemini chat ok"
    assert captured["max_output_tokens"] == 1200


def test_reading_view_markdown_bullets_and_navigation_preservation(monkeypatch):
    import streamlit as st
    import ui.reading_view as rv_mod

    # 1. Kiểm tra định dạng bullet + italic + bold an toàn XSS
    md_html = ReadingView._format_safe_markdown(
        "- **Từ 1:** *olfaction*\n* Từ 2: *amygdala*\n<script>alert(1)</script>"
    )
    assert "• <strong>Từ 1:</strong> <em>olfaction</em>" in md_html
    assert "• Từ 2: <em>amygdala</em>" in md_html
    assert "<script>" not in md_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in md_html

    # 2. Kiểm tra bảo toàn Test, Passage đang xem & đáp án khi rời trang và quay lại READING
    service = ReadingService(llm_adapter=_StubReadingLLMAdapter())
    ctrl = ReadingController(reading_service=service)
    view = ReadingView(reading_controller=ctrl)
    test = ctrl.get_all_tests().data[0]
    p2 = test.passages[1]

    fake_state = {
        "reading_in_progress": True,
        "reading_active_test": test,
        "reading_selected_passages": list(test.passages),
        "reading_active_passage_idx": 1,
        "reading_active_passage": p2,
        "reading_answers": {test.passages[0].questions[0].id: "D", p2.questions[0].id: "A"},
        "reading_test_result": None,
        "reading_result": None,
        "reading_ai_explanations": {},
        "reading_qa_history": [{"role": "user", "content": "keep me"}],
        "reading_start_time": 1000.0,
        "reading_duration_limit_sec": 3600,
    }

    rendered_markdown = []
    monkeypatch.setattr(st, "session_state", fake_state)
    monkeypatch.setattr(rv_mod.st, "session_state", fake_state)
    monkeypatch.setattr(rv_mod, "has_streamlit_context", lambda: False)
    monkeypatch.setattr(rv_mod.time, "time", lambda: 1050.0)
    monkeypatch.setattr(rv_mod.st, "markdown", lambda *args, **kwargs: rendered_markdown.append(str(args[0]) if args else ""))
    monkeypatch.setattr(rv_mod.st, "columns", lambda spec, **kw: [type("_Ctx", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})() for _ in range(len(spec) if isinstance(spec, (list, tuple)) else int(spec))])
    monkeypatch.setattr(rv_mod.st, "container", lambda **kw: type("_Ctx", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})())
    monkeypatch.setattr(rv_mod.st, "expander", lambda *a, **kw: type("_Ctx", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})())
    monkeypatch.setattr(rv_mod.st, "form", lambda *a, **kw: type("_Ctx", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})())
    monkeypatch.setattr(rv_mod.st, "chat_message", lambda *a, **kw: type("_Ctx", (), {"__enter__": lambda s: s, "__exit__": lambda s, *a: False})())
    monkeypatch.setattr(rv_mod.st, "radio", lambda label, options, index=None, **kw: options[index] if index is not None else None)
    monkeypatch.setattr(rv_mod.st, "text_input", lambda *a, **kw: "")
    monkeypatch.setattr(rv_mod.st, "button", lambda *a, **kw: False)
    monkeypatch.setattr(rv_mod.st, "form_submit_button", lambda *a, **kw: False)

    view.render(user_id=1)

    assert fake_state["reading_active_passage_idx"] == 1
    assert fake_state["reading_active_passage"].id == p2.id
    assert fake_state["reading_answers"][test.passages[0].questions[0].id] == "D"
    assert fake_state["reading_answers"][p2.questions[0].id] == "A"
    assert fake_state["reading_qa_history"] == [{"role": "user", "content": "keep me"}]


def test_reading_view_render_e2e_mocked_streamlit(monkeypatch):
    import streamlit as st
    import ui.reading_view as rv_mod

    class _DummyCtx:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    class _RerunSignal(Exception):
        pass

    service = ReadingService(llm_adapter=_StubReadingLLMAdapter())
    ctrl = ReadingController(reading_service=service)
    view = ReadingView(reading_controller=ctrl)

    fake_state = {
        "reading_in_progress": False,
        "reading_active_test": None,
        "reading_selected_passages": [],
        "reading_active_passage_idx": 0,
        "reading_active_passage": None,
        "reading_answers": {},
        "reading_result": None,
        "reading_test_result": None,
        "reading_ai_explanations": {},
        "reading_start_time": None,
        "reading_duration_limit_sec": 3600,
        "reading_auto_submitted": False,
        "reading_qa_history": [],
    }

    warnings = []
    buttons_to_click = set()
    checked_map = {"reading_01": True, "reading_02": False, "reading_03": True}
    radio_selection = {"choice": None}
    qa_form_state = {"submitted": False, "text": ""}
    rerun_count = {"count": 0}

    monkeypatch.setattr(st, "session_state", fake_state)
    monkeypatch.setattr(rv_mod.st, "session_state", fake_state)
    monkeypatch.setattr(rv_mod, "has_streamlit_context", lambda: False)
    monkeypatch.setattr(rv_mod.st, "markdown", lambda *a, **kw: None)
    monkeypatch.setattr(rv_mod.st, "error", lambda msg: warnings.append(("error", msg)))
    monkeypatch.setattr(rv_mod.st, "warning", lambda msg: warnings.append(("warning", msg)))
    monkeypatch.setattr(rv_mod.st, "info", lambda msg: warnings.append(("info", msg)))
    monkeypatch.setattr(rv_mod.st, "columns", lambda spec, **kw: [_DummyCtx() for _ in range(len(spec) if isinstance(spec, (list, tuple)) else int(spec))])
    monkeypatch.setattr(rv_mod.st, "container", lambda **kw: _DummyCtx())
    monkeypatch.setattr(rv_mod.st, "expander", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(rv_mod.st, "form", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(rv_mod.st, "spinner", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(rv_mod.st, "chat_message", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(rv_mod.st, "selectbox", lambda label, options, index=0, **kw: options[index])
    monkeypatch.setattr(
        rv_mod.st,
        "checkbox",
        lambda label, value=False, key=None, **kw: next(
            (v for pid, v in checked_map.items() if key and key.endswith(pid)),
            value,
        ),
    )
    monkeypatch.setattr(rv_mod.st, "radio", lambda label, options, index=None, **kw: radio_selection["choice"])
    monkeypatch.setattr(rv_mod.st, "button", lambda label, key=None, **kw: (key in buttons_to_click or label in buttons_to_click))
    monkeypatch.setattr(rv_mod.st, "text_input", lambda *a, **kw: qa_form_state["text"])
    monkeypatch.setattr(rv_mod.st, "form_submit_button", lambda *a, **kw: qa_form_state["submitted"])

    def _fake_rerun(*args, **kwargs):
        rerun_count["count"] += 1
        raise _RerunSignal()

    monkeypatch.setattr(rv_mod.st, "rerun", _fake_rerun)

    # 1. Screen 1: Không tích Passage nào -> cảnh báo vàng
    checked_map.update({"reading_01": False, "reading_02": False, "reading_03": False})
    buttons_to_click = {"btn_reading_start_selected_ielts_actual_test_01"}
    view.render(user_id=1)
    assert any(kind == "warning" and "ít nhất 1 Passage" in msg for kind, msg in warnings)
    assert fake_state["reading_in_progress"] is False

    # 2. Screen 1: Tích chọn Passage 1 và 3 -> vào không gian làm bài Split Layout (40 phút = 2400s)
    warnings.clear()
    checked_map.update({"reading_01": True, "reading_02": False, "reading_03": True})
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_in_progress"] is True
    assert [p.passage_number for p in fake_state["reading_selected_passages"]] == [1, 3]
    assert fake_state["reading_duration_limit_sec"] == 2400

    # 3. Screen 2: Bấm nộp khi thiếu câu -> cảnh báo nêu rõ Passage và số câu còn thiếu
    buttons_to_click = {"btn_submit_reading_ielts_actual_test_01"}
    view.render(user_id=1)
    assert any(
        kind == "warning" and "chưa chọn đáp án" in msg and "Passage 1" in msg and "Passage 3" in msg
        for kind, msg in warnings
    )
    assert fake_state["reading_test_result"] is None

    # 3b. Bấm nút Sang Passage tiếp theo ở đáy cột phải -> chuyển sang Passage 3
    buttons_to_click = {"btn_reading_next_reading_01"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_active_passage_idx"] == 1
    assert fake_state["reading_active_passage"].passage_number == 3
    # Quay lại Passage 1 để test giải thích câu đầu tiên ở Passage 1
    buttons_to_click = {"btn_reading_prev_reading_03"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_active_passage_idx"] == 0

    # 4. Bấm xác nhận nộp sớm -> chấm điểm Band Score + time_taken_seconds
    fake_state["reading_start_time"] = 1000.0
    monkeypatch.setattr(rv_mod.time, "time", lambda: 1095.0)
    buttons_to_click = {"btn_force_submit_reading_ielts_actual_test_01"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_test_result"] is not None
    assert fake_state["reading_test_result"].total_questions == 27
    assert fake_state["reading_test_result"].time_taken_seconds == 95

    # 5. Bấm gọi AI phân tích câu đầu tiên -> lưu ReadingExplanationResult với extended_knowledge
    first_qid = fake_state["reading_active_passage"].questions[0].id
    buttons_to_click = {f"btn_ai_reading_01_{first_qid}"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert first_qid in fake_state["reading_ai_explanations"]
    assert hasattr(fake_state["reading_ai_explanations"][first_qid], "extended_knowledge")

    # 6. Hỏi đáp 1-1 về bài đọc -> thêm vào reading_qa_history
    buttons_to_click = set()
    qa_form_state["submitted"] = True
    qa_form_state["text"] = "Explain paragraph A"
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert len(fake_state["reading_qa_history"]) == 2
    assert fake_state["reading_qa_history"][0]["content"] == "Explain paragraph A"

    # 7. Bấm Làm lại bài này -> reset đáp án & kết quả nhưng giữ nguyên các Passage đang chọn
    qa_form_state["submitted"] = False
    buttons_to_click = {"btn_retry_reading_ielts_actual_test_01"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_test_result"] is None
    assert fake_state["reading_answers"] == {}
    assert fake_state["reading_ai_explanations"] == {}
    assert fake_state["reading_in_progress"] is True

    # 8. Hết giờ làm bài -> tự động nộp bài (auto-submit)
    fake_state["reading_start_time"] = 1000.0
    fake_state["reading_duration_limit_sec"] = 2400
    buttons_to_click = set()
    monkeypatch.setattr(rv_mod.time, "time", lambda: 5000.0)
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["reading_test_result"] is not None
    assert fake_state["reading_auto_submitted"] is True
    assert rerun_count["count"] >= 5


def test_quiz_dynamic_ai_alert_and_missing_question_numbers(monkeypatch):
    import streamlit as st
    import ui.quiz_view as qv_mod
    from models.enums import QuestionSource, QuizType, SessionStatus
    from models.quiz_models import Question, QuizSession

    st.session_state = {}
    view = QuizView()
    qs = [
        Question(
            question_id=i,
            node_id="N1",
            content=f"Q{i}",
            options={"A": "1", "B": "2"},
            correct_option="A",
            static_explanation="Giải thích mẫu",
            source_type=QuestionSource.AI_GENERATED,
        )
        for i in range(1, 9)
    ]
    sess = QuizSession(
        user_id=1,
        quiz_type=QuizType.REMEDIAL_AI,
        target_node_id="N1",
        session_id=1,
        status=SessionStatus.IN_PROGRESS,
        total_questions=8,
    )
    sess.questions = qs  # type: ignore[attr-defined]
    view._record_quiz_generation_alert(sess)
    kind, msg = st.session_state["quiz_generation_alert"]
    assert kind == "success"
    assert "8 câu hỏi mới bằng AI" in msg

    # Kiểm tra cảnh báo nêu rõ số thứ tự các câu chưa trả lời khi nộp bài
    class _DummyCtx:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    fake_state = {
        "app_container": None,
        "current_user": None,
        "current_quiz_topic": "N1",
        "active_quiz_session": sess,
        "draft_answers": {1: "A", 3: "A", 5: "A", 6: "A", 7: "A", 8: "A"},
        "quiz_submitted": False,
        "quiz_start_time": 100.0,
    }
    captured_warnings = []
    monkeypatch.setattr(st, "session_state", fake_state)
    monkeypatch.setattr(qv_mod.st, "session_state", fake_state)
    monkeypatch.setattr(qv_mod, "_has_streamlit_context", lambda: False)
    monkeypatch.setattr(qv_mod.st, "markdown", lambda *a, **kw: None)
    monkeypatch.setattr(qv_mod.st, "success", lambda *a, **kw: None)
    monkeypatch.setattr(qv_mod.st, "warning", lambda m: captured_warnings.append(m))
    monkeypatch.setattr(qv_mod.st, "columns", lambda spec, **kw: [_DummyCtx() for _ in range(len(spec) if isinstance(spec, (list, tuple)) else int(spec))])
    monkeypatch.setattr(qv_mod.st, "container", lambda **kw: _DummyCtx())
    monkeypatch.setattr(qv_mod.st, "selectbox", lambda label, options, index=0, **kw: options[index])
    monkeypatch.setattr(qv_mod.st, "radio", lambda *a, **kw: None)
    monkeypatch.setattr(qv_mod.st, "button", lambda label, **kw: "Hoàn thành & Nộp bài" in label)

    view.render(user_id=1)
    assert any("Câu 2, 4" in w for w in captured_warnings)
