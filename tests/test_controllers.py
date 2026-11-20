"""
Unit Tests for Controllers (Module 3 - Application Layer)
Kiểm tra tính đúng đắn của bộ 5 Controllers theo đặc tả REQ.md:
1. AuthController (REQ-01)
2. NavigationController (REQ-04, REQ-05)
3. DashboardController (REQ-10)
4. QuizController (REQ-06, REQ-08, REQ-09)
5. TutorController (REQ-07)
"""

from __future__ import annotations

import pytest

from controllers.auth_controller import AuthController
from controllers.dashboard_controller import DashboardController
from controllers.navigation_controller import NavigationController
from controllers.quiz_controller import QuizController
from controllers.tutor_controller import TutorController
from models.dto import DashboardViewModel, ChatResponseDTO, ExplanationResult, QuizGradingResult, ServiceResponse
from models.enums import QuizType
from models.quiz_models import Question, QuizSession
from models.user import User


def test_auth_controller_flow():
    auth_ctrl = AuthController()

    # 1. Đăng ký thành công
    res_reg = auth_ctrl.register(
        username="ctrl_test_user",
        password="ValidPassword123",
        full_name="Nguyễn Văn Kiểm Thử",
    )
    assert res_reg.success is True
    assert res_reg.data is not None
    assert isinstance(res_reg.data, User)
    assert res_reg.data.username == "ctrl_test_user"

    # 2. Đăng nhập thành công
    res_login = auth_ctrl.login(username="ctrl_test_user", password="ValidPassword123")
    assert res_login.success is True
    assert res_login.data is not None
    assert res_login.data.user_id == res_reg.data.user_id

    # 3. Đăng nhập sai mật khẩu -> fail
    res_fail = auth_ctrl.login(username="ctrl_test_user", password="WrongPassword")
    assert res_fail.success is False
    assert res_fail.error_code in ("VALIDATION_ERROR", "VALIDATION_ERR")

    # 4. Đăng ký để trống trường -> fail
    res_empty = auth_ctrl.register(username="", password="123", full_name="")
    assert res_empty.success is False


def test_navigation_controller_flow():
    nav_ctrl = NavigationController()

    # 1. Chọn mục tiêu N8
    res_path = nav_ctrl.select_target_topic(user_id=1, target_node_id="N8")
    assert res_path.success is True
    assert res_path.data is not None
    assert hasattr(res_path.data, "focus_node_id")
    assert hasattr(res_path.data, "ordered_node_ids")

    # 2. Lấy lộ trình hiện tại
    res_curr = nav_ctrl.get_current_learning_path(user_id=1)
    assert res_curr.success is True
    assert res_curr.data is not None

    # 3. Lỗi input rỗng
    res_invalid = nav_ctrl.select_target_topic(user_id=1, target_node_id="")
    assert res_invalid.success is False


def test_dashboard_controller_flow():
    dash_ctrl = DashboardController()

    res = dash_ctrl.get_dashboard_data(user_id=1)
    assert res.success is True
    assert res.data is not None
    vm: DashboardViewModel = res.data

    assert vm.user_id == 1
    assert vm.target_node_id == "N8"
    assert vm.focus_node_id in vm.knowledge_graph.get_all_nodes()
    assert len(vm.progress_map) == 8
    assert 0 <= vm.average_mastery_pct <= 100
    assert vm.mastered_count + vm.in_progress_count + vm.locked_count == 8


def test_quiz_controller_diagnostic_flow():
    quiz_ctrl = QuizController()

    # 1. Khởi tạo bài thi Diagnostic Test
    res_start = quiz_ctrl.start_diagnostic_quiz(user_id=1)
    assert res_start.success is True
    session: QuizSession = res_start.data
    assert session.quiz_type == QuizType.DIAGNOSTIC
    assert len(session.questions) == 16

    # 2. Nộp bài
    answers = {}
    for q in session.questions:
        answers[q.question_id] = "B"  # Chọn đáp án B cho tất cả câu

    res_submit = quiz_ctrl.submit_quiz(user_id=1, session_id=session.session_id, submitted_answers=answers)
    assert res_submit.success is True
    grading: QuizGradingResult = res_submit.data
    assert grading.total_questions == 16
    assert 0 <= grading.score_percentage <= 100
    assert len(grading.question_results) == 16


def test_quiz_controller_remedial_flow():
    quiz_ctrl = QuizController()

    # 1. Bắt đầu bài ôn tập N2 (dùng Mock LLM fallback an toàn)
    res_start = quiz_ctrl.start_remedial_quiz(user_id=1, node_id="N2", count=5, use_ai_generation=True)
    assert res_start.success is True
    session: QuizSession = res_start.data
    assert len(session.questions) == 5

    # 2. Nộp bài
    answers = {}
    for q in session.questions:
        answers[q.question_id] = q.correct_option  # Làm đúng hết

    res_submit = quiz_ctrl.submit_quiz(user_id=1, session_id=session.session_id, submitted_answers=answers)
    assert res_submit.success is True
    grading: QuizGradingResult = res_submit.data
    assert grading.correct_count == 5
    assert grading.score_percentage == 100.0


def test_tutor_controller_flow():
    tutor_ctrl = TutorController()

    sample_question = Question(
        question_id=101,
        node_id="N2",
        content="She _____ to school every day.",
        options={"A": "go", "B": "goes", "C": "going", "D": "gone"},
        correct_option="B",
        static_explanation="Chủ ngữ số ít 'She' thì hiện tại đơn đi với động từ thêm -es (goes).",
    )

    res = tutor_ctrl.get_error_explanation(
        user_id=1,
        question_id=101,
        wrong_option="C",
        session_id=1,
        question=sample_question,
    )
    assert res.success is True
    exp: ExplanationResult = res.data
    assert exp.selected_option == "C"
    assert exp.explanation_text != ""

    # Lỗi phương án sai không hợp lệ
    res_invalid = tutor_ctrl.get_error_explanation(
        user_id=1,
        question_id=101,
        wrong_option="Z",
        session_id=1,
        question=sample_question,
    )
    assert res_invalid.success is False
    assert res_invalid.error_code in ("VALIDATION_ERROR", "VALIDATION_ERR")


def test_tutor_controller_chat_flow():
    from ai.adapters import MockLLMAdapter
    from services.ai_tutor_service import AITutorService

    mock_tutor_service = AITutorService(llm_adapter=MockLLMAdapter())
    tutor_ctrl = TutorController(ai_tutor_service=mock_tutor_service)

    # 1. Chat câu hỏi thông thường
    res = tutor_ctrl.chat_with_tutor(
        user_id=1,
        message="Khi nào dùng thì hiện tại đơn?",
        conversation_id="test_conv_1",
    )
    assert res.success is True
    assert res.data is not None
    chat_dto: ChatResponseDTO = res.data
    assert chat_dto.answer != ""
    assert chat_dto.conversation_id == "test_conv_1"

    # 2. Chat với message rỗng -> fail
    res_empty = tutor_ctrl.chat_with_tutor(
        user_id=1,
        message="   ",
    )
    assert res_empty.success is False
    assert res_empty.error_code in ("VALIDATION_ERR", "VALIDATION_ERROR")
