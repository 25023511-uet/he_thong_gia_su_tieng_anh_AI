"""
Quiz Grading Service Module
Quản lý việc chấm bài và tính toán biến thiên điểm yếu (Adaptive Weakness Updating):
1. Chấm điểm chi tiết từng câu hỏi trong phiên thi
2. Cập nhật điểm yếu theo công thức Trung bình trượt có trọng số (Exponential Moving Average)
3. Đánh giá điều kiện mở khóa nút kiến thức khi điểm yếu giảm dưới ngưỡng an toàn (<= 3.5)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from models.dto import QuizGradingResult
from models.enums import QuizType
from models.quiz_models import Question, QuizAnswer, QuizSession
from utils.exceptions import DuplicateSubmissionError, ValidationError

DEFAULT_PASS_THRESHOLD = 3.50


class QuizGradingService:
    """
    Dịch vụ Chấm điểm và Cập nhật Năng lực Học sinh sau mỗi bài luyện tập.
    """

    def __init__(
        self,
        quiz_repo: Optional[Any] = None,
        progress_repo: Optional[Any] = None,
    ):
        self._quiz_repo = quiz_repo
        self._progress_repo = progress_repo

    @staticmethod
    def calculate_updated_weakness(
        current_weakness: float,
        correct_count: int,
        total_count: int,
    ) -> float:
        """
        Công thức cập nhật điểm yếu sau bài ôn tập / luyện tập (Module 2):
        Sử dụng Trung bình trượt có trọng số (Exponential Moving Average với alpha = 0.6):
        - error_rate = 1.0 - (correct_count / total_count)
        - practice_score = 1.0 + 9.0 * error_rate
        - new_weakness = round(0.4 * current_weakness + 0.6 * practice_score, 2)
        - Kẹp giá trị trong đoạn [0.00, 10.00]
        """
        if total_count <= 0:
            return current_weakness

        correct = max(0, min(total_count, correct_count))
        error_rate = 1.0 - (correct / total_count)
        practice_score = 1.0 + 9.0 * error_rate

        new_weakness = 0.4 * current_weakness + 0.6 * practice_score
        return round(max(0.00, min(10.00, new_weakness)), 2)

    def create_practice_session(
        self,
        user_id: int,
        node_id: str,
        questions: List[Question],
        quiz_type: QuizType = QuizType.REMEDIAL_AI,
    ) -> QuizSession:
        """
        Khởi tạo phiên luyện tập (Bài tập ôn tập do AI sinh hoặc bài luyện tập ngân hàng câu hỏi).
        """
        if user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

        if not questions:
            raise ValidationError("Danh sách câu hỏi không được để trống.", field_name="questions")

        session = QuizSession(
            user_id=user_id,
            quiz_type=quiz_type,
            target_node_id=node_id,
            total_questions=len(questions),
            questions=questions,
        )

        if self._quiz_repo is not None and hasattr(self._quiz_repo, "create_session"):
            session = self._quiz_repo.create_session(session)

        return session

    def grade_session(
        self,
        session: QuizSession,
        submitted_answers: Dict[int, str],
        current_weakness: Optional[float] = None,
        pass_threshold: float = DEFAULT_PASS_THRESHOLD,
    ) -> QuizGradingResult:
        """
        Chấm bài thi chi tiết và đánh giá tiến độ:
        1. Kiểm tra chống nộp bài 2 lần (Duplicate Submission)
        2. Chấm từng câu hỏi và ghi nhận vào session.answers
        3. Tính toán tỷ lệ phần trăm và cập nhật điểm yếu mới
        4. Kiểm tra điều kiện mở khóa (nếu new_weakness <= pass_threshold)
        """
        if session.status.value == "COMPLETED":
            raise DuplicateSubmissionError(session.session_id or 0)

        session.answers.clear()
        question_details: List[Dict[str, Any]] = []

        for order, q in enumerate(session.questions, start=1):
            q_id = q.question_id or order
            user_choice = submitted_answers.get(q_id, "").strip().upper()
            is_correct = q.is_correct(user_choice)

            ans = QuizAnswer(
                session_id=session.session_id or 0,
                question_id=q_id,
                question_order=order,
                selected_option=user_choice if user_choice else None,
                is_correct=is_correct,
            )
            session.add_answer(ans)

            question_details.append({
                "question_id": q_id,
                "content": q.content,
                "selected_option": user_choice,
                "correct_option": q.correct_option,
                "is_correct": is_correct,
                "static_explanation": q.static_explanation,
            })

        # Đánh dấu hoàn tất phiên thi
        session.mark_completed()

        # Lưu kết quả vào CSDL nếu có Repository (ưu tiên lưu kèm chi tiết quiz_answers)
        if self._quiz_repo is not None:
            saved_with_answers = False
            if session.session_id and hasattr(self._quiz_repo, "save_submission"):
                try:
                    self._quiz_repo.save_submission(
                        session_id=session.session_id,
                        score=session.score_percentage,
                        correct_count=session.correct_count,
                        answers=session.answers,
                    )
                    saved_with_answers = True
                except Exception:
                    saved_with_answers = False

            if not saved_with_answers and hasattr(self._quiz_repo, "update_session_result"):
                try:
                    self._quiz_repo.update_session_result(session)
                except Exception:
                    pass

        # Tính toán điểm yếu mới (nếu có current_weakness truyền vào)
        new_weakness: Optional[float] = None
        unlocked_nodes: List[str] = []

        if current_weakness is not None:
            new_weakness = self.calculate_updated_weakness(
                current_weakness=current_weakness,
                correct_count=session.correct_count,
                total_count=session.total_questions,
            )

            # Nếu điểm yếu mới giảm xuống <= pass_threshold, đánh dấu mở khóa nút
            if new_weakness <= pass_threshold and session.target_node_id:
                unlocked_nodes.append(session.target_node_id)

        result = QuizGradingResult(
            session_id=session.session_id or 0,
            total_questions=session.total_questions,
            correct_count=session.correct_count,
            score_percentage=session.score_percentage,
            question_results=question_details,
            node_id=session.target_node_id,
            previous_weakness=current_weakness,
            new_weakness=new_weakness,
            unlocked_nodes=unlocked_nodes,
        )

        return result

