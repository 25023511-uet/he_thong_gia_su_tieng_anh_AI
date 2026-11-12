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