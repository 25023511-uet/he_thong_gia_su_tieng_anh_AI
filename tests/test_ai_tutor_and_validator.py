"""
Unit Test cho AITutorService, PromptBuilder, AIResponseValidator và cơ chế Fallback (UT-07).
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

from ai.adapters import MockLLMAdapter
from ai.prompt_builder import PromptBuilder
from ai.validator import AIResponseValidator
from models.enums import QuestionSource
from models.quiz_models import Question
from services.ai_tutor_service import AITutorService
from utils.exceptions import AIResponseFormatError


class FailingAdapter(MockLLMAdapter):
    """Adapter giả lập lỗi mạng / lỗi API để kiểm tra cơ chế Fallback an toàn"""
    def call_api_explain(self, prompt: str):
        raise ConnectionError("Mạng Internet bị gián đoạn")

    def call_api_generate_quiz(self, prompt: str):
        raise TimeoutError("Quá thời gian phản hồi từ LLM API")


def test_prompt_builder():
    q = Question(
        node_id="N2",
        content="She ___ not drink coffee.",
        options={"A": "do", "B": "does", "C": "did", "D": "is"},
        correct_option="B",
        static_explanation="Chủ ngữ số ít đi với does.",
    )
    prompt = PromptBuilder.build_explain_error_prompt(q, "A", "Trợ động từ")
    assert "She ___ not drink coffee." in prompt
    assert "Trợ động từ" in prompt
    assert "[A]" in prompt

    quiz_prompt = PromptBuilder.build_generate_quiz_prompt("N2", "Trợ động từ", count=5, weakness_score=8.0)
    assert "N2" in quiz_prompt
    assert "Trợ động từ" in quiz_prompt
    assert "5" in quiz_prompt


def test_validator_success():
    valid_json = """
    ```json
    [
      {
        "content": "He ___ swimming every morning.",
        "options": {"A": "goes", "B": "go", "C": "went", "D": "gone"},
        "correct_option": "A",
        "difficulty": 1,
        "explanation": "Hiện tại đơn với he dùng goes."
      }
    ]
    ```
    """
    dtos = AIResponseValidator.validate_and_parse_questions(valid_json, "N4", expected_count=1)
    assert len(dtos) == 1
    assert dtos[0].content == "He ___ swimming every morning."
    assert dtos[0].correct_option == "A"
    assert len(dtos[0].options) == 4


def test_validator_fails_missing_option():
    # Thiếu phương án D
    invalid_json = """
    [
      {
        "content": "She ___ smart.",
        "options": {"A": "is", "B": "are", "C": "am"},
        "correct_option": "A"
      }
    ]
    """
    with pytest.raises(AIResponseFormatError):
        AIResponseValidator.validate_and_parse_questions(invalid_json, "N1", expected_count=1)


def test_ai_tutor_explain_success():
    service = AITutorService(llm_adapter=MockLLMAdapter())
    q = Question(
        node_id="N1",
        content="They ___ good students.",
        options={"A": "is", "B": "are", "C": "am", "D": "was"},
        correct_option="B",
        static_explanation="They đi với are.",
    )
    res = service.explain_error(user_id=1, question_id=10, wrong_option="A", question=q)
    assert res.is_ai_generated is True
    assert "Gia sư AI" in res.explanation_text
    assert res.correct_option == "B"
    assert res.selected_option == "A"


def test_ai_tutor_explain_fallback_on_network_error():
    # Giả lập rớt mạng -> Hệ thống không sập mà trả về static_explanation
    service = AITutorService(llm_adapter=FailingAdapter())
    q = Question(
        node_id="N1",
        content="They ___ good students.",
        options={"A": "is", "B": "are", "C": "am", "D": "was"},
        correct_option="B",
        static_explanation="They đi với are ở hiện tại.",
    )
    res = service.explain_error(user_id=1, question_id=10, wrong_option="A", question=q)
    assert res.is_ai_generated is False
    assert "They đi với are ở hiện tại." in res.explanation_text
    assert "tiêu chuẩn" in res.explanation_text


def test_ai_tutor_generate_exercises():
    service = AITutorService(llm_adapter=MockLLMAdapter())
    questions = service.generate_exercises(user_id=1, node_id="N2", node_name="Trợ động từ", count=5)
    assert len(questions) == 5
    for q in questions:
        assert q.node_id == "N2"
        assert q.source_type == QuestionSource.AI_GENERATED
        assert q.correct_option in ("A", "B", "C", "D")
        assert len(q.options) == 4


def test_dify_json_explanation_parsing():
    raw_dify_json = """
    {
        "error_type": "Thiếu -s/-es cho ngôi thứ ba số ít (Thì Hiện tại đơn)",
        "explanation": "Đừng lo, bẫy này rất nhiều bạn mắc phải. Từ usually diễn tả thói quen...",
        "advice": "Mẹo nhớ: He/She/It -> thêm S."
    }
    """
    parsed = AIResponseValidator.parse_explanation_response(raw_dify_json)
    assert parsed["error_type"] == "Thiếu -s/-es cho ngôi thứ ba số ít (Thì Hiện tại đơn)"
    assert "Đừng lo" in parsed["explanation"]
    assert "Mẹo nhớ" in parsed["advice"]
    assert "🏷️ Phân loại lỗi sai:" in parsed["formatted_text"]
    assert "📝 Chi tiết giải thích:" in parsed["formatted_text"]
    assert "💡 Lời khuyên & Mẹo ghi nhớ:" in parsed["formatted_text"]
