"""
Unit Test cho DiagnosticService và QuizGradingService (UT-05, UT-06).
"""

try:
    import pytest
except ImportError:
    class _MockPytestRaises:
        def __init__(self, expected_exc):
            self.expected_exc = expected_exc
        def __enter__(self):
            return self
        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is None:
                raise AssertionError(f"Expected exception {self.expected_exc.__name__} was not raised.")
            return issubclass(exc_type, self.expected_exc)
    class _MockPytest:
        raises = _MockPytestRaises
    pytest = _MockPytest()

from models.enums import QuizType
from models.quiz_models import Question
from services.diagnostic_service import DiagnosticService
from services.grading_service import QuizGradingService
from utils.exceptions import DuplicateSubmissionError


def test_calculate_initial_weakness():
    # Đúng 2/2 -> error_rate = 0 -> weakness = 1.00 (Thành thạo)
    assert DiagnosticService.calculate_initial_weakness(2, 2) == 1.00

    # Đúng 1/2 -> error_rate = 0.5 -> weakness = 5.50 (Trung bình)
    assert DiagnosticService.calculate_initial_weakness(1, 2) == 5.50

    # Đúng 0/2 -> error_rate = 1.0 -> weakness = 10.00 (Hổng nặng)
    assert DiagnosticService.calculate_initial_weakness(0, 2) == 10.00


def test_diagnostic_test_full_flow():
    diag_service = DiagnosticService()
    session = diag_service.create_diagnostic_session(user_id=1, per_node_limit=2)
    assert session.total_questions == 16
    assert session.quiz_type == QuizType.DIAGNOSTIC

    # Giả lập học sinh làm bài: N1 làm đúng cả 2 câu, N2 làm sai cả 2 câu
    submitted_answers = {}
    for idx, q in enumerate(session.questions, start=1):
        if q.node_id == "N1":
            submitted_answers[idx] = q.correct_option  # Đúng
        elif q.node_id == "N2":
            # Chọn sai
            wrong = "A" if q.correct_option != "A" else "B"
            submitted_answers[idx] = wrong
        else:
            submitted_answers[idx] = q.correct_option  # Các nút khác làm đúng

    summary = diag_service.set_initial_weakness(user_id=1, session=session, submitted_answers=submitted_answers)

    assert session.status.value == "COMPLETED"
    assert summary.node_weakness_map["N1"] == 1.00
    assert summary.node_weakness_map["N2"] == 10.00
    assert "N1" in summary.mastered_nodes
    assert "N2" in summary.weak_nodes
    assert summary.suggested_focus_node == "N2"

    # Kiểm tra chống nộp bài lần 2
    with pytest.raises(DuplicateSubmissionError):
        diag_service.set_initial_weakness(user_id=1, session=session, submitted_answers=submitted_answers)


def test_remedial_quiz_grading_and_adaptive_weakness():
    grading_service = QuizGradingService()

    # Tạo 5 câu hỏi ôn tập nút N2
    questions = [
        Question("N2", f"Question {i}?", {"A": "do", "B": "does", "C": "did", "D": "is"}, "B", "Exp")
        for i in range(1, 6)
    ]
    session = grading_service.create_practice_session(user_id=1, node_id="N2", questions=questions)

    # Học sinh đang có điểm yếu là 7.0 (Yếu). Làm đúng cả 5/5 câu (100%)
    answers = {i: "B" for i in range(1, 6)}
    # Công thức: practice_score = 1.0 -> new = 0.4*7.0 + 0.6*1.0 = 2.8 + 0.6 = 3.40 (<= 3.50)
    result = grading_service.grade_session(session, answers, current_weakness=7.00)

    assert result.correct_count == 5
    assert result.score_percentage == 100.0
    assert result.is_passed is True
    assert result.new_weakness == 3.40
    # Đã giảm xuống <= 3.50 -> Nút N2 được tự động mở khóa thành công!
    assert "N2" in result.unlocked_nodes
