"""
Unit Tests for ListeningService Module (Listening Architecture & Pluggable Bank)
Kiểm thử toàn diện các nghiệp vụ:
1. Tính linh hoạt của kho đề (Pluggable Provider Pattern):
   - JsonFileListeningProvider (đọc file tĩnh).
   - InMemoryListeningProvider (mock / ram).
   - DatabaseListeningProvider (kiểm tra giao diện stub sẵn sàng cho DB).
   - Cơ chế hoán đổi provider lúc chạy (switch_provider).
2. Chuẩn hóa đáp án nâng cao (IELTS Listening Normalization):
   - Số thứ tự và chữ viết (15th vs 15 vs fifteenth).
   - Số điện thoại có/không có dấu cách.
   - Giờ giấc (7:00 am vs 7:00).
   - Chính tả Anh - Mỹ (color vs colour).
   - Bỏ qua mạo từ, giới từ phụ (by cash vs cash).
3. Chấm điểm tự động và quy đổi Band Score IELTS (0.0 - 9.0) & Ghi nhận thời gian (Timer).
4. Gia sư AI phân tích bẫy nghe (Traps / Distractor / Self-correction) và Fallback offline.
5. Hỏi đáp 1-1 về lời thoại Audioscript.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from ai.adapters import MockLLMAdapter
from models.dto import ChatResponseDTO
from models.listening_models import (
    ListeningExam,
    ListeningExplanationResult,
    ListeningGradingResult,
    ListeningQuestion,
    ListeningQuestionType,
    ListeningSection,
)
from services.listening_provider import (
    DatabaseListeningProvider,
    InMemoryListeningProvider,
    JsonFileListeningProvider,
    ListeningBankProvider,
    create_listening_provider,
)
from services.listening_service import (
    ListeningService,
    calculate_ielts_listening_band,
    is_answer_match,
    normalize_listening_text,
)


class TestListeningService(unittest.TestCase):
    """Bộ kiểm thử cho Module Listening và Hệ thống Provider linh hoạt."""

    def setUp(self) -> None:
        self.mock_adapter = MockLLMAdapter()
        # Khởi tạo mặc định dùng JsonFileListeningProvider
        self.listening_service = ListeningService(llm_adapter=self.mock_adapter)

    # =========================================================================
    # 1. KIỂM THỬ TÍNH LINH HOẠT CỦA KHO ĐỀ (PLUGGABLE BANK PROVIDER)
    # =========================================================================

    def test_json_file_provider_loads_data(self) -> None:
        """Kiểm tra JsonFileListeningProvider nạp thành công các đề thi mẫu."""
        exams = self.listening_service.get_all_exams()
        self.assertGreaterEqual(len(exams), 2, "Phải nạp ít nhất 2 đề thi nghe IELTS từ file JSON.")

        # Kiểm tra chi tiết đề 1
        exam1 = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam1)
        self.assertEqual(exam1.id, "listening_ielts_01")
        self.assertEqual(len(exam1.sections), 4, "Đề chuẩn IELTS Listening phải có 4 Recordings.")
        self.assertEqual(exam1.total_questions_count, 40, "Đề chuẩn IELTS Listening phải có 40 câu hỏi.")
        # Kiểm tra tags của từng Recording
        self.assertIn("#[Listening] Note/Form Completion", exam1.sections[0].tags)
        self.assertIn("#[Listening] Table Completion", exam1.sections[0].tags)
        self.assertIn("#[Listening] Matching", exam1.sections[1].tags)
        self.assertIn("#[Listening] Map/Plan/Diagram Labelling", exam1.sections[2].tags)

        # Kiểm tra chi tiết đề 2
        exam2 = self.listening_service.get_exam_by_id("listening_ielts_02")
        self.assertIsNotNone(exam2)
        self.assertEqual(exam2.id, "listening_ielts_02")

    def test_cam21_listening_test_retrieval(self) -> None:
        """Kiểm tra nạp và chấm điểm đề thi Cambridge IELTS 21 Listening Test 1."""
        cam21 = self.listening_service.get_exam_by_id("cam21_listening_test_01")
        self.assertIsNotNone(cam21)
        self.assertEqual(len(cam21.sections), 4)
        self.assertEqual(cam21.total_questions_count, 40)
        # Kiểm tra câu hỏi Recording 1
        q1 = cam21.sections[0].questions[0]
        self.assertEqual(q1.id, "cam21_lis_01_q01")
        self.assertIn("Thornton", q1.correct_answers)

    def test_pluggable_in_memory_provider(self) -> None:
        """Kiểm tra việc truyền trực tiếp InMemoryListeningProvider (không phụ thuộc file)."""
        sample_exam = ListeningExam(
            id="test_mock_exam",
            title="Mock Listening Exam for Test",
            category="IELTS General",
            time_limit_minutes=25,
            sections=[
                ListeningSection(
                    section_id="sec_mock_01",
                    section_order=1,
                    title="Mock Section",
                    audio_url="mock.mp3",
                    audioscript_text="Speaker: Welcome to the event at 9:00.",
                    questions=[
                        ListeningQuestion(
                            id="q_mock_01",
                            section_order=1,
                            type=ListeningQuestionType.FORM_COMPLETION.value,
                            stem="Event start time: ...",
                            correct_answers=["9:00", "9:00 am", "9 am"],
                            explanation="The speaker says 9:00.",
                            timestamp="00:05",
                        )
                    ],
                )
            ],
        )

        mem_provider = InMemoryListeningProvider([sample_exam])
        service = ListeningService(provider=mem_provider, llm_adapter=self.mock_adapter)

        # Kiểm tra truy xuất
        exams = service.get_all_exams()
        self.assertEqual(len(exams), 1)
        self.assertEqual(exams[0].id, "test_mock_exam")

        found = service.get_exam_by_id("test_mock_exam")
        self.assertIsNotNone(found)
        self.assertEqual(found.title, "Mock Listening Exam for Test")

    def test_switch_provider_at_runtime(self) -> None:
        """Kiểm tra khả năng hoán đổi Provider linh hoạt khi đang chạy (switch_provider)."""
        # Ban đầu dùng JSON
        self.assertIsInstance(self.listening_service.provider, JsonFileListeningProvider)

        # Chuyển sang InMemory provider
        new_provider = InMemoryListeningProvider([])
        self.listening_service.switch_provider(new_provider)
        self.assertIsInstance(self.listening_service.provider, InMemoryListeningProvider)
        self.assertEqual(len(self.listening_service.get_all_exams()), 0)

        # Thử chuyển provider không hợp lệ
        with self.assertRaises(TypeError):
            self.listening_service.switch_provider("not_a_provider")  # type: ignore

    def test_database_provider_stub_readiness(self) -> None:
        """Kiểm tra DatabaseListeningProvider sẵn sàng cho người làm Database tích hợp."""
        # Chưa kết nối -> ném ngoại lệ hướng dẫn rõ ràng
        unconnected_db_provider = DatabaseListeningProvider()
        self.assertFalse(unconnected_db_provider.is_connected())

        with self.assertRaises(NotImplementedError):
            unconnected_db_provider.get_all_exams()

        with self.assertRaises(NotImplementedError):
            unconnected_db_provider.get_exam_by_id("any_id")

        # Giả lập đã kết nối DB repository
        mock_repo = MagicMock()
        mock_repo.find_all_listening_exams.return_value = []
        connected_db_provider = DatabaseListeningProvider(repository=mock_repo)
        self.assertTrue(connected_db_provider.is_connected())

    def test_search_exams(self) -> None:
        """Kiểm tra tính năng tìm kiếm đề thi theo từ khóa."""
        results = self.listening_service.search_exams("Cambridge")
        self.assertGreaterEqual(len(results), 1)
        self.assertIn("listening_ielts_01", [e.id for e in results])

        empty_results = self.listening_service.search_exams("non_existent_keyword_xyz")
        self.assertEqual(len(empty_results), 0)

    # =========================================================================
    # 2. KIỂM THỬ CHUẨN HÓA ĐÁP ÁN (ANSWER NORMALIZATION)
    # =========================================================================

    def test_normalization_and_answer_matching(self) -> None:
        """Kiểm tra hàm chuẩn hóa đáp án cho đa dạng các trường hợp trong IELTS Listening."""
        # 1. Số thứ tự: 15th, fifteenth -> 15
        accepted_dates = ["15th", "15", "fifteenth"]
        self.assertTrue(is_answer_match("15", accepted_dates))
        self.assertTrue(is_answer_match("15th", accepted_dates))
        self.assertTrue(is_answer_match("fifteenth", accepted_dates))
        self.assertTrue(is_answer_match(" 15Th ", accepted_dates))

        # 2. Số bằng chữ: twelve -> 12
        accepted_numbers = ["12", "twelve"]
        self.assertTrue(is_answer_match("12", accepted_numbers))
        self.assertTrue(is_answer_match("twelve", accepted_numbers))

        # 3. Số điện thoại có khoảng trắng, gạch nối
        accepted_phone = ["07955 32189", "0795532189"]
        self.assertTrue(is_answer_match("0795532189", accepted_phone))
        self.assertTrue(is_answer_match("07955 32189", accepted_phone))
        self.assertTrue(is_answer_match("07955-32189", accepted_phone))

        # 4. Tiền tố giới từ: by cash -> cash
        accepted_payment = ["cash"]
        self.assertTrue(is_answer_match("cash", accepted_payment))
        self.assertTrue(is_answer_match("by cash", accepted_payment))

        # 5. Thời gian
        accepted_time = ["7:00", "7:00 am"]
        self.assertTrue(is_answer_match("7:00", accepted_time))
        self.assertTrue(is_answer_match("7.00 am", accepted_time))
        self.assertTrue(is_answer_match("7:00am", accepted_time))

        # 6. Chính tả Anh - Mỹ (color vs colour)
        accepted_color = ["colour"]
        self.assertTrue(is_answer_match("color", accepted_color))
        self.assertTrue(is_answer_match("colour", accepted_color))

        # 7. Đáp án sai
        self.assertFalse(is_answer_match("wrong answer", accepted_dates))
        self.assertFalse(is_answer_match("", accepted_dates))

    # =========================================================================
    # 3. KIỂM THỬ CHẤM ĐIỂM & QUY ĐỔI BAND SCORE & TIMER
    # =========================================================================

    def test_calculate_ielts_listening_band(self) -> None:
        """Kiểm tra thuật toán quy đổi thang điểm IELTS Listening Band 0.0 - 9.0."""
        # Thang chuẩn 40 câu
        self.assertEqual(calculate_ielts_listening_band(40, 40), 9.0)
        self.assertEqual(calculate_ielts_listening_band(39, 40), 9.0)
        self.assertEqual(calculate_ielts_listening_band(37, 40), 8.5)
        self.assertEqual(calculate_ielts_listening_band(35, 40), 8.0)
        self.assertEqual(calculate_ielts_listening_band(30, 40), 7.0)
        self.assertEqual(calculate_ielts_listening_band(23, 40), 6.0)
        self.assertEqual(calculate_ielts_listening_band(16, 40), 5.0)
        self.assertEqual(calculate_ielts_listening_band(10, 40), 4.0)
        self.assertEqual(calculate_ielts_listening_band(0, 40), 0.0)

        # Quy đổi tỷ lệ tương đương khi bài thi ít hơn 40 câu (ví dụ 10 câu)
        # 10/10 câu đúng -> tương đương 40/40 -> Band 9.0
        self.assertEqual(calculate_ielts_listening_band(10, 10), 9.0)
        # 7/10 câu đúng -> tương đương 28/40 -> Band 6.5
        self.assertEqual(calculate_ielts_listening_band(7, 10), 6.5)

    def test_grade_listening_perfect_score(self) -> None:
        """Kiểm tra chấm điểm bài nghe đạt 100% kèm bộ đếm giờ (Timer) và hỗ trợ chia theo từng Recording."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        # Tạo đáp án đúng cho toàn bộ 40 câu
        perfect_answers = {q.id: q.correct_answers[0] for q in exam.all_questions}

        result: ListeningGradingResult = self.listening_service.grade_listening(
            exam=exam,
            user_answers=perfect_answers,
            time_taken_seconds=1240,  # 20 phút 40 giây
        )

        self.assertEqual(result.exam_id, "listening_ielts_01")
        self.assertEqual(result.total_questions, 40)
        self.assertEqual(result.correct_count, 40)
        self.assertEqual(result.score_10, 10.0)
        self.assertEqual(result.percentage, 100.0)
        self.assertEqual(result.band_score, 9.0)
        self.assertEqual(result.time_taken_seconds, 1240)
        self.assertTrue(all(d.is_correct for d in result.details))
        self.assertIn("Xuất sắc", result.summary_feedback or "")
        self.assertIn("20 phút 40 giây", result.summary_feedback or "")
        self.assertEqual(len(result.section_results), 4, "Phải có kết quả chi tiết cho cả 4 Recordings.")

        # Kiểm tra tính năng làm riêng từng Recording thông qua checkbox (selected_section_orders=[1])
        res_sec1 = self.listening_service.grade_listening(
            exam=exam,
            user_answers=perfect_answers,
            selected_section_orders=[1],
        )
        self.assertEqual(res_sec1.total_questions, 10)
        self.assertEqual(res_sec1.correct_count, 10)
        self.assertEqual(res_sec1.band_score, 9.0)
        self.assertEqual(len(res_sec1.section_results), 1)

    def test_grade_listening_partial_and_unanswered(self) -> None:
        """Kiểm tra chấm điểm bài nghe có câu đúng, câu sai và câu bỏ trống."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        partial_answers = {
            "lis_01_q01": "jenny",         # Đúng (thường/hoa)
            "lis_01_q02": "14th",          # Sai (dính bẫy trước khi đổi ý)
            "lis_01_q03": "road bike",     # Sai
            "lis_01_q04": "07955 32189",   # Đúng
            # Các câu còn lại không trả lời
        }

        result = self.listening_service.grade_listening(
            exam=exam,
            user_answers=partial_answers,
            time_taken_seconds=500,
        )

        self.assertEqual(result.correct_count, 2)
        self.assertEqual(result.total_questions, 40)
        self.assertEqual(result.score_10, 0.5)
        self.assertEqual(result.percentage, 5.0)
        self.assertEqual(result.time_taken_seconds, 500)

        # Kiểm tra chi tiết từng câu
        q1_res = next(d for d in result.details if d.question_id == "lis_01_q01")
        self.assertTrue(q1_res.is_correct)
        self.assertEqual(q1_res.timestamp, "00:18")

        q2_res = next(d for d in result.details if d.question_id == "lis_01_q02")
        self.assertFalse(q2_res.is_correct)
        self.assertEqual(q2_res.user_answer, "14th")

        q5_res = next(d for d in result.details if d.question_id == "lis_01_q05")
        self.assertFalse(q5_res.is_correct)
        self.assertEqual(q5_res.user_answer, "Chưa trả lời")

    # =========================================================================
    # 4. KIỂM THỬ GIA SƯ AI GIẢI THÍCH BẪY NGHE & DỰ PHÒNG OFFLINE
    # =========================================================================

    def test_explain_question_with_ai_mock(self) -> None:
        """Kiểm tra Gia sư AI phân tích bẫy nghe chuyên sâu (mock LLM adapter)."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        ai_response_markdown = """
1. **🔍 Phân tích Bẫy nghe & Kỹ năng làm bài**:
Học sinh chọn 14th là dính bẫy tự sửa lời (self-correction) của người nói. Người nói ban đầu nghĩ đến ngày 14 nhưng đã đính chính lại 'let's make it the 15th of October'.

2. **📌 Trích dẫn Dẫn chứng từ Audioscript**:
Tại [00:30]: 'Well, I originally thought about the 14th, but let's make it the 15th of October, as my train arrives late on Friday.'
Dịch: Tôi ban đầu nghĩ ngày 14, nhưng hãy chuyển sang ngày 15 tháng 10 vì tàu của tôi đến muộn vào thứ Sáu.

3. **💡 Mẹo Ngữ âm & Từ vựng then chốt**:
Hãy đặc biệt chú ý các liên từ tương phản như 'but', 'actually' hay 'instead'.
"""
        with patch.object(self.mock_adapter, "call_api_chat") as mock_chat:
            mock_chat.return_value = ChatResponseDTO(
                answer=ai_response_markdown,
                conversation_id="conv_listening_test",
            )

            expl: ListeningExplanationResult = self.listening_service.explain_question_with_ai(
                exam=exam,
                question_id="lis_01_q02",
                user_answer="14th",
            )

            self.assertEqual(expl.question_id, "lis_01_q02")
            self.assertFalse(expl.is_correct)
            self.assertIn("14th", expl.user_answer)
            self.assertIn("bẫy tự sửa lời", expl.trap_analysis)
            self.assertIn("00:30", expl.audioscript_evidence)
            self.assertIn("Mẹo Ngữ âm", expl.knowledge_notes)

    def test_explain_question_fallback_offline(self) -> None:
        """Kiểm tra cơ chế giải thích offline an toàn khi AI không khả dụng."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        # Mô phỏng AI gặp lỗi kết nối
        with patch.object(self.mock_adapter, "call_api_chat", side_effect=Exception("API Connection Timeout")):
            expl = self.listening_service.explain_question_with_ai(
                exam=exam,
                question_id="lis_01_q02",
                user_answer="14th",
            )

            self.assertIsNotNone(expl)
            self.assertEqual(expl.question_id, "lis_01_q02")
            self.assertFalse(expl.is_correct)
            self.assertIn("15th", expl.correct_answers)
            self.assertIn("00:30", expl.full_explanation)
            self.assertIn("bẫy tự sửa lời", expl.full_explanation.lower())

    def test_explain_invalid_question_id_raises_value_error(self) -> None:
        """Kiểm tra báo lỗi khi truyền câu hỏi không tồn tại."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        with self.assertRaises(ValueError):
            self.listening_service.explain_question_with_ai(
                exam=exam,
                question_id="invalid_question_999",
                user_answer="A",
            )

    # =========================================================================
    # 5. KIỂM THỬ HỎI ĐÁP 1-1 VỀ LỜI THOẠI AUDIOSCRIPT
    # =========================================================================

    def test_ask_ai_about_audioscript(self) -> None:
        """Kiểm tra tính năng học viên hỏi đáp tự do về đoạn hội thoại trong bài nghe."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        with patch.object(self.mock_adapter, "call_api_chat") as mock_chat:
            mock_chat.return_value = ChatResponseDTO(
                answer="Tại [00:46], từ 'suspension' có nghĩa là hệ thống giảm xóc của xe đạp địa hình.",
                conversation_id="conv_listening_chat",
            )

            reply = self.listening_service.ask_ai_about_audioscript(
                exam=exam,
                section_order=1,
                user_query="Từ 'suspension' ở đoạn 00:46 nghĩa là gì?",
            )

            self.assertIn("giảm xóc", reply)
            mock_chat.assert_called_once()

    def test_ask_ai_empty_query_returns_prompt(self) -> None:
        """Kiểm tra khi học viên gửi câu hỏi rỗng."""
        exam = self.listening_service.get_exam_by_id("listening_ielts_01")
        self.assertIsNotNone(exam)

        reply = self.listening_service.ask_ai_about_audioscript(exam=exam, user_query="   ")
        self.assertIn("Bạn hãy nhập câu hỏi", reply)


if __name__ == "__main__":
    unittest.main()
