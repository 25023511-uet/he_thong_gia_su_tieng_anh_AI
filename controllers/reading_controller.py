"""
Reading Controller Module (Application Layer)
Điều phối nghiệp vụ Đọc hiểu tiếng Anh (Reading Comprehension)
"""

from __future__ import annotations

from typing import Dict, List, Optional

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.reading_models import ReadingGradingResult, ReadingPassage
from services.reading_service import ReadingService
from utils.exceptions import ValidationError


class ReadingController(BaseController):
    """Controller điều phối các nghiệp vụ Luyện Đọc hiểu IELTS."""

    def __init__(self, reading_service: Optional[ReadingService] = None) -> None:
        super().__init__(logger_name="PrepAI.ReadingController")
        self._reading_service = reading_service or ReadingService()

    def get_fallback_passages(self) -> ServiceResponse[List[ReadingPassage]]:
        """Lấy danh sách các bài đọc IELTS mẫu có sẵn."""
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
    ) -> ServiceResponse[ReadingGradingResult]:
        """Chấm điểm bài nộp và trả về chi tiết đáp án kèm trích dẫn dẫn chứng."""

        def _action() -> ReadingGradingResult:
            if not passage:
                raise ValidationError("Bài đọc không hợp lệ.", field_name="passage")
            return self._reading_service.grade_reading(passage=passage, user_answers=user_answers)

        return self._safe_execute("grade_submission", _action)
