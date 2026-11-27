"""
Reading Repository Module (Module Reading - Data Access Layer)
Quản lý truy xuất và lưu trữ bài đọc hiểu IELTS, câu hỏi, phương án và dẫn chứng từ MySQL.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from models.reading_models import ReadingPassage, ReadingQuestion
from repositories.base_repository import BaseRepository
from utils.exceptions import DatabaseError


class ReadingRepository(BaseRepository):
    """
    Repository quản lý truy xuất bài đọc hiểu IELTS (reading_passages)
    và câu hỏi kèm đáp án có sẵn (reading_questions).
    """

    def _map_to_question_entity(self, r: Dict[str, Any]) -> ReadingQuestion:
        """Ánh xạ một dòng từ bảng reading_questions sang thực thể ReadingQuestion."""
        raw_options_json = r.get("options_json")
        options: Dict[str, str] = {}
        has_explicit_options_json = False

        if raw_options_json is not None and raw_options_json != "":
            if isinstance(raw_options_json, dict):
                options = {
                    str(k).strip(): str(v)
                    for k, v in raw_options_json.items()
                    if str(k).strip()
                }
                has_explicit_options_json = True
            elif isinstance(raw_options_json, str):
                try:
                    parsed = json.loads(raw_options_json)
                    if isinstance(parsed, dict):
                        options = {
                            str(k).strip(): str(v)
                            for k, v in parsed.items()
                            if str(k).strip()
                        }
                        has_explicit_options_json = True
                except Exception:
                    options = {}

        if not has_explicit_options_json:
            for opt_key, col_name in (
                ("A", "option_a"),
                ("B", "option_b"),
                ("C", "option_c"),
                ("D", "option_d"),
            ):
                val = r.get(col_name)
                if val is not None and str(val).strip() != "":
                    options[opt_key] = str(val)

        raw_corr = str(r.get("correct_option", "")).strip()
        corr = raw_corr.upper() if len(raw_corr) == 1 and raw_corr.isalpha() else raw_corr

        return ReadingQuestion(
            id=r.get("question_id", ""),
            type=r.get("question_type", "MULTIPLE_CHOICE"),
            stem=r.get("stem", ""),
            options=options,
            correct_option=corr,
            explanation=r.get("explanation", ""),
        )

    def _map_to_passage_entity(
        self, r: Dict[str, Any], questions: Optional[List[ReadingQuestion]] = None
    ) -> ReadingPassage:
        """Ánh xạ một dòng từ bảng reading_passages sang thực thể ReadingPassage."""
        raw_types = r.get("supported_types")
        if isinstance(raw_types, str):
            try:
                supported_types = json.loads(raw_types)
            except Exception:
                supported_types = []
        elif isinstance(raw_types, list):
            supported_types = raw_types
        else:
            supported_types = []

        raw_tags = r.get("tags")
        if isinstance(raw_tags, str):
            try:
                tags = json.loads(raw_tags)
            except Exception:
                tags = []
        elif isinstance(raw_tags, list):
            tags = raw_tags
        else:
            tags = []

        qs = questions or []
        q_count = int(r.get("question_count") or len(qs) or 13)
        passage_id = str(r.get("passage_id", "") or "")
        title = str(r.get("title", "") or "")

        raw_p_num = r.get("passage_number")
        if raw_p_num is not None and str(raw_p_num).strip() != "":
            passage_num = int(raw_p_num)
        else:
            title_match = re.search(r"Passage\s*(\d+)", title, re.IGNORECASE)
            id_match = re.search(r"(?:_p|_)0?(\d+)$", passage_id, re.IGNORECASE)
            if title_match:
                passage_num = int(title_match.group(1))
            elif id_match:
                passage_num = int(id_match.group(1))
            else:
                passage_num = 1

        test_id = str(r.get("test_id", "ielts_actual_test_01") or "ielts_actual_test_01")
        test_title = r.get("test_title") or title

        return ReadingPassage(
            id=passage_id,
            title=title,
            passage_number=passage_num,
            test_id=test_id,
            test_title=test_title,
            topic=r.get("topic", ""),
            level=r.get("level", "IELTS 6.5 - 7.5"),
            question_count=q_count,
            passage=r.get("passage_text", ""),
            tags=tags,
            questions=qs,
            supported_types=supported_types,
            is_ai_generated=False,
        )

    def get_all_passages(self, only_active: bool = True) -> List[ReadingPassage]:
        """
        Lấy danh sách tất cả các bài đọc IELTS kèm theo danh sách câu hỏi tương ứng.
        Trả về: List[ReadingPassage]
        """
        sql_passages = "SELECT * FROM reading_passages"
        if only_active:
            sql_passages += " WHERE is_active = 1"
        sql_passages += " ORDER BY passage_id ASC"

        passage_rows = self.execute_query(sql_passages)
        if not passage_rows:
            return []

        # Lấy toàn bộ câu hỏi liên quan để ghép nối hiệu quả (tránh N+1 queries)
        sql_questions = "SELECT * FROM reading_questions ORDER BY passage_id ASC, question_order ASC"
        question_rows = self.execute_query(sql_questions)

        questions_by_passage: Dict[str, List[ReadingQuestion]] = {}
        for qr in question_rows:
            pid = qr.get("passage_id")
            if pid:
                questions_by_passage.setdefault(pid, []).append(
                    self._map_to_question_entity(qr)
                )

        result: List[ReadingPassage] = []
        for pr in passage_rows:
            pid = pr.get("passage_id", "")
            q_list = questions_by_passage.get(pid, [])
            result.append(self._map_to_passage_entity(pr, questions=q_list))

        return result

    def get_passage_by_id(self, passage_id: str) -> Optional[ReadingPassage]:
        """
        Lấy chi tiết một bài đọc theo ID và nạp danh sách câu hỏi sắp xếp theo thứ tự (question_order).
        Trả về: Optional[ReadingPassage]
        """
        clean_id = passage_id.strip()
        sql_p = "SELECT * FROM reading_passages WHERE passage_id = %s"
        rows = self.execute_query(sql_p, (clean_id,))
        if not rows:
            return None

        # Nạp các câu hỏi đi kèm
        sql_q = "SELECT * FROM reading_questions WHERE passage_id = %s ORDER BY question_order ASC"
        q_rows = self.execute_query(sql_q, (clean_id,))
        questions = [self._map_to_question_entity(qr) for qr in q_rows]

        return self._map_to_passage_entity(rows[0], questions=questions)

    def add_passage(self, passage: ReadingPassage, cursor=None) -> bool:
        """
        Thêm mới hoặc cập nhật một bài đọc IELTS và danh sách câu hỏi kèm theo trong một Transaction.
        """
        def _execute(cur) -> bool:
            sql_p = """
                INSERT INTO reading_passages (
                    passage_id, test_id, test_title, passage_number,
                    title, topic, level, passage_text, tags, supported_types, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1)
                ON DUPLICATE KEY UPDATE
                    test_id = VALUES(test_id),
                    test_title = VALUES(test_title),
                    passage_number = VALUES(passage_number),
                    title = VALUES(title),
                    topic = VALUES(topic),
                    level = VALUES(level),
                    passage_text = VALUES(passage_text),
                    tags = VALUES(tags),
                    supported_types = VALUES(supported_types)
            """
            tags_json = json.dumps(passage.tags, ensure_ascii=False)
            types_json = json.dumps(passage.supported_types, ensure_ascii=False)
            test_id = getattr(passage, "test_id", "ielts_actual_test_01") or "ielts_actual_test_01"
            test_title = getattr(passage, "test_title", passage.title) or passage.title
            p_num = getattr(passage, "passage_number", 1) or 1

            self.execute_write(
                sql_p,
                (
                    passage.id,
                    test_id,
                    test_title,
                    p_num,
                    passage.title,
                    passage.topic,
                    passage.level,
                    passage.passage,
                    tags_json,
                    types_json,
                ),
                cursor=cur,
            )

            # Chèn các câu hỏi nếu có
            if passage.questions:
                for idx, q in enumerate(passage.questions, start=1):
                    self.add_question(passage.id, q, order=idx, cursor=cur)

            return True

        if cursor is not None:
            return _execute(cursor)
        else:
            with self._db_manager.transaction() as cur:
                return _execute(cur)

    def add_question(
        self,
        passage_id: str,
        question: ReadingQuestion,
        order: int = 1,
        cursor=None,
    ) -> bool:
        """Thêm mới hoặc cập nhật một câu hỏi vào bảng reading_questions."""
        sql_q = """
            INSERT INTO reading_questions (
                question_id, passage_id, question_order, question_type,
                stem, option_a, option_b, option_c, option_d, options_json, correct_option, explanation
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                question_order = VALUES(question_order),
                question_type = VALUES(question_type),
                stem = VALUES(stem),
                option_a = VALUES(option_a),
                option_b = VALUES(option_b),
                option_c = VALUES(option_c),
                option_d = VALUES(option_d),
                options_json = VALUES(options_json),
                correct_option = VALUES(correct_option),
                explanation = VALUES(explanation)
        """
        opt_a = question.options.get("A", "")
        opt_b = question.options.get("B", "")
        opt_c = question.options.get("C", "")
        opt_d = question.options.get("D")
        options_json = json.dumps(question.options, ensure_ascii=False)
        raw_corr = question.correct_option.strip()
        corr = raw_corr.upper() if len(raw_corr) == 1 and raw_corr.isalpha() else raw_corr

        params = (
            question.id,
            passage_id,
            order,
            question.type,
            question.stem,
            opt_a,
            opt_b,
            opt_c,
            opt_d,
            options_json,
            corr,
            question.explanation,
        )
        return self.execute_write(sql_q, params, cursor=cursor) > 0

    def bulk_insert_passages(self, passages: List[ReadingPassage]) -> bool:
        """Nạp danh sách nhiều bài đọc trong một Transaction duy nhất."""
        with self._db_manager.transaction() as cur:
            for p in passages:
                self.add_passage(p, cursor=cur)
        return True

    def save_attempt(self, attempt_data: Dict[str, Any], cursor=None) -> bool:
        """Lưu kết quả lượt thi đọc hiểu của học viên vào bảng reading_attempts."""
        sql = """
            INSERT INTO reading_attempts (
                id, user_id, test_id, passage_id, total_questions, correct_count,
                score_10, band_score, time_taken_seconds, user_answers
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                correct_count = VALUES(correct_count),
                score_10 = VALUES(score_10),
                band_score = VALUES(band_score),
                time_taken_seconds = VALUES(time_taken_seconds),
                user_answers = VALUES(user_answers)
        """
        user_ans = attempt_data.get("user_answers", {})
        ans_json = (
            json.dumps(user_ans, ensure_ascii=False)
            if isinstance(user_ans, dict)
            else str(user_ans)
        )

        params = (
            str(attempt_data.get("id", "")),
            int(attempt_data.get("user_id", 1)),
            str(attempt_data.get("test_id", "ielts_actual_test_01")),
            attempt_data.get("passage_id"),
            int(attempt_data.get("total_questions", 40)),
            int(attempt_data.get("correct_count", 0)),
            float(attempt_data.get("score_10", 0.0)),
            float(attempt_data.get("band_score", 1.0)),
            attempt_data.get("time_taken_seconds"),
            ans_json,
        )
        return self.execute_write(sql, params, cursor=cursor) > 0

    def get_user_attempts(self, user_id: int) -> List[Dict[str, Any]]:
        """Lấy danh sách các lượt thi đọc hiểu của một học viên."""
        sql = "SELECT * FROM reading_attempts WHERE user_id = %s ORDER BY completed_at DESC"
        return self.execute_query(sql, (user_id,))
