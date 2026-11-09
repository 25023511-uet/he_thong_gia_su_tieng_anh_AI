from typing import List
from repositories.base_repository import BaseRepository
from models.quiz_models import QuizAnswer

class QuizAnswerRepository(BaseRepository):

    def save_answers(self, answers: List[QuizAnswer], cursor=None) -> bool:
        sql = """
            INSERT INTO quiz_answers (session_id, question_id, question_order, selected_option, is_correct, ai_explanation, answered_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                selected_option = VALUES(selected_option),
                is_correct = VALUES(is_correct),
                ai_explanation = VALUES(ai_explanation),
                answered_at = NOW()
        """
        for ans in answers:
            params = (
                ans.session_id,
                ans.question_id,
                ans.question_order,
                ans.selected_option,
                1 if ans.is_correct else 0,
                ans.ai_explanation
            )
            self.execute_write(sql, params, cursor=cursor)
        return True

    def get_by_session(self, session_id: int) -> List[QuizAnswer]:
        sql = "SELECT * FROM quiz_answers WHERE session_id = %s ORDER BY question_order ASC"
        rows = self.execute_query(sql, (session_id,))
        return [
            QuizAnswer(
                answer_id=r["answer_id"],
                session_id=r["session_id"],
                question_id=r["question_id"],
                question_order=r["question_order"],
                selected_option=r["selected_option"],
                is_correct=bool(r["is_correct"]),
                ai_explanation=r.get("ai_explanation"),
                answered_at=r.get("answered_at")
            )
            for r in rows
        ]

    def update_ai_explanation(self, answer_id: int, explanation: str) -> bool:
        sql = "UPDATE quiz_answers SET ai_explanation = %s WHERE answer_id = %s"
        return self.execute_write(sql, (explanation, answer_id)) > 0