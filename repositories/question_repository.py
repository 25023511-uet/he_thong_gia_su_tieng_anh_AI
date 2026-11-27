from typing import List, Optional
from repositories.base_repository import BaseRepository
from models.quiz_models import Question
from models.enums import QuestionSource

class QuestionRepository(BaseRepository):

    def _map_to_entity(self, r: dict) -> Question:
        return Question(
            question_id=r["question_id"],
            node_id=r["node_id"],
            content=r["content"],
            options={
                "A": r["option_a"],
                "B": r["option_b"],
                "C": r["option_c"],
                "D": r["option_d"],
            },
            correct_option=r["correct_option"],
            static_explanation=r.get("static_explanation", ""),
            difficulty=float(r.get("difficulty", 1.0)),
            source_type=QuestionSource(r["source_type"]),
            is_active=bool(r["is_active"]),
            created_at=r.get("created_at")
        )

    def get_by_id(self, question_id: int) -> Optional[Question]:
        sql = "SELECT * FROM questions WHERE question_id = %s AND is_active = 1"
        rows = self.execute_query(sql, (question_id,))
        return self._map_to_entity(rows[0]) if rows else None

    def get_questions_by_node(self, node_id: str, limit: int = 5) -> List[Question]:
        sql = "SELECT * FROM questions WHERE node_id = %s AND is_active = 1 LIMIT %s"
        rows = self.execute_query(sql, (node_id.strip().upper(), limit))
        return [self._map_to_entity(r) for r in rows]

    def get_diagnostic_questions(self, per_node_limit: int = 2) -> List[Question]:
        nodes = ["N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"]
        result = []
        for n in nodes:
            result.extend(self.get_questions_by_node(n, limit=per_node_limit))
        return result

    def bulk_insert_questions(self, questions: List[Question]) -> bool:
        if not questions:
            return True
        sql = """
            INSERT INTO questions (node_id, content, option_a, option_b, option_c, option_d, correct_option, difficulty, source_type, static_explanation, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        with self._db_manager.transaction() as cur:
            for q in questions:
                params = (
                    q.node_id,
                    q.content,
                    q.options.get("A", ""),
                    q.options.get("B", ""),
                    q.options.get("C", ""),
                    q.options.get("D", ""),
                    q.correct_option,
                    q.difficulty,
                    q.source_type.value if hasattr(q.source_type, 'value') else str(q.source_type),
                    q.static_explanation,
                    1 if q.is_active else 0
                )
                inserted_id = self.execute_write(sql, params, cursor=cur, return_last_id=True)
                if inserted_id:
                    q.question_id = inserted_id
        return True

# Bí danh tương thích ngược
ExerciseRepository = QuestionRepository


