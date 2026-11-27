from typing import Optional
from repositories.base_repository import BaseRepository
from models.quiz_models import QuizSession

class QuizSessionRepository(BaseRepository):

    def create_session(self, session: QuizSession) -> QuizSession:
        sql = """
            INSERT INTO quiz_sessions (user_id, quiz_type, target_node_id, status, total_questions, correct_count, score_percentage, started_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        """
        params = (
            session.user_id,
            session.quiz_type.value if hasattr(session.quiz_type, 'value') else str(session.quiz_type),
            session.target_node_id,
            session.status.value if hasattr(session.status, 'value') else str(session.status),
            session.total_questions,
            session.correct_count,
            session.score_percentage
        )
        session_id = self.execute_write(sql, params, return_last_id=True)
        session.session_id = session_id
        return session

    def get_by_id(self, session_id: int) -> Optional[QuizSession]:
        sql = "SELECT * FROM quiz_sessions WHERE session_id = %s"
        rows = self.execute_query(sql, (session_id,))
        if not rows:
            return None
        r = rows[0]
        return QuizSession(
            session_id=r["session_id"],
            user_id=r["user_id"],
            quiz_type=r["quiz_type"],
            target_node_id=r.get("target_node_id"),
            status=r["status"],
            total_questions=r["total_questions"],
            correct_count=r["correct_count"],
            score_percentage=float(r["score_percentage"]),
            started_at=r.get("started_at"),
            submitted_at=r.get("submitted_at")
        )

    def update_session_result(self, session: QuizSession) -> bool:
        sql = """
            UPDATE quiz_sessions 
            SET status = %s, correct_count = %s, score_percentage = %s, submitted_at = NOW()
            WHERE session_id = %s
        """
        params = (
            session.status.value if hasattr(session.status, 'value') else str(session.status),
            session.correct_count,
            session.score_percentage,
            session.session_id
        )
        return self.execute_write(sql, params) > 0

    def save_submission(
        self,
        session_id: int,
        score: float,
        correct_count: int,
        answers: list,
        cursor=None,
    ) -> bool:
        """
        Lưu đồng thời điểm tổng kết vào quiz_sessions và chi tiết các câu trả lời
        của học sinh vào quiz_answers trong cùng một Transaction (Luồng 1 & Luồng 4).
        """
        def _execute(cur) -> bool:
            # 1. Cập nhật trạng thái và điểm của phiên thi
            sql_session = """
                UPDATE quiz_sessions 
                SET status = 'COMPLETED', correct_count = %s, score_percentage = %s, submitted_at = NOW()
                WHERE session_id = %s
            """
            self.execute_write(sql_session, (correct_count, float(score), session_id), cursor=cur)

            # 2. Lưu chi tiết từng câu trả lời vào quiz_answers
            sql_answer = """
                INSERT INTO quiz_answers (session_id, question_id, question_order, selected_option, is_correct, ai_explanation, answered_at)
                VALUES (%s, %s, %s, %s, %s, %s, NOW())
                ON DUPLICATE KEY UPDATE
                    selected_option = VALUES(selected_option),
                    is_correct = VALUES(is_correct),
                    ai_explanation = VALUES(ai_explanation),
                    answered_at = NOW()
            """
            for idx, ans in enumerate(answers, start=1):
                if hasattr(ans, "question_id"):
                    q_id = ans.question_id
                    q_order = getattr(ans, "question_order", idx)
                    sel_opt = getattr(ans, "selected_option", None)
                    is_corr = 1 if getattr(ans, "is_correct", False) else 0
                    ai_exp = getattr(ans, "ai_explanation", None)
                elif isinstance(ans, dict):
                    q_id = ans.get("question_id", idx)
                    q_order = ans.get("question_order", idx)
                    sel_opt = ans.get("selected_option")
                    if sel_opt is None:
                        sel_opt = ans.get("user_answer")
                    is_corr = 1 if ans.get("is_correct") else 0
                    ai_exp = ans.get("ai_explanation")
                    if ai_exp is None:
                        ai_exp = ans.get("explanation")
                else:
                    continue

                if sel_opt is not None:
                    cleaned_opt = str(sel_opt).strip().upper()
                    sel_opt = cleaned_opt if cleaned_opt in {"A", "B", "C", "D"} else None

                self.execute_write(
                    sql_answer,
                    (session_id, q_id, q_order, sel_opt, is_corr, ai_exp),
                    cursor=cur,
                )
            return True

        if cursor is not None:
            return _execute(cursor)
        else:
            with self._db_manager.transaction() as cur:
                return _execute(cur)
