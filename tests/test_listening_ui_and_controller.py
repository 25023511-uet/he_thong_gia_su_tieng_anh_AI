"""
Unit Tests for ListeningController, ReadingController Full-Test Extensions, AppContainer Wiring, and ListeningView UI.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import streamlit as _st

_root_dir = Path(__file__).resolve().parent.parent
if str(_root_dir) not in sys.path:
    sys.path.insert(0, str(_root_dir))

if not hasattr(_st, "session_state") or not isinstance(_st.session_state, dict):
    _st.session_state = {}
if not isinstance(getattr(_st, "markdown", None), MagicMock):
    _st.markdown = MagicMock()

from ai.adapters import MockLLMAdapter
from app.container import bootstrap_application
from controllers.listening_controller import ListeningController
from controllers.reading_controller import ReadingController
from models.dto import ChatResponseDTO
from services.listening_service import ListeningService
from services.reading_service import ReadingService
from ui.listening_view import ListeningView


class _StubListeningAdapter(MockLLMAdapter):
    def call_api_chat(self, query: str = "", conversation_id: str = "", user_id: str = "s", **kwargs) -> ChatResponseDTO:
        return ChatResponseDTO(
            answer=(
                "1. **🔍 Phân tích Bẫy nghe**: Người nói tự đính chính từ 14th sang 15th.\n"
                "2. **📌 Trích dẫn Dẫn chứng**: Tại [00:30]: 'let us make it the 15th of October'.\n"
                "3. **💡 Mẹo Ngữ âm & Từ vựng**: Chú ý các liên từ tương phản như but, actually."
            ),
            conversation_id=conversation_id,
            success=True,
        )


def test_bootstrap_initializes_listening_and_reading():
    container = bootstrap_application()
    assert container.reading_service is not None
    assert container.reading_controller is not None
    assert container.listening_service is not None
    assert container.listening_controller is not None

    r_tests = container.reading_controller.get_all_tests()
    assert r_tests.success is True
    assert len(r_tests.data) >= 1
    assert r_tests.data[0].total_questions == 40

    l_exams = container.listening_controller.get_all_exams()
    assert l_exams.success is True
    assert len(l_exams.data) >= 2


def test_reading_controller_full_test_methods():
    ctrl = ReadingController(reading_service=ReadingService(llm_adapter=MockLLMAdapter(latency_ms=0)))

    tests_res = ctrl.get_all_tests()
    assert tests_res.success is True
    assert len(tests_res.data) == 1

    test_res = ctrl.get_test_by_id("ielts_actual_test_01")
    assert test_res.success is True
    assert test_res.data is not None
    assert ctrl.get_test_by_id("   ").success is False

    test = test_res.data
    all_answers = {q.id: q.correct_option for p in test.passages for q in p.questions}

    full_grade = ctrl.grade_full_test(test=test, user_answers=all_answers, time_taken_seconds=1800)
    assert full_grade.success is True
    assert full_grade.data.total_questions == 40
    assert full_grade.data.correct_count == 40
    assert full_grade.data.band_score == 9.0
    assert full_grade.data.time_taken_seconds == 1800

    partial_grade = ctrl.grade_full_test(
        test=test,
        user_answers=all_answers,
        selected_passage_numbers=[1, 3],
        time_taken_seconds=900,
    )
    assert partial_grade.success is True
    assert partial_grade.data.total_questions == 27
    assert partial_grade.data.correct_count == 27
    assert len(partial_grade.data.passage_results) == 2
    assert ctrl.grade_full_test(None, {}).success is False  # type: ignore[arg-type]


def test_listening_controller_validation_and_flows():
    service = ListeningService(llm_adapter=_StubListeningAdapter(latency_ms=0))
    ctrl = ListeningController(listening_service=service)

    exams_res = ctrl.get_all_exams()
    assert exams_res.success is True
    assert len(exams_res.data) >= 2

    assert ctrl.get_exam_by_id("   ").success is False
    assert ctrl.get_exam_by_id("unknown_exam_id").success is False
    exam_res = ctrl.get_exam_by_id("listening_ielts_01")
    assert exam_res.success is True
    exam = exam_res.data
    assert exam is not None

    search_hit = ctrl.search_exams("Cambridge")
    assert search_hit.success is True
    assert len(search_hit.data) >= 1
    assert ctrl.search_exams("").success is True

    # Grading Full 40q & single Recording
    perfect_answers = {q.id: q.correct_answers[0] for q in exam.all_questions}
    grade_full = ctrl.grade_submission(exam=exam, user_answers=perfect_answers, time_taken_seconds=1200)
    assert grade_full.success is True
    assert grade_full.data.band_score == 9.0
    assert grade_full.data.total_questions == 40

    grade_sec1 = ctrl.grade_submission(
        exam=exam,
        user_answers=perfect_answers,
        time_taken_seconds=300,
        selected_section_orders=[1],
    )
    assert grade_sec1.success is True
    assert grade_sec1.data.total_questions == 10
    assert ctrl.grade_submission(None, {}).success is False  # type: ignore[arg-type]

    # AI Explain & Q&A Validation
    assert ctrl.explain_question(None, "lis_01_q02", "14th").success is False  # type: ignore[arg-type]
    assert ctrl.explain_question(exam, "   ", "14th").success is False
    expl_res = ctrl.explain_question(exam=exam, question_id="lis_01_q02", user_answer="14th", user_id=9)
    assert expl_res.success is True
    assert expl_res.data is not None
    assert "bẫy" in expl_res.data.trap_analysis.lower()

    assert ctrl.ask_ai_about_audioscript(exam, "   ").success is False
    assert ctrl.ask_ai_about_audioscript(exam, "a" * 2001).success is False
    qa_res = ctrl.ask_ai_about_audioscript(exam, "Giải thích [00:30]", section_order=1, user_id=9)
    assert qa_res.success is True
    assert "00:30" in qa_res.data


def test_listening_view_xss_and_e2e_mocked_streamlit(monkeypatch):
    import streamlit as st
    import ui.listening_view as lv_mod

    class _DummyCtx:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

    class _RerunSignal(Exception):
        pass

    escaped_script = ListeningView._format_audioscript_html("[00:15] Hello <script>alert(1)</script>\nNext")
    assert "<script>" not in escaped_script
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in escaped_script
    assert "[00:15]" in escaped_script

    service = ListeningService(llm_adapter=_StubListeningAdapter(latency_ms=0))
    ctrl = ListeningController(listening_service=service)
    view = ListeningView(listening_controller=ctrl)

    fake_state = {
        "listening_in_progress": False,
        "listening_active_exam": None,
        "listening_selected_sections": [],
        "listening_active_section_idx": 0,
        "listening_answers": {},
        "listening_result": None,
        "listening_ai_explanations": {},
        "listening_start_time": None,
        "listening_duration_limit_sec": 1800,
        "listening_auto_submitted": False,
        "listening_qa_history": [],
    }

    warnings = []
    infos = []
    buttons_to_click = set()
    checked_secs = {1: True, 2: False, 3: True, 4: False}
    text_values = {}
    qa_form_state = {"submitted": False, "text": ""}
    rerun_count = {"count": 0}

    monkeypatch.setattr(st, "session_state", fake_state)
    monkeypatch.setattr(lv_mod.st, "session_state", fake_state)
    monkeypatch.setattr(lv_mod, "has_streamlit_context", lambda: False)
    monkeypatch.setattr(lv_mod.st, "markdown", lambda *a, **kw: None)
    monkeypatch.setattr(lv_mod.st, "error", lambda msg: warnings.append(("error", msg)))
    monkeypatch.setattr(lv_mod.st, "warning", lambda msg: warnings.append(("warning", msg)))
    monkeypatch.setattr(lv_mod.st, "info", lambda msg: infos.append(msg))
    monkeypatch.setattr(lv_mod.st, "columns", lambda spec, **kw: [_DummyCtx() for _ in range(len(spec) if isinstance(spec, (list, tuple)) else int(spec))])
    monkeypatch.setattr(lv_mod.st, "container", lambda **kw: _DummyCtx())
    monkeypatch.setattr(lv_mod.st, "expander", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(lv_mod.st, "form", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(lv_mod.st, "spinner", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(lv_mod.st, "chat_message", lambda *a, **kw: _DummyCtx())
    monkeypatch.setattr(lv_mod.st, "selectbox", lambda label, options, index=0, **kw: options[index])
    monkeypatch.setattr(lv_mod.st, "radio", lambda label, options, index=None, **kw: options[index] if index is not None else options[0])
    monkeypatch.setattr(
        lv_mod.st,
        "checkbox",
        lambda label, value=False, key=None, **kw: checked_secs.get(int(key.split("_")[-1]), value)
        if key and key.startswith("sec_cb_")
        else value,
    )
    monkeypatch.setattr(lv_mod.st, "button", lambda label, key=None, **kw: (key in buttons_to_click or label in buttons_to_click))

    def _fake_text_input(label, value="", placeholder="", key=None, **kw):
        if key == "listening_search_input":
            return ""
        if key and key.startswith("listening_qa_input_"):
            return qa_form_state["text"]
        return text_values.get(key, value)

    monkeypatch.setattr(lv_mod.st, "text_input", _fake_text_input)
    monkeypatch.setattr(lv_mod.st, "form_submit_button", lambda *a, **kw: qa_form_state["submitted"])

    def _fake_rerun(*args, **kwargs):
        rerun_count["count"] += 1
        raise _RerunSignal()

    monkeypatch.setattr(lv_mod.st, "rerun", _fake_rerun)

    # 1. Screen 1: Tích 0 Recording -> cảnh báo vàng
    checked_secs.update({1: False, 2: False, 3: False, 4: False})
    buttons_to_click = {"btn_lis_start_selected_listening_ielts_01"}
    view.render(user_id=1)
    assert any(kind == "warning" and "ít nhất 1 Recording" in msg for kind, msg in warnings)

    # 2. Screen 1: Chọn Recording 1 & 3 (20 câu, tỷ lệ thời gian 15 phút = 900s)
    warnings.clear()
    checked_secs.update({1: True, 2: False, 3: True, 4: False})
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["listening_in_progress"] is True
    assert [s.section_order for s in fake_state["listening_selected_sections"]] == [1, 3]
    assert fake_state["listening_duration_limit_sec"] == 900

    # 3. Screen 2: Kiểm tra cảnh báo vượt word_limit, cảnh báo câu thiếu theo Recording & giữ đáp án khi chuyển Recording 3
    fake_state["listening_answers"]["lis_01_q01"] = "Jenny"
    text_values["listening_input_listening_ielts_01_lis_01_q02"] = "fifteenth of October"
    buttons_to_click = {"btn_submit_listening_listening_ielts_01"}
    view.render(user_id=1)
    assert any(kind == "warning" and "giới hạn tối đa 1 từ" in msg for kind, msg in warnings)
    assert any(
        kind == "warning" and "Recording 1" in msg and "Recording 3" in msg
        for kind, msg in warnings
    )

    text_values.clear()
    buttons_to_click = {"btn_switch_lis_sec_3"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["listening_active_section_idx"] == 1
    buttons_to_click = set()
    view.render(user_id=1)
    assert any("Chưa tìm thấy tệp âm thanh" in msg for msg in infos)
    assert fake_state["listening_answers"]["lis_01_q01"] == "Jenny"

    # 4. Nộp bài -> Screen 3 Band Score & Tabs chi tiết cho từng Recording
    captured_tabs = []

    def _fake_tabs(labels):
        captured_tabs.append(list(labels))
        return [_DummyCtx() for _ in labels]

    monkeypatch.setattr(lv_mod.st, "tabs", _fake_tabs, raising=False)
    fake_state["listening_start_time"] = 2000.0
    monkeypatch.setattr(lv_mod.time, "time", lambda: 2120.0)
    buttons_to_click = {"btn_force_submit_listening_listening_ielts_01"}
    fake_state["listening_confirm_early_submit"] = True
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["listening_result"] is not None
    assert fake_state["listening_result"].total_questions == 20
    assert len(fake_state["listening_result"].section_results) == 2
    assert fake_state["listening_result"].time_taken_seconds == 120

    # Render Screen 3 một lần nữa để xác nhận st.tabs nhận đúng 2 tab Recording
    buttons_to_click = set()
    view.render(user_id=1)
    assert len(captured_tabs) >= 1
    assert any("Recording 1" in lbl for lbl in captured_tabs[-1])
    assert any("Recording 3" in lbl for lbl in captured_tabs[-1])

    # 5. Screen 4: Bấm hỏi AI về bẫy nghe câu lis_01_q02 -> lưu cache
    buttons_to_click = {"btn_lis_ai_listening_ielts_01_lis_01_q02"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert "lis_01_q02" in fake_state["listening_ai_explanations"]

    # 6. Screen 5: Hỏi đáp 1-1 về Audioscript
    buttons_to_click = set()
    qa_form_state["submitted"] = True
    qa_form_state["text"] = "Giải thích chỗ 00:30"
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert len(fake_state["listening_qa_history"]) == 2

    # 7. Test tự động nộp bài khi hết giờ
    qa_form_state["submitted"] = False
    buttons_to_click = {"btn_lis_retry_listening_ielts_01"}
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["listening_result"] is None
    fake_state["listening_start_time"] = 1000.0
    monkeypatch.setattr(lv_mod.time, "time", lambda: 5000.0)
    try:
        view.render(user_id=1)
    except _RerunSignal:
        pass
    assert fake_state["listening_result"] is not None
    assert fake_state["listening_auto_submitted"] is True
    assert rerun_count["count"] >= 6


def test_listening_diagram_helper_context_aware_and_speaking_state_reset(monkeypatch):
    import streamlit as st
    import ui.listening_view as lv_mod
    import ui.speaking_view as sv_mod
    from models.listening_models import ListeningQuestion, ListeningQuestionType, ListeningSection
    from ui.speaking_view import SpeakingView

    captured_md = []
    monkeypatch.setattr(lv_mod.st, "markdown", lambda *a, **kw: captured_md.append(str(a[0]) if a else ""))
    generic_sec = ListeningSection(
        section_id="sec_map",
        section_order=2,
        title="City Library Floor Plan",
        audio_url="map.mp3",
        audioscript_text="Turn left at the reception desk.",
        questions=[
            ListeningQuestion(
                id="q_map_1",
                section_order=2,
                type=ListeningQuestionType.MAP_PLAN_DIAGRAM_LABELLING.value,
                stem="Room A: ...",
            )
        ],
    )
    ListeningView._render_diagram_helper(generic_sec)
    assert len(captured_md) == 1
    assert "City Library Floor Plan" in captured_md[0]
    assert "<svg" not in captured_md[0]

    # Kiểm tra SpeakingView xóa kết quả chấm cũ khi đổi câu mẫu & không truyền value= xung đột với session_state
    fake_state = {
        "_prev_read_aloud_prompt_id": "RA-01",
        "last_read_aloud_result": "stale_result",
    }
    captured_ti_kwargs = {}

    class _DummySpeakingService:
        def get_sample_prompts(self, mode):
            return [
                {"id": "RA-02", "level": "B1", "title": "Second Prompt", "sample_text": "She goes to school every day.", "tips": "Ending /s/"}
            ]

    monkeypatch.setattr(st, "session_state", fake_state)
    monkeypatch.setattr(sv_mod.st, "session_state", fake_state)
    monkeypatch.setattr(sv_mod.st, "selectbox", lambda label, options, **kw: options[0])
    monkeypatch.setattr(sv_mod.st, "checkbox", lambda label, value=False, **kw: True if "Demo Mode" in label else False)
    monkeypatch.setattr(sv_mod.st, "radio", lambda label, options, **kw: options[0])
    monkeypatch.setattr(sv_mod.st, "info", lambda *a, **kw: None)
    monkeypatch.setattr(sv_mod.st, "markdown", lambda *a, **kw: None)
    monkeypatch.setattr(sv_mod.st, "button", lambda *a, **kw: False)

    def _fake_sv_text_input(label, **kw):
        captured_ti_kwargs.update(kw)
        return fake_state.get(kw.get("key", ""), "")

    monkeypatch.setattr(sv_mod.st, "text_input", _fake_sv_text_input)

    sv = SpeakingView(speaking_service=_DummySpeakingService())
    sv._render_read_aloud_tab(user_id=1)

    assert fake_state["last_read_aloud_result"] is None
    assert "value" not in captured_ti_kwargs
    assert captured_ti_kwargs.get("key") == "mock_transcript_read_aloud_RA-02"


def test_reading_service_uses_reading_repo_and_rejects_unknown_test_id():
    from models.reading_models import ReadingPassage, ReadingQuestion

    mock_repo = MagicMock()
    db_passages = [
        ReadingPassage(
            id=f"db_p{idx}",
            title=f"Passage {idx}: Sample DB Topic",
            passage_number=idx,
            passage=f"Paragraph content {idx}",
            questions=[
                ReadingQuestion(
                    id=f"db_q{idx}",
                    type="MULTIPLE_CHOICE",
                    stem="Question?",
                    options={"A": "1", "B": "2", "C": "3", "D": "4"},
                    correct_option="A",
                    explanation="Because A.",
                )
            ],
        )
        for idx in (3, 1, 2)
    ]
    mock_repo.get_all_passages.return_value = db_passages

    svc = ReadingService(reading_repo=mock_repo, llm_adapter=MockLLMAdapter(latency_ms=0))
    mock_repo.get_all_passages.assert_called_once()
    tests = svc.get_all_tests()
    assert len(tests) == 1
    assert [p.passage_number for p in tests[0].passages] == [1, 2, 3]
    assert svc.get_test_by_id("unknown_test_id") is None

    ctrl = ReadingController(reading_service=svc)
    missing_res = ctrl.get_test_by_id("unknown_test_id")
    assert missing_res.success is False

    # Fallback sang JSON khi repo trả về rỗng
    empty_repo = MagicMock()
    empty_repo.get_all_passages.return_value = []
    svc_fallback = ReadingService(reading_repo=empty_repo, llm_adapter=MockLLMAdapter(latency_ms=0))
    assert len(svc_fallback.get_all_tests()) >= 1
    assert svc_fallback.get_all_tests()[0].total_questions == 40


def test_listening_controller_persists_attempt_and_reads_history():
    from services.listening_provider import InMemoryListeningProvider
    from models.listening_models import ListeningExam, ListeningQuestion, ListeningSection

    exam = ListeningExam(
        id="exam_db_test",
        title="Exam DB Save Attempt",
        sections=[
            ListeningSection(
                section_id="sec_1",
                section_order=1,
                title="Sec 1",
                audio_url="a.mp3",
                audioscript_text="[00:01] Hello",
                questions=[
                    ListeningQuestion(
                        id="q_1",
                        section_order=1,
                        type="FORM_COMPLETION",
                        stem="Name: ...",
                        correct_answers=["Alice"],
                        explanation="Alice",
                    )
                ],
            )
        ],
    )
    mock_repo = MagicMock()
    mock_repo.get_all_exams.return_value = [exam]
    mock_repo.save_attempt.return_value = True
    mock_repo.get_user_attempts.return_value = [{"id": "att_1", "exam_id": "exam_db_test", "band_score": 9.0}]

    svc = ListeningService(
        provider=InMemoryListeningProvider([exam]),
        llm_adapter=MockLLMAdapter(latency_ms=0),
        repository=mock_repo,
    )
    ctrl = ListeningController(listening_service=svc)

    grade_res = ctrl.grade_submission(exam=exam, user_answers={"q_1": "Alice"}, time_taken_seconds=120, user_id=7)
    assert grade_res.success is True
    mock_repo.save_attempt.assert_called_once()
    saved_payload = mock_repo.save_attempt.call_args[0][0]
    assert saved_payload["user_id"] == 7
    assert saved_payload["exam_id"] == "exam_db_test"

    hist_res = ctrl.get_user_attempts(7)
    assert hist_res.success is True
    assert len(hist_res.data) == 1
    assert ctrl.get_user_attempts(0).success is False


def test_speaking_controller_bootstrap_and_service_response():
    from controllers.speaking_controller import SpeakingController

    container = bootstrap_application()
    assert container.speaking_controller is not None
    assert isinstance(container.speaking_controller, SpeakingController)

    ctrl = container.speaking_controller
    prompts_res = ctrl.get_sample_prompts()
    assert prompts_res.success is True
    assert len(prompts_res.data) >= 2

    invalid_res = ctrl.evaluate_read_aloud(user_id=0, prompt_id="RA-01", sample_text="Hello", audio_bytes=b"12345678901")
    assert invalid_res.success is False

    assert ctrl.configure_demo_mode(True, "I usually wake up at six").success is True
    eval_res = ctrl.evaluate_read_aloud(
        user_id=1,
        prompt_id="RA-01",
        sample_text="I usually wake up at six",
        audio_bytes=b"RIFF____WAVEfmt " + b"\x00" * 32,
        filename="demo.wav",
    )
    assert eval_res.success is True
    assert eval_res.data is not None

    sum_res = ctrl.get_progress_summary(user_id=1)
    assert sum_res.success is True
    assert sum_res.data["total_sessions"] >= 1


def test_dify_adapter_auto_recovery_and_retry(monkeypatch):
    import time as time_mod
    from ai.adapters import DifyAdapter

    monkeypatch.setattr(time_mod, "sleep", lambda _s: None)
    adapter = DifyAdapter()
    adapter.max_retries = 2

    class _Resp:
        def __init__(self, status_code, text="", json_data=None):
            self.status_code = status_code
            self.text = text
            self._json = json_data or {}

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

        def json(self):
            return self._json

    # Lần 1: 404 conversation not found -> reset conversation_id & gọi lại (503 transient) -> retry -> 200
    calls = []
    responses = [
        _Resp(404, "conversation not found"),
        _Resp(503, "Model spikes in demand, try again later"),
        _Resp(200, '{"answer":"OK"}', {"answer": "OK"}),
    ]

    def _fake_post(url, json=None, headers=None, timeout=None):
        calls.append(dict(json or {}))
        return responses.pop(0)

    import ai.adapters as adapters_mod
    monkeypatch.setattr(adapters_mod.requests, "post", _fake_post)

    payload = {"conversation_id": "stale-uuid", "query": "hello"}
    res = adapter._execute_dify_request("https://api.dify.ai/v1/chat-messages", payload, {}, is_chat=True)
    assert res.status_code == 200
    assert len(calls) == 3
    assert calls[0]["conversation_id"] == "stale-uuid"
    assert calls[1]["conversation_id"] == ""


def test_ui_layer_no_direct_service_or_ai_imports():
    import re

    ui_dir = Path(__file__).resolve().parent.parent / "ui"
    pattern = re.compile(r"^\s*(?:from|import)\s+(?:services|ai|repositories|database)\b", re.MULTILINE)
    violations = []
    for py_file in sorted(ui_dir.glob("*.py")):
        content = py_file.read_text(encoding="utf-8")
        if pattern.search(content):
            violations.append(py_file.name)
    assert violations == [], f"Phát hiện UI import trực tiếp tầng dưới: {violations}"
