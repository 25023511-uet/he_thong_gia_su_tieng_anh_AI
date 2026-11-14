"""
Unit Tests for Reading Comprehension Module
Kiểm tra nghiệp vụ Luyện đọc hiểu:
1. Nạp và truy xuất 3 bài đọc IELTS mẫu dự phòng (reading_bank.json)
2. Nghiệp vụ chấm điểm bài đọc hiểu (grade_reading)
3. Sinh bài tập đọc hiểu (generate_reading_exercise) và cơ chế Fallback an toàn
4. Điều phối tầng Controller (ReadingController)
"""

import pytest

from ai.adapters import MockLLMAdapter
from controllers.reading_controller import ReadingController
from models.reading_models import ReadingPassage, ReadingQuestion, ReadingQuestionType
from services.reading_service import ReadingService


@pytest.fixture
def reading_service() -> ReadingService:
    return ReadingService(llm_adapter=MockLLMAdapter())


@pytest.fixture
def reading_controller(reading_service: ReadingService) -> ReadingController:
    return ReadingController(reading_service=reading_service)


def test_fallback_reading_bank_loading(reading_service: ReadingService):
    """Kiểm tra nạp đủ 3 bài đọc IELTS mẫu từ reading_bank.json."""
    passages = reading_service.get_all_fallback_passages()
    assert len(passages) == 3

    p1 = reading_service.get_passage_by_id("reading_01")
    assert p1 is not None
    assert "Follow your nose" in p1.title
    assert len(p1.questions) >= 5
    assert any(q.type == "MATCHING_HEADINGS" for q in p1.questions)

    p2 = reading_service.get_passage_by_id("reading_02")
    assert p2 is not None
    assert "Water Treatment" in p2.title
    assert any(q.type == "TRUE_FALSE_NOT_GIVEN" for q in p2.questions)

    p3 = reading_service.get_passage_by_id("reading_03")
    assert p3 is not None
    assert "Yawning" in p3.title
    assert any(q.type == "MATCHING_INFORMATION" for q in p3.questions)


def test_reading_grading_perfect_score(reading_service: ReadingService):
    """Kiểm tra chấm điểm bài làm đúng 100%."""
    passage = reading_service.get_passage_by_id("reading_02")
    assert passage is not None

    user_answers = {q.id: q.correct_option for q in passage.questions}
    result = reading_service.grade_reading(passage, user_answers)

    assert result.total_questions == len(passage.questions)
    assert result.correct_count == len(passage.questions)
    assert result.score_10 == 10.0
    assert result.percentage == 100.0
    assert all(detail.is_correct is True for detail in result.details)


def test_reading_grading_mixed_score(reading_service: ReadingService):
    """Kiểm tra chấm điểm bài làm có câu đúng câu sai."""
    passage = reading_service.get_passage_by_id("reading_02")
    assert passage is not None

    user_answers = {}
    for idx, q in enumerate(passage.questions):
        # Trả lời sai câu đầu tiên
        if idx == 0:
            user_answers[q.id] = "C" if q.correct_option != "C" else "A"
        else:
            user_answers[q.id] = q.correct_option

    result = reading_service.grade_reading(passage, user_answers)
    assert result.correct_count == len(passage.questions) - 1
    assert result.score_10 < 10.0
    assert result.details[0].is_correct is False
    assert result.details[1].is_correct is True


def test_reading_controller_get_passages(reading_controller: ReadingController):
    """Kiểm tra controller lấy danh sách bài đọc mẫu thành công."""
    res = reading_controller.get_fallback_passages()
    assert res.success is True
    assert res.data is not None
    assert len(res.data) == 3


def test_reading_controller_get_passage_by_id(reading_controller: ReadingController):
    """Kiểm tra controller lấy chi tiết bài đọc theo ID."""
    res_valid = reading_controller.get_passage_by_id("reading_01")
    assert res_valid.success is True
    assert res_valid.data is not None
    assert res_valid.data.id == "reading_01"

    res_invalid = reading_controller.get_passage_by_id("non_existent_id")
    assert res_invalid.success is False
    assert res_invalid.error_code in ("VALIDATION_ERR", "VALIDATION_ERROR")


def test_reading_generate_exercise_fallback_on_mock(reading_controller: ReadingController):
    """Kiểm tra sinh bài đọc tự động: rơi vào fallback bài đọc phù hợp khi mock."""
    res = reading_controller.generate_exercise(
        passage_text="This is a test passage about natural ecosystems and water filtration.",
        question_type="TRUE_FALSE_NOT_GIVEN",
        count=3,
    )
    assert res.success is True
    assert res.data is not None
    # Khi Mock LLM không trả về JSON câu hỏi hợp lệ, hệ thống fallback về bài đọc True/False
    assert len(res.data.questions) > 0


def test_reading_controller_empty_passage_validation(reading_controller: ReadingController):
    """Kiểm tra báo lỗi validation khi người dùng dán bài đọc rỗng."""
    res = reading_controller.generate_exercise(
        passage_text="   ",
        question_type="MATCHING_HEADINGS",
    )
    assert res.success is False
    assert res.error_code in ("VALIDATION_ERR", "VALIDATION_ERROR")
