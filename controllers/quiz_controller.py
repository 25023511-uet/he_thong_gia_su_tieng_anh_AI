"""
Quiz Controller Module (PrepAI English)
Điều phối bài thi khảo sát đầu vào (Diagnostic) và bài luyện tập bù đắp (Remedial/Practice) (REQ-06, REQ-08, REQ-09).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from controllers.base import BaseController
from models.dto import DiagnosticSummary, QuizGradingResult, ServiceResponse
from models.enums import QuizType, SessionStatus
from models.quiz_models import Question, QuizSession
from services.ai_tutor_service import AITutorService
from services.diagnostic_service import DiagnosticService
from services.grading_service import QuizGradingService
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from services.user_service import UserService
from utils.exceptions import EntityNotFoundError, ValidationError


class QuizController(BaseController):
    """
    Bộ điều phối Bài kiểm tra & Khảo thí (Quiz Controller - Module 3).
    Giao tiếp giữa QuizView và DiagnosticService, QuizGradingService, AITutorService.
    """

    def __init__(
        self,
        diagnostic_service: Optional[DiagnosticService] = None,
        grading_service: Optional[QuizGradingService] = None,
        ai_tutor_service: Optional[AITutorService] = None,
        progress_service: Optional[ProgressService] = None,
        navigation_service: Optional[NavigationService] = None,
        user_service: Optional[UserService] = None,
    ) -> None:
        super().__init__(logger_name="PrepAI.QuizController")
        self._progress_service = progress_service or ProgressService()
        self._diagnostic_service = diagnostic_service or DiagnosticService()
        self._grading_service = grading_service or QuizGradingService()
        self._ai_tutor_service = ai_tutor_service or AITutorService()
        self._navigation_service = navigation_service
        self._user_service = user_service or UserService()

        # Bộ nhớ lưu tạm các phiên thi đang làm (Active Sessions)
        self._active_sessions: Dict[int, QuizSession] = {}
        self._session_counter: int = 1000

    def start_diagnostic_quiz(self, user_id: int) -> ServiceResponse[QuizSession]:
        """
        Bắt đầu bài kiểm tra khảo sát đầu vào (Diagnostic Test - INT-01).
        Lấy 16 câu hỏi phân bố đều 8 nút ngữ pháp chuẩn (2 câu/nút).
        """
        def _action() -> QuizSession:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

            session = self._diagnostic_service.create_diagnostic_session(user_id=user_id, per_node_limit=2)
            if session.session_id is None:
                self._session_counter += 1
                session.session_id = self._session_counter

            # Đảm bảo mỗi câu hỏi đều có question_id để nộp bài
            for idx, q in enumerate(session.questions, start=1):
                if q.question_id is None:
                    q.question_id = idx

            self._active_sessions[session.session_id] = session
            return session

        return self._safe_execute("start_diagnostic_quiz", _action)

    def start_remedial_quiz(
        self,
        user_id: int,
        node_id: str,
        count: int = 5,
        use_ai_generation: bool = True,
    ) -> ServiceResponse[QuizSession]:
        """
        Bắt đầu bài tập luyện tập bù đắp lỗ hổng kiến thức tại focus_node (Luồng 4).
        Sử dụng GenAI sinh 5 câu hỏi mới theo mức độ điểm yếu hiện tại, hoặc fallback ngân hàng đề.
        """
        def _action() -> QuizSession:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

            clean_node_id = node_id.strip().upper() if node_id else ""
            if not clean_node_id:
                raise ValidationError("Mã chuyên đề (node_id) không được để trống.", field_name="node_id")

            # 1. Thu thập điểm yếu hiện tại của học sinh tại nút này
            progress_map = self._progress_service.get_user_progress_map(user_id)
            if clean_node_id in progress_map and not progress_map[clean_node_id].is_unlocked:
                raise ValidationError(
                    f"Chuyên đề {clean_node_id} đang bị khóa. Bạn cần hoàn thành các chuyên đề tiên quyết trước!",
                    field_name="node_id",
                )
            current_weakness = progress_map[clean_node_id].weakness_score if clean_node_id in progress_map else 5.0

            # 2. Sinh hoặc lấy bộ câu hỏi
            topic_names = {
                "N1": "Động từ To Be (am/is/are)",
                "N2": "Trợ động từ (Do/Does/Did)",
                "N3": "Động từ Bất quy tắc & V3",
                "N4": "Thì Hiện tại đơn",
                "N5": "Thì Hiện tại tiếp diễn",
                "N6": "Thì Quá khứ đơn",
                "N7": "Thì Hiện tại hoàn thành",
                "N8": "Câu bị động cơ bản",
            }
            node_name = topic_names.get(clean_node_id, clean_node_id)
            questions: List[Question] = []
            if use_ai_generation:
                try:
                    questions = self._ai_tutor_service.generate_exercises(
                        user_id=user_id,
                        node_id=clean_node_id,
                        node_name=node_name,
                        count=count,
                        weakness_score=current_weakness,
                    )
                except Exception as exc:
                    self.logger.warning(f"Lỗi gọi GenAI sinh bài tập, fallback ngân hàng: {exc}")

            if not questions:
                # Ngân hàng câu hỏi dự phòng
                questions = self._ai_tutor_service._get_fallback_questions(clean_node_id, count=count)

            # 3. Tạo phiên thi luyện tập
            # Đảm bảo mỗi câu hỏi đều có question_id hợp lệ
            for idx, q in enumerate(questions, start=1):
                if q.question_id is None:
                    q.question_id = idx

            session = self._grading_service.create_practice_session(
                user_id=user_id,
                node_id=clean_node_id,
                questions=questions,
            )
            if session.session_id is None:
                self._session_counter += 1
                session.session_id = self._session_counter
            self._active_sessions[session.session_id] = session

            return session

        return self._safe_execute("start_remedial_quiz", _action)

    def submit_quiz(
        self,
        user_id: int,
        session_id: int,
        submitted_answers: Dict[int, str],
    ) -> ServiceResponse[QuizGradingResult]:
        """
        Chấm điểm bài kiểm tra (Diagnostic hoặc Remedial) và cập nhật điểm yếu (INT-02).
        """
        def _action() -> QuizGradingResult:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            if session_id <= 0:
                raise ValidationError("session_id phải là số nguyên dương.", field_name="session_id")

            session = self._active_sessions.get(session_id)
            if session is None:
                # Tìm kiếm phiên thi trong Streamlit session_state nếu có
                try:
                    import streamlit as st
                    for state_key in ("active_quiz_session", "active_diagnostic_session"):
                        stored_session = st.session_state.get(state_key)
                        if stored_session and getattr(stored_session, "session_id", None) == session_id:
                            session = stored_session
                            self._active_sessions[session_id] = session
                            break
                except Exception:
                    pass

            if session is None:
                raise EntityNotFoundError("QuizSession", session_id)

            # 1. Nếu là bài thi khảo sát đầu vào (Diagnostic Test)
            if session.quiz_type == QuizType.DIAGNOSTIC:
                diag_summary = self._diagnostic_service.set_initial_weakness(
                    user_id=user_id,
                    session=session,
                    submitted_answers=submitted_answers,
                )

                # Đánh dấu đã hoàn tất kiểm tra đầu vào cho user
                try:
                    self._user_service.mark_diagnostic_completed(user_id)
                except Exception:
                    pass

                # Đồng bộ điểm yếu ban đầu sang ProgressService để Dashboard hiển thị chính xác
                for n_id, score in diag_summary.node_weakness_map.items():
                    try:
                        self._progress_service.update_weakness_score(
                            user_id=user_id,
                            node_id=n_id,
                            new_score=score,
                            session_id=session_id,
                        )
                    except Exception:
                        pass
                try:
                    self._progress_service.evaluate_and_unlock_nodes(user_id)
                except Exception:
                    pass

                # Chuyển đổi sang QuizGradingResult để trả về UI thống nhất
                question_results = []
                for order, q in enumerate(session.questions, start=1):
                    qid = q.question_id or order
                    choice = submitted_answers.get(qid, "").strip().upper()
                    is_correct = q.is_correct(choice)
                    question_results.append({
                        "question_id": qid,
                        "content": q.content,
                        "selected_option": choice,
                        "correct_option": q.correct_option,
                        "is_correct": is_correct,
                        "static_explanation": q.static_explanation,
                    })

                grading_result = QuizGradingResult(
                    session_id=session_id,
                    total_questions=diag_summary.total_questions,
                    correct_count=diag_summary.correct_count,
                    score_percentage=diag_summary.score_percentage,
                    question_results=question_results,
                    unlocked_nodes=diag_summary.mastered_nodes,
                )
                return grading_result

            # 2. Nếu là bài luyện tập bù đắp (Remedial Practice)
            node_id = session.target_node_id or "N2"
            progress_map = self._progress_service.get_user_progress_map(user_id)
            old_weakness = progress_map[node_id].weakness_score if node_id in progress_map else 5.0

            grading_result = self._grading_service.grade_session(
                session=session,
                submitted_answers=submitted_answers,
                current_weakness=old_weakness,
            )

            # Cập nhật điểm yếu mới vào ProgressService
            if grading_result.new_weakness is not None:
                self._progress_service.update_weakness_score(
                    user_id=user_id,
                    node_id=node_id,
                    new_score=grading_result.new_weakness,
                    session_id=session_id,
                )

                # Đánh giá và mở khóa lan truyền các nút tiên quyết
                newly_unlocked = self._progress_service.evaluate_and_unlock_nodes(user_id)
                grading_result.unlocked_nodes = newly_unlocked

            return grading_result

        return self._safe_execute("submit_quiz", _action)

    def create_sample_quiz_session(
        self,
        user_id: int,
        node_id: str = "N2",
    ) -> ServiceResponse[QuizSession]:
        """Khởi tạo phiên luyện tập dự phòng an toàn hoàn toàn ở tầng Controller khi DB/Service chưa sẵn sàng."""

        def _action() -> QuizSession:
            clean_uid = int(user_id) if int(user_id) > 0 else 1
            target_node = (node_id or "N2").strip().upper() or "N2"
            from ai.adapters import MockLLMAdapter

            fallback_tutor = AITutorService(llm_adapter=MockLLMAdapter(latency_ms=0))
            questions = fallback_tutor._get_fallback_questions(target_node, 5)
            for idx, q in enumerate(questions, start=1):
                if q.question_id is None:
                    q.question_id = idx

            session = QuizSession(
                user_id=clean_uid,
                quiz_type=QuizType.REMEDIAL_AI,
                target_node_id=target_node,
                session_id=201,
                status=SessionStatus.IN_PROGRESS,
                total_questions=len(questions),
            )
            session.questions = questions  # type: ignore[attr-defined]
            return session

        return self._safe_execute("create_sample_quiz_session", _action)
