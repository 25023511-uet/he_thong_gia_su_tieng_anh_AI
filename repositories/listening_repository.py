"""
Listening Repository Module (Module Listening - Data Access Layer)
Quản lý truy xuất và lưu trữ đề thi IELTS Listening, sections, câu hỏi, đáp án và kết quả làm bài từ MySQL.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from models.listening_models import ListeningExam, ListeningQuestion, ListeningSection
from repositories.base_repository import BaseRepository
from utils.exceptions import DatabaseError

logger = logging.getLogger("PrepAI.ListeningRepository")


class ListeningRepository(BaseRepository):
    """
    Repository quản lý truy xuất đề thi IELTS Listening (listening_exams),
    các phần nghe (listening_sections), câu hỏi (listening_questions),
    và kết quả lượt làm bài (listening_attempts).
    """

    def _map_to_question_entity(self, r: Dict[str, Any]) -> ListeningQuestion:
        """Ánh xạ một dòng từ bảng listening_questions sang thực thể ListeningQuestion."""
        raw_options = r.get("options")
        if isinstance(raw_options, str):
            try:
                options = json.loads(raw_options) if raw_options else {}
            except Exception:
                options = {}
        elif isinstance(raw_options, dict):
            options = raw_options
        else:
            options = {}

        raw_correct = r.get("correct_answers")
        if isinstance(raw_correct, str):
            try:
                correct_answers = json.loads(raw_correct) if raw_correct else []
            except Exception:
                correct_answers = []
        elif isinstance(raw_correct, list):
            correct_answers = raw_correct
        else:
            correct_answers = []

        return ListeningQuestion(
            id=str(r.get("id", "")),
            section_order=int(r.get("section_order", 1)),
            type=str(r.get("type", "FORM_COMPLETION")),
            stem=str(r.get("stem", "")),
            options=options,
            correct_answers=[str(ans).strip() for ans in correct_answers],
            explanation=str(r.get("explanation", "") or ""),
            timestamp=r.get("timestamp"),
            word_limit=r.get("word_limit"),
        )

    def _map_to_section_entity(
        self, r: Dict[str, Any], questions: Optional[List[ListeningQuestion]] = None
    ) -> ListeningSection:
        """Ánh xạ một dòng từ bảng listening_sections sang thực thể ListeningSection."""
        raw_tags = r.get("tags")
        if isinstance(raw_tags, str):
            try:
                tags = json.loads(raw_tags) if raw_tags else []
            except Exception:
                tags = []
        elif isinstance(raw_tags, list):
            tags = raw_tags
        else:
            tags = []

        qs = questions or []
        q_count = int(r.get("question_count") or len(qs) or 10)

        return ListeningSection(
            section_id=str(r.get("section_id", "")),
            section_order=int(r.get("section_order", 1)),
            title=str(r.get("title", "")),
            audio_url=str(r.get("audio_url", "")),
            audioscript_text=str(r.get("audioscript_text", "")),
            question_count=q_count,
            tags=tags,
            questions=qs,
        )

    def _map_to_exam_entity(
        self, r: Dict[str, Any], sections: Optional[List[ListeningSection]] = None
    ) -> ListeningExam:
        """Ánh xạ một dòng từ bảng listening_exams sang thực thể ListeningExam."""
        return ListeningExam(
            id=str(r.get("id", "")),
            title=str(r.get("title", "")),
            category=str(r.get("category", "IELTS Academic / General")),
            time_limit_minutes=int(r.get("time_limit_minutes", 30)),
            sections=sections or [],
        )

    def get_all_exams(self) -> List[ListeningExam]:
        """
        Lấy danh sách tất cả các đề thi nghe IELTS kèm sections và câu hỏi.
        Truy vấn tối ưu theo lô để tránh N+1 queries.
        """
        sql_exams = "SELECT * FROM listening_exams ORDER BY id ASC"
        exam_rows = self.execute_query(sql_exams)
        if not exam_rows:
            return []

        sql_sections = "SELECT * FROM listening_sections ORDER BY exam_id ASC, section_order ASC"
        section_rows = self.execute_query(sql_sections)

        sql_questions = "SELECT * FROM listening_questions ORDER BY section_id ASC, question_order ASC"
        question_rows = self.execute_query(sql_questions)

        # Gom nhóm câu hỏi theo section_id
        questions_by_sec: Dict[str, List[ListeningQuestion]] = {}
        for qr in question_rows:
            sec_id = qr.get("section_id")
            if sec_id:
                questions_by_sec.setdefault(sec_id, []).append(
                    self._map_to_question_entity(qr)
                )

        # Gom nhóm sections theo exam_id
        sections_by_exam: Dict[str, List[ListeningSection]] = {}
        for sr in section_rows:
            exam_id = sr.get("exam_id")
            sec_id = sr.get("section_id", "")
            if exam_id:
                q_list = questions_by_sec.get(sec_id, [])
                sections_by_exam.setdefault(exam_id, []).append(
                    self._map_to_section_entity(sr, questions=q_list)
                )

        result: List[ListeningExam] = []
        for er in exam_rows:
            eid = er.get("id", "")
            sec_list = sections_by_exam.get(eid, [])
            result.append(self._map_to_exam_entity(er, sections=sec_list))

        return result

    # Alias tương thích
    find_all_listening_exams = get_all_exams

    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        """Lấy chi tiết một đề thi nghe theo ID kèm đầy đủ sections và câu hỏi."""
        clean_id = (exam_id or "").strip()
        if not clean_id:
            return None

        sql_e = "SELECT * FROM listening_exams WHERE id = %s"
        exam_rows = self.execute_query(sql_e, (clean_id,))
        if not exam_rows:
            return None

        sql_s = "SELECT * FROM listening_sections WHERE exam_id = %s ORDER BY section_order ASC"
        section_rows = self.execute_query(sql_s, (clean_id,))

        sec_ids = [sr.get("section_id") for sr in section_rows if sr.get("section_id")]
        questions_by_sec: Dict[str, List[ListeningQuestion]] = {}

        if sec_ids:
            placeholders = ", ".join(["%s"] * len(sec_ids))
            sql_q = f"SELECT * FROM listening_questions WHERE section_id IN ({placeholders}) ORDER BY section_id ASC, question_order ASC"
            q_rows = self.execute_query(sql_q, tuple(sec_ids))
            for qr in q_rows:
                sid = qr.get("section_id")
                if sid:
                    questions_by_sec.setdefault(sid, []).append(
                        self._map_to_question_entity(qr)
                    )

        sections: List[ListeningSection] = []
        for sr in section_rows:
            sid = sr.get("section_id", "")
            q_list = questions_by_sec.get(sid, [])
            sections.append(self._map_to_section_entity(sr, questions=q_list))

        return self._map_to_exam_entity(exam_rows[0], sections=sections)

    # Alias tương thích
    find_exam_by_id = get_exam_by_id

    def add_exam(self, exam: ListeningExam, cursor=None) -> bool:
        """
        Thêm mới hoặc cập nhật một đề thi nghe, các sections và câu hỏi trong một Transaction.
        """
        def _execute(cur) -> bool:
            sql_e = """
                INSERT INTO listening_exams (id, title, category, time_limit_minutes)
                VALUES (%s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title),
                    category = VALUES(category),
                    time_limit_minutes = VALUES(time_limit_minutes)
            """
            self.execute_write(
                sql_e,
                (exam.id, exam.title, exam.category, exam.time_limit_minutes),
                cursor=cur,
            )

            for sec in exam.sections:
                self.add_section(exam.id, sec, cursor=cur)

            return True

        if cursor is not None:
            return _execute(cursor)
        else:
            with self._db_manager.transaction() as cur:
                return _execute(cur)

    # Alias tương thích
    save_exam = add_exam

    def add_section(self, exam_id: str, section: ListeningSection, cursor=None) -> bool:
        """Thêm mới hoặc cập nhật một phần nghe (Section) vào bảng listening_sections."""
        sql_s = """
            INSERT INTO listening_sections (
                section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                section_order = VALUES(section_order),
                title = VALUES(title),
                audio_url = VALUES(audio_url),
                audioscript_text = VALUES(audioscript_text),
                question_count = VALUES(question_count),
                tags = VALUES(tags)
        """
        tags_json = json.dumps(section.tags, ensure_ascii=False)
        self.execute_write(
            sql_s,
            (
                section.section_id,
                exam_id,
                section.section_order,
                section.title,
                section.audio_url,
                section.audioscript_text,
                section.question_count,
                tags_json,
            ),
            cursor=cursor,
        )

        for idx, q in enumerate(section.questions, start=1):
            self.add_question(section.section_id, q, question_order=idx, cursor=cursor)

        return True

    def add_question(
        self,
        section_id: str,
        question: ListeningQuestion,
        question_order: int = 1,
        cursor=None,
    ) -> bool:
        """Thêm mới hoặc cập nhật một câu hỏi nghe vào bảng listening_questions."""
        sql_q = """
            INSERT INTO listening_questions (
                id, section_id, section_order, question_order,
                type, stem, options, correct_answers, explanation, timestamp, word_limit
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                section_order = VALUES(section_order),
                question_order = VALUES(question_order),
                type = VALUES(type),
                stem = VALUES(stem),
                options = VALUES(options),
                correct_answers = VALUES(correct_answers),
                explanation = VALUES(explanation),
                timestamp = VALUES(timestamp),
                word_limit = VALUES(word_limit)
        """
        options_json = json.dumps(question.options, ensure_ascii=False)
        correct_json = json.dumps(question.correct_answers, ensure_ascii=False)

        params = (
            question.id,
            section_id,
            question.section_order,
            question_order,
            question.type,
            question.stem,
            options_json,
            correct_json,
            question.explanation,
            question.timestamp,
            question.word_limit,
        )
        return self.execute_write(sql_q, params, cursor=cursor) > 0

    def delete_exam(self, exam_id: str) -> bool:
        """Xóa một đề thi nghe (các sections và câu hỏi tự động xóa nhờ CASCADE)."""
        clean_id = (exam_id or "").strip()
        sql = "DELETE FROM listening_exams WHERE id = %s"
        return self.execute_write(sql, (clean_id,)) > 0

    def search_exams(self, keyword: str) -> List[ListeningExam]:
        """Tìm kiếm đề thi nghe theo từ khóa trong tiêu đề, danh mục hoặc ID."""
        kw = f"%{keyword.strip()}%"
        sql = "SELECT id FROM listening_exams WHERE id LIKE %s OR title LIKE %s OR category LIKE %s"
        rows = self.execute_query(sql, (kw, kw, kw))
        results: List[ListeningExam] = []
        for r in rows:
            eid = r.get("id")
            if eid:
                exam = self.get_exam_by_id(eid)
                if exam:
                    results.append(exam)
        return results

    def save_attempt(self, attempt_data: Dict[str, Any], cursor=None) -> bool:
        """Lưu kết quả lượt thi nghe của học viên vào bảng listening_attempts."""
        sql = """
            INSERT INTO listening_attempts (
                id, user_id, exam_id, total_questions, correct_count,
                score_10, band_score, time_taken_seconds, user_answers
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                correct_count = VALUES(correct_count),
                score_10 = VALUES(score_10),
                band_score = VALUES(band_score),
                time_taken_seconds = VALUES(time_taken_seconds),
                user_answers = VALUES(user_answers)
        """
        user_ans = attempt_data.get("user_answers", {})
        ans_json = json.dumps(user_ans, ensure_ascii=False) if isinstance(user_ans, dict) else str(user_ans)

        params = (
            str(attempt_data.get("id", "")),
            int(attempt_data.get("user_id", 1)),
            str(attempt_data.get("exam_id", "")),
            int(attempt_data.get("total_questions", 40)),
            int(attempt_data.get("correct_count", 0)),
            float(attempt_data.get("score_10", 0.0)),
            float(attempt_data.get("band_score", 0.0)),
            attempt_data.get("time_taken_seconds"),
            ans_json,
        )
        return self.execute_write(sql, params, cursor=cursor) > 0

    def get_user_attempts(self, user_id: int) -> List[Dict[str, Any]]:
        """Lấy danh sách các lượt thi nghe của một học viên."""
        sql = "SELECT * FROM listening_attempts WHERE user_id = %s ORDER BY completed_at DESC"
        return self.execute_query(sql, (user_id,))
