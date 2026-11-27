"""
Reading Controller Module (Application Layer)
Điều phối nghiệp vụ Đọc hiểu tiếng Anh (Reading Comprehension)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingTest,
    ReadingTestGradingResult,
)
from services.reading_service import ReadingService
from utils.exceptions import ValidationError


class ReadingController(BaseController):
    """Controller điều phối các nghiệp vụ Luyện Đọc hiểu IELTS."""

    def __init__(self, reading_service: Optional[ReadingService] = None) -> None:
        super().__init__(logger_name="PrepAI.ReadingController")
        self._reading_service = reading_service or ReadingService()

    def get_all_tests(self) -> ServiceResponse[List[ReadingTest]]:
        """Lấy danh sách các đề thi IELTS Reading Full Test (3 Passages - 40 câu)."""
        return self._safe_execute(
            "get_all_tests",
            lambda: self._reading_service.get_all_tests(),
        )

    def get_test_by_id(self, test_id: str) -> ServiceResponse[Optional[ReadingTest]]:
        """Lấy chi tiết đề thi Reading Full Test theo ID."""

        def _action() -> Optional[ReadingTest]:
            clean_id = (test_id or "").strip()
            if not clean_id:
                raise ValidationError("Mã đề thi không được để trống.", field_name="test_id")
            test = self._reading_service.get_test_by_id(clean_id)
            if not test:
                raise ValidationError(f"Không tìm thấy đề thi: {clean_id}", field_name="test_id")
            return test

        return self._safe_execute("get_test_by_id", _action)

    def get_all_passages(self) -> ServiceResponse[List[ReadingPassage]]:
        """Lấy danh sách tất cả các bài đọc có sẵn trong hệ thống."""
        return self._safe_execute(
            "get_all_passages",
            lambda: self._reading_service.get_all_passages(),
        )

    def get_fallback_passages(self) -> ServiceResponse[List[ReadingPassage]]:
        """Tương thích ngược: lấy danh sách các bài đọc IELTS mẫu có sẵn."""
        return self._safe_execute(
            "get_fallback_passages",
            lambda: self._reading_service.get_all_fallback_passages(),
        )

    def get_passage_by_id(self, passage_id: str) -> ServiceResponse[Optional[ReadingPassage]]:
        """Lấy chi tiết một bài đọc theo ID."""

        def _action() -> Optional[ReadingPassage]:
            if not passage_id or not passage_id.strip():
                raise ValidationError("Mã bài đọc không được để trống.", field_name="passage_id")
            passage = self._reading_service.get_passage_by_id(passage_id.strip())
            if not passage:
                raise ValidationError(f"Không tìm thấy bài đọc: {passage_id}", field_name="passage_id")
            return passage

        return self._safe_execute("get_passage_by_id", _action)

    def generate_exercise(
        self,
        passage_text: str,
        question_type: str = "MATCHING_HEADINGS",
        count: int = 5,
        level: str = "IELTS 6.5",
    ) -> ServiceResponse[ReadingPassage]:
        """Sinh câu hỏi đọc hiểu tự động từ đoạn văn bản người dùng cung cấp."""

        def _action() -> ReadingPassage:
            clean_text = passage_text.strip()
            if not clean_text:
                raise ValidationError("Nội dung bài đọc không được để trống.", field_name="passage_text")
            if len(clean_text) < 20:
                raise ValidationError(
                    "Đoạn văn quá ngắn (tối thiểu 20 ký tự) để AI phân tích.",
                    field_name="passage_text",
                )
            if len(clean_text) > 15000:
                raise ValidationError(
                    "Đoạn văn quá dài (tối đa 15.000 ký tự). Vui lòng rút gọn bớt.",
                    field_name="passage_text",
                )
            try:
                parsed_count = int(count)
            except (TypeError, ValueError):
                raise ValidationError("Số lượng câu hỏi phải là số nguyên hợp lệ.", field_name="count")
            if not (1 <= parsed_count <= 15):
                raise ValidationError(
                    "Số lượng câu hỏi phải nằm trong khoảng từ 1 đến 15.",
                    field_name="count",
                )
            return self._reading_service.generate_reading_exercise(
                passage_text=clean_text,
                question_type=question_type,
                count=parsed_count,
                level=level,
            )

        return self._safe_execute("generate_exercise", _action)

    def grade_submission(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
        user_id: Optional[Union[str, int]] = None,
    ) -> ServiceResponse[ReadingGradingResult]:
        """Chấm điểm bài nộp dựa trên bộ đáp án có sẵn kèm thời gian hoàn thành."""

        def _action() -> ReadingGradingResult:
            if not passage:
                raise ValidationError("Bài đọc không hợp lệ.", field_name="passage")
            clean_time: Optional[int] = None
            if time_taken_seconds is not None:
                clean_time = max(0, int(time_taken_seconds))
            parsed_uid: Optional[int] = None
            if user_id is not None and not isinstance(user_id, bool):
                try:
                    candidate_uid = int(user_id)
                    if candidate_uid > 0:
                        parsed_uid = candidate_uid
                except (TypeError, ValueError):
                    parsed_uid = None
            return self._reading_service.grade_reading(
                passage=passage,
                user_answers=user_answers,
                time_taken_seconds=clean_time,
                user_id=parsed_uid,
            )

        return self._safe_execute("grade_submission", _action)

    def grade_full_test(
        self,
        test: ReadingTest,
        user_answers: Dict[str, str],
        selected_passage_numbers: Optional[List[int]] = None,
        time_taken_seconds: Optional[int] = None,
        user_id: Optional[Union[str, int]] = None,
    ) -> ServiceResponse[ReadingTestGradingResult]:
        """Chấm điểm Full Test 40 câu hoặc tập hợp các Passage được học sinh tích chọn."""

        def _action() -> ReadingTestGradingResult:
            if not test:
                raise ValidationError("Đề thi Reading không hợp lệ.", field_name="test")
            clean_time: Optional[int] = None
            if time_taken_seconds is not None:
                clean_time = max(0, int(time_taken_seconds))
            clean_passages: Optional[List[int]] = None
            if selected_passage_numbers:
                clean_passages = [int(n) for n in selected_passage_numbers]
            parsed_uid: Optional[int] = None
            if user_id is not None and not isinstance(user_id, bool):
                try:
                    candidate_uid = int(user_id)
                    if candidate_uid > 0:
                        parsed_uid = candidate_uid
                except (TypeError, ValueError):
                    parsed_uid = None
            return self._reading_service.grade_full_test(
                test=test,
                user_answers=user_answers,
                selected_passage_numbers=clean_passages,
                time_taken_seconds=clean_time,
                user_id=parsed_uid,
            )

        return self._safe_execute("grade_full_test", _action)

    def get_user_attempts(self, user_id: Union[str, int]) -> ServiceResponse[List[Dict[str, Any]]]:
        """Lấy lịch sử lượt thi đọc hiểu của học viên."""

        def _action() -> List[Dict[str, Any]]:
            if isinstance(user_id, bool):
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            try:
                parsed_uid = int(user_id)
            except (TypeError, ValueError):
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            if parsed_uid <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            return self._reading_service.get_user_attempts(user_id=parsed_uid)

        return self._safe_execute("get_user_attempts", _action)

    def explain_question(
        self,
        passage: ReadingPassage,
        question_id: str,
        user_answer: str,
        user_id: Union[str, int] = "student_01",
    ) -> ServiceResponse[ReadingExplanationResult]:
        """Gọi Gia sư AI phân tích chuyên sâu lỗi sai, dẫn chứng và kiến thức."""

        def _action() -> ReadingExplanationResult:
            if not passage:
                raise ValidationError("Bài đọc không hợp lệ.", field_name="passage")
            clean_qid = (question_id or "").strip()
            if not clean_qid:
                raise ValidationError("Mã câu hỏi không được để trống.", field_name="question_id")
            return self._reading_service.explain_question_with_ai(
                passage=passage,
                question_id=clean_qid,
                user_answer=user_answer,
                user_id=self._normalize_user_id(user_id),
            )

        return self._safe_execute("explain_question", _action)

    def ask_ai_about_passage(
        self,
        passage: ReadingPassage,
        user_query: str,
        user_id: Union[str, int] = "student_01",
    ) -> ServiceResponse[str]:
        """Học sinh hỏi đáp tự do 1-1 với Gia sư AI về bài đọc."""

        def _action() -> str:
            if not passage:
                raise ValidationError("Bài đọc không hợp lệ.", field_name="passage")
            clean_q = (user_query or "").strip()
            if not clean_q:
                raise ValidationError("Câu hỏi không được để trống.", field_name="user_query")
            if len(clean_q) > 2000:
                raise ValidationError("Câu hỏi quá dài (tối đa 2.000 ký tự).", field_name="user_query")
            return self._reading_service.ask_ai_about_passage(
                passage=passage,
                user_query=clean_q,
                user_id=self._normalize_user_id(user_id),
            )

        return self._safe_execute("ask_ai_about_passage", _action)
