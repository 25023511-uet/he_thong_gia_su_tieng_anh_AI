"""
Reading Controller Module (Module Reading - Application Layer)
Điều phối nghiệp vụ Đọc hiểu tiếng Anh (Reading Comprehension):
- Lấy danh sách bài đọc mẫu dự phòng
- Sinh bài tập đọc hiểu từ đoạn văn người dùng cung cấp
- Chấm điểm và tổng hợp lời giải thích
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.reading_models import ReadingGradingResult, ReadingPassage
from services.reading_service import ReadingService
from utils.exceptions import ValidationError


class ReadingController(BaseController):
    """
    Controller điều phối tính năng Đọc hiểu tiếng Anh.
    Kế thừa BaseController, chuẩn hóa dữ liệu qua ServiceResponse.
    """

    def __init__(self, reading_service: Optional[ReadingService] = None):
        super().__init__()
        self._reading_service = reading_service or ReadingService()

    def get_fallback_passages(self) -> ServiceResponse[List[ReadingPassage]]:
        """Lấy danh sách các bài đọc IELTS mẫu có sẵn."""
        def _action() -> List[ReadingPassage]:
            return self._reading_service.get_all_fallback_passages()

        return self._safe_execute("get_fallback_passages", _action)

    def get_passage_by_id(self, passage_id: str) -> ServiceResponse[Optional[ReadingPassage]]:
        """Lấy chi tiết một bài đọc theo ID."""
        def _action() -> Optional[ReadingPassage]:
            if not passage_id or not passage_id.strip():
                raise ValidationError("Mã bài đọc passage_id không được để trống.", field_name="passage_id")
            passage = self._reading_service.get_passage_by_id(passage_id.strip())
            if not passage:
                raise ValidationError(f"Không tìm thấy bài đọc với mã: {passage_id}", field_name="passage_id")
            return passage

        return self._safe_execute("get_passage_by_id", _action)

    def generate_exercise(
        self,
        passage_text: str,
        question_type: str = "MATCHING_HEADINGS",
        count: int = 5,
        level: str = "IELTS 6.5",
    ) -> ServiceResponse[ReadingPassage]:
        """Sinh câu hỏi đọc hiểu tự động từ đoạn văn do người dùng dán vào."""
        def _action() -> ReadingPassage:
            clean_text = passage_text.strip()
            if not clean_text:
                raise ValidationError("Nội dung bài đọc không được để trống.", field_name="passage_text")
            if count <= 0 or count > 10:
                raise ValidationError("Số lượng câu hỏi phải từ 1 đến 10.", field_name="count")

            return self._reading_service.generate_reading_exercise(
                passage_text=clean_text,
                question_type=question_type,
                count=count,
                level=level,
            )

        return self._safe_execute("generate_exercise", _action)

    def grade_submission(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
    ) -> ServiceResponse[ReadingGradingResult]:
        """Chấm điểm bài đọc hiểu và phân tích kết quả."""
        def _action() -> ReadingGradingResult:
            if not passage:
                raise ValidationError("Đối tượng bài đọc passage không hợp lệ.", field_name="passage")
            return self._reading_service.grade_reading(passage=passage, user_answers=user_answers)

        return self._safe_execute("grade_submission", _action)
