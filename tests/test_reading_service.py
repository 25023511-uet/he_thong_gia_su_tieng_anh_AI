"""
Unit Tests for ReadingService Module (Updated Reading Architecture)
Kiểm thử các nghiệp vụ:
1. Truy cập ngân hàng bài đọc có sẵn.
2. Chấm điểm tức thì và chính xác 100% dựa trên đáp án có sẵn.
3. Gia sư AI giải thích lỗi sai, trích dẫn bài đọc và mở rộng kiến thức.
4. Cơ chế Fallback an toàn khi AI offline / lỗi mạng.
5. Hỏi đáp tương tác tự do 1-1 về bài đọc.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from ai.adapters import MockLLMAdapter
from models.dto import ChatResponseDTO
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestion,
    ReadingQuestionType,
)
from services.reading_service import ReadingService


class TestReadingService(unittest.TestCase):
    """Bộ kiểm thử tính năng Luyện Đọc hiểu tiếng Anh (Reading Comprehension)."""

    def setUp(self) -> None:
        self.mock_adapter = MockLLMAdapter()
        self.reading_service = ReadingService(llm_adapter=self.mock_adapter)

    def test_load_and_retrieve_passages(self) -> None:
        """Kiểm tra việc truy cập các bài đọc có sẵn trong ngân hàng."""
        passages = self.reading_service.get_all_passages()
        self.assertGreaterEqual(len(passages), 3, "Phải nạp ít nhất 3 bài đọc IELTS mẫu.")

        # Lấy bài đọc 1 theo ID
        p1 = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(p1)
        self.assertEqual(p1.id, "reading_01")
        self.assertTrue(len(p1.questions) > 0)
        self.assertIn("Olfaction", p1.title)

        # Lấy bài đọc không tồn tại
        p_none = self.reading_service.get_passage_by_id("non_existent_id")
        self.assertIsNone(p_none)

    def test_cam21_reading_test_retrieval(self) -> None:
        """Kiểm tra nạp và truy xuất đề thi Cambridge IELTS 21 Test 1."""
        tests = self.reading_service.get_all_tests()
        self.assertGreaterEqual(len(tests), 2)
        cam21 = self.reading_service.get_test_by_id("cam21_reading_test_01")
        self.assertIsNotNone(cam21)
        self.assertEqual(len(cam21.passages), 3)
        self.assertEqual(cam21.total_questions, 40)
        # Kiểm tra câu điền từ
        p1 = cam21.passages[0]
        q8 = next(q for q in p1.questions if q.id == "cam21_r01_q08")
        self.assertEqual(q8.correct_option, "cast iron")
        # Chấm điểm thử câu điền từ
        res = self.reading_service.grade_reading(p1, {"cam21_r01_q08": "cast iron"})
        self.assertTrue(any(d.question_id == "cam21_r01_q08" and d.is_correct for d in res.details))

    def test_grade_reading_perfect_score(self) -> None:
        """Kiểm tra chấm điểm bài làm đạt điểm tối đa (10/10)."""
        passage = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(passage)

        # Tạo đáp án hoàn toàn đúng
        user_answers = {q.id: q.correct_option for q in passage.questions}

        res: ReadingGradingResult = self.reading_service.grade_reading(
            passage=passage,
            user_answers=user_answers,
            time_taken_seconds=360,
        )

        self.assertEqual(res.total_questions, len(passage.questions))
        self.assertEqual(res.correct_count, len(passage.questions))
        self.assertEqual(res.score_10, 10.0)
        self.assertEqual(res.percentage, 100.0)
        self.assertEqual(res.time_taken_seconds, 360)
        self.assertTrue(all(d.is_correct for d in res.details))
        self.assertIn("Xuất sắc", res.summary_feedback or "")

    def test_grade_reading_partial_score(self) -> None:
        """Kiểm tra chấm điểm bài làm đúng một phần và câu chưa trả lời."""
        passage = self.reading_service.get_passage_by_id("reading_02")
        self.assertIsNotNone(passage)

        # Trả lời câu đầu đúng, câu thứ hai sai, các câu còn lại bỏ trống
        user_answers = {}
        if len(passage.questions) >= 2:
            q1 = passage.questions[0]
            q2 = passage.questions[1]
            user_answers[q1.id] = q1.correct_option
            # Chọn sai cho câu 2
            wrong_opt = "B" if q2.correct_option != "B" else "A"
            user_answers[q2.id] = wrong_opt

        res: ReadingGradingResult = self.reading_service.grade_reading(
            passage=passage,
            user_answers=user_answers,
        )

        self.assertEqual(res.correct_count, 1)
        self.assertLess(res.score_10, 10.0)
        self.assertGreater(res.score_10, 0.0)

        # Kiểm tra chi tiết câu 1 đúng, câu 2 sai
        self.assertTrue(res.details[0].is_correct)
        self.assertFalse(res.details[1].is_correct)
        # Các câu sau bỏ trống
        if len(passage.questions) > 2:
            self.assertEqual(res.details[2].user_answer, "Chưa trả lời")
            self.assertFalse(res.details[2].is_correct)

    def test_explain_question_with_ai_correct_answer(self) -> None:
        """Kiểm tra Gia sư AI phân tích củng cố khi học sinh chọn ĐÚNG."""
        passage = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(passage)
        q1 = passage.questions[0]

        ai_response_text = """### 🔍 Phân tích Lời giải:
Bạn đã tư duy rất chính xác khi chọn phương án D (Conflicting views).

### 📌 Trích dẫn Dẫn chứng từ Bài đọc:
Đoạn A chỉ rõ hai luồng quan điểm trái chiều: "systematic review of health care databases found almost no evidence..."

### 💡 Kiến thức Mở rộng:
- Từ vựng: Conflicting views (quan điểm mâu thuẫn/trái ngược nhau).
- Kỹ năng: Nhận diện từ khóa mang tính đối lập (However, On the other hand)."""

        with patch.object(
            self.mock_adapter,
            "call_api_chat",
            return_value=ChatResponseDTO(
                answer=ai_response_text,
                conversation_id="conv_test",
                latency_ms=15,
                model_name="mock-model",
                success=True,
            ),
        ):
            expl_res: ReadingExplanationResult = self.reading_service.explain_question_with_ai(
                passage=passage,
                question_id=q1.id,
                user_answer=q1.correct_option,
            )

            self.assertTrue(expl_res.is_correct)
            self.assertEqual(expl_res.correct_answer, q1.correct_option)
            self.assertIn("Conflicting views", expl_res.error_analysis)
            self.assertIn("Trích dẫn", expl_res.evidence_quote)

    def test_explain_question_with_ai_wrong_answer(self) -> None:
        """Kiểm tra Gia sư AI phân tích lỗi sai và bẫy đề thi khi học sinh chọn SAI."""
        passage = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(passage)
        q1 = passage.questions[0]
        wrong_choice = "A" if q1.correct_option != "A" else "B"

        ai_response_text = """### 🔍 Phân tích Lỗi sai:
Bạn chọn A là chưa chính xác vì đã rơi vào bẫy suy diễn quá mức. Bài đọc chưa khẳng định trí nhớ được phục hồi rõ rệt.

### 📌 Trích dẫn Dẫn chứng:
Dẫn chứng nằm ở đoạn A: "found almost no evidence of clinical benefits". Vì thế tiêu đề đúng phải là D (Conflicting views).

### 💡 Kiến thức Mở rộng:
- Kỹ năng: Phân biệt giữa quan điểm phổ biến (popular belief) và bằng chứng khoa học thực tế."""

        with patch.object(
            self.mock_adapter,
            "call_api_chat",
            return_value=ChatResponseDTO(
                answer=ai_response_text,
                conversation_id="conv_test_wrong",
                latency_ms=20,
                model_name="mock-model",
                success=True,
            ),
        ):
            expl_res = self.reading_service.explain_question_with_ai(
                passage=passage,
                question_id=q1.id,
                user_answer=wrong_choice,
            )

            self.assertFalse(expl_res.is_correct)
            self.assertEqual(expl_res.user_answer, wrong_choice)
            self.assertIn("chưa chính xác", expl_res.error_analysis)
            self.assertIn("Dẫn chứng", expl_res.evidence_quote)

    def test_explain_question_fallback_on_ai_failure(self) -> None:
        """Kiểm tra cơ chế fallback về lời giải có sẵn khi AI gặp sự cố."""
        passage = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(passage)
        q1 = passage.questions[0]

        # Giả lập lỗi API
        with patch.object(
            self.mock_adapter,
            "call_api_chat",
            side_effect=Exception("API connection timeout"),
        ):
            expl_res = self.reading_service.explain_question_with_ai(
                passage=passage,
                question_id=q1.id,
                user_answer="A",
            )

            self.assertIsNotNone(expl_res)
            # Phải có dẫn chứng lấy từ question.explanation có sẵn
            self.assertIn(q1.explanation, expl_res.evidence_quote)
            self.assertIn(q1.correct_option, expl_res.error_analysis)

    def test_ask_ai_about_passage(self) -> None:
        """Kiểm tra tính năng hỏi đáp tự do 1-1 với AI về bài đọc."""
        passage = self.reading_service.get_passage_by_id("reading_01")
        self.assertIsNotNone(passage)

        with patch.object(
            self.mock_adapter,
            "call_api_chat",
            return_value=ChatResponseDTO(
                answer="Khứu giác (Olfaction) liên kết trực tiếp với vùng hồi hải mã và hạch hạnh nhân trong não bộ.",
                conversation_id="conv_chat",
                latency_ms=10,
                model_name="mock-model",
                success=True,
            ),
        ):
            reply = self.reading_service.ask_ai_about_passage(
                passage=passage,
                user_query="Giải thích từ Olfaction trong bài đọc nghĩa là gì?",
            )
            self.assertIn("Khứu giác", reply)

    def test_get_all_fallback_passages(self) -> None:
        """Kiểm tra phương thức get_all_fallback_passages tương thích ngược."""
        passages = self.reading_service.get_all_fallback_passages()
        self.assertGreaterEqual(len(passages), 3)


if __name__ == "__main__":
    unittest.main()
