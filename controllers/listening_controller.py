"""
Listening Controller Module (Application Layer)
Điều phối nghiệp vụ Luyện nghe tiếng Anh chuẩn IELTS (Listening Comprehension)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.listening_models import (
    ListeningExam,
    ListeningExplanationResult,
    ListeningGradingResult,
)
from services.listening_service import ListeningService
from utils.exceptions import ValidationError


class ListeningController(BaseController):
    """Controller điều phối các nghiệp vụ Luyện Nghe hiểu IELTS."""

    def __init__(self, listening_service: Optional[ListeningService] = None) -> None:
        super().__init__(logger_name="PrepAI.ListeningController")
        self._listening_service = listening_service or ListeningService()

    def get_all_exams(self) -> ServiceResponse[List[ListeningExam]]:
        """Lấy danh sách tất cả các đề thi nghe IELTS có sẵn."""
        return self._safe_execute(
            "get_all_exams",
            lambda: self._listening_service.get_all_exams(),
        )

    def get_exam_by_id(self, exam_id: str) -> ServiceResponse[Optional[ListeningExam]]:
        """Lấy chi tiết một đề thi nghe theo ID."""

        def _action() -> Optional[ListeningExam]:
            clean_id = (exam_id or "").strip()
            if not clean_id:
                raise ValidationError("Mã đề nghe không được để trống.", field_name="exam_id")
            exam = self._listening_service.get_exam_by_id(clean_id)
            if not exam:
                raise ValidationError(f"Không tìm thấy đề nghe: {clean_id}", field_name="exam_id")
            return exam

        return self._safe_execute("get_exam_by_id", _action)

    def search_exams(self, keyword: str) -> ServiceResponse[List[ListeningExam]]:
        """Tìm kiếm đề thi nghe theo từ khóa."""

        def _action() -> List[ListeningExam]:
            clean_kw = str(keyword or "").strip()
            if not clean_kw:
                return self._listening_service.get_all_exams()
            return self._listening_service.search_exams(clean_kw)

        return self._safe_execute("search_exams", _action)

    def grade_submission(
        self,
        exam: ListeningExam,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
        selected_section_orders: Optional[List[int]] = None,
        user_id: Optional[Union[str, int]] = None,
    ) -> ServiceResponse[ListeningGradingResult]:
        """Chấm điểm bài thi nghe IELTS (toàn bộ 40 câu hoặc các Recording được tích chọn)."""

        def _action() -> ListeningGradingResult:
            if not exam:
                raise ValidationError("Đề thi Listening không hợp lệ.", field_name="exam")
            clean_time: Optional[int] = None
            if time_taken_seconds is not None:
                clean_time = max(0, int(time_taken_seconds))
            clean_orders: Optional[List[int]] = None
            if selected_section_orders:
                clean_orders = [int(o) for o in selected_section_orders]
            parsed_uid: Optional[int] = None
            if user_id is not None and not isinstance(user_id, bool):
                try:
                    candidate_uid = int(user_id)
                    if candidate_uid > 0:
                        parsed_uid = candidate_uid
                except (TypeError, ValueError):
                    parsed_uid = None
            return self._listening_service.grade_listening(
                exam=exam,
                user_answers=user_answers,
                time_taken_seconds=clean_time,
                selected_section_orders=clean_orders,
                user_id=parsed_uid,
            )

        return self._safe_execute("grade_submission", _action)

    def get_user_attempts(self, user_id: Union[str, int]) -> ServiceResponse[List[Dict[str, Any]]]:
        """Lấy lịch sử lượt thi nghe của học viên."""

        def _action() -> List[Dict[str, Any]]:
            if isinstance(user_id, bool):
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            try:
                parsed_uid = int(user_id)
            except (TypeError, ValueError):
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            if parsed_uid <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            return self._listening_service.get_user_attempts(user_id=parsed_uid)

        return self._safe_execute("get_user_attempts", _action)

    def explain_question(
        self,
        exam: ListeningExam,
        question_id: str,
        user_answer: str,
        user_id: Union[str, int] = "student_01",
    ) -> ServiceResponse[ListeningExplanationResult]:
        """Gọi Gia sư AI phân tích bẫy nghe, trích dẫn Audioscript và mở rộng ngữ âm/từ vựng."""

        def _action() -> ListeningExplanationResult:
            if not exam:
                raise ValidationError("Đề thi Listening không hợp lệ.", field_name="exam")
            clean_qid = (question_id or "").strip()
            if not clean_qid:
                raise ValidationError("Mã câu hỏi không được để trống.", field_name="question_id")
            return self._listening_service.explain_question_with_ai(
                exam=exam,
                question_id=clean_qid,
                user_answer=user_answer,
                user_id=self._normalize_user_id(user_id),
            )

        return self._safe_execute("explain_question", _action)

    def ask_ai_about_audioscript(
        self,
        exam: ListeningExam,
        user_query: str,
        section_order: Optional[int] = None,
        user_id: Union[str, int] = "student_01",
    ) -> ServiceResponse[str]:
        """Học viên hỏi đáp tự do 1-1 với Gia sư AI về lời thoại Audioscript."""

        def _action() -> str:
            if not exam:
                raise ValidationError("Đề thi Listening không hợp lệ.", field_name="exam")
            clean_q = (user_query or "").strip()
            if not clean_q:
                raise ValidationError("Câu hỏi không được để trống.", field_name="user_query")
            if len(clean_q) > 2000:
                raise ValidationError("Câu hỏi quá dài (tối đa 2.000 ký tự).", field_name="user_query")
            clean_order = int(section_order) if section_order is not None else None
            return self._listening_service.ask_ai_about_audioscript(
                exam=exam,
                user_query=clean_q,
                section_order=clean_order,
                user_id=self._normalize_user_id(user_id),
            )

        return self._safe_execute("ask_ai_about_audioscript", _action)
