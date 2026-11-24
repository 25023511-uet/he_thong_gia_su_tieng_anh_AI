"""
Script Seed Dữ liệu Đề thi Listening IELTS từ data/listening_bank.json vào MySQL
Tự động nạp:
1. Danh mục đề thi vào bảng `listening_exams`
2. Danh sách các phần nghe (Recordings 1-4) kèm audioscript và tags vào `listening_sections`
3. Toàn bộ 40 câu hỏi kèm đáp án chuẩn hóa và timestamp vào `listening_questions`
"""

import json
import logging
import sys
from pathlib import Path

# Đảm bảo đường dẫn gốc dự án có trong sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.connection import DatabaseConnectionManager
from utils.exceptions import DatabaseError

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("SeedListeningBank")


def load_exams_from_bank(bank_path: Path) -> list:
    """Đọc dữ liệu đề thi nghe từ JSON hỗ trợ cả định dạng dict và list."""
    if not bank_path.is_file():
        logger.error(f"Không tìm thấy file nguồn JSON tại: {bank_path}")
        return []

    data = json.loads(bank_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("exams", [])
    elif isinstance(data, list):
        return data
    return []


def generate_seed_listening_sql(bank_path: Path, output_sql_path: Path) -> None:
    """Sinh file SQL seed_listening.sql phục vụ DatabaseInitializer và quản trị DDL."""
    exams = load_exams_from_bank(bank_path)
    if not exams:
        logger.warning(f"Không có dữ liệu đề thi từ {bank_path}")
        return

    lines = [
        "-- ============================================================================",
        "-- SEED DATA: ĐỀ THI IELTS LISTENING CHUẨN 4 RECORDINGS - 40 CÂU HỎI & TAGS",
        "-- ============================================================================",
        "USE english_tutor_ai;",
        "",
    ]

    def esc(val):
        if val is None:
            return "NULL"
        cleaned = str(val).replace("\\", "\\\\").replace("'", "\\'")
        return f"'{cleaned}'"

    total_sections = 0
    total_questions = 0

    for exam in exams:
        eid = exam.get("id", "")
        title = exam.get("title", "")
        category = exam.get("category", "IELTS Academic / General Training")
        time_limit = int(exam.get("time_limit_minutes", 30))

        lines.append(
            "INSERT INTO listening_exams (id, title, category, time_limit_minutes) VALUES"
        )
        lines.append(
            f"({esc(eid)}, {esc(title)}, {esc(category)}, {time_limit})"
        )
        lines.append(
            "ON DUPLICATE KEY UPDATE title = VALUES(title), category = VALUES(category), time_limit_minutes = VALUES(time_limit_minutes);"
        )
        lines.append("")

        sections = exam.get("sections", [])
        for sec in sections:
            total_sections += 1
            sec_id = sec.get("section_id", "")
            sec_order = int(sec.get("section_order", 1))
            sec_title = sec.get("title", "")
            audio_url = sec.get("audio_url", "")
            audioscript = sec.get("audioscript_text", "")
            q_count = int(sec.get("question_count", len(sec.get("questions", []))))
            tags_json = json.dumps(sec.get("tags", []), ensure_ascii=False)

            lines.append(
                "INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags) VALUES"
            )
            lines.append(
                f"({esc(sec_id)}, {esc(eid)}, {sec_order}, {esc(sec_title)}, {esc(audio_url)}, {esc(audioscript)}, {q_count}, {esc(tags_json)})"
            )
            lines.append(
                "ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), title = VALUES(title), audio_url = VALUES(audio_url), audioscript_text = VALUES(audioscript_text), question_count = VALUES(question_count), tags = VALUES(tags);"
            )
            lines.append("")

            questions = sec.get("questions", [])
            q_rows = []
            for q_idx, q in enumerate(questions, start=1):
                qid = q.get("id", "")
                q_sec_order = int(q.get("section_order", sec_order))
                q_type = q.get("type", "FORM_COMPLETION")
                stem = q.get("stem", "")
                options_json = json.dumps(q.get("options", {}), ensure_ascii=False)
                correct_answers_json = json.dumps(q.get("correct_answers", []), ensure_ascii=False)
                explanation = q.get("explanation", "")
                timestamp = q.get("timestamp")
                word_limit = q.get("word_limit", 1)
                wl_val = "NULL" if word_limit is None else str(int(word_limit))

                q_rows.append(
                    f"({esc(qid)}, {esc(sec_id)}, {q_sec_order}, {q_idx}, {esc(q_type)}, {esc(stem)}, {esc(options_json)}, {esc(correct_answers_json)}, {esc(explanation)}, {esc(timestamp)}, {wl_val})"
                )
                total_questions += 1

            if q_rows:
                lines.append(
                    "INSERT INTO listening_questions (id, section_id, section_order, question_order, type, stem, options, correct_answers, explanation, timestamp, word_limit) VALUES"
                )
                lines.append(",\n".join(q_rows))
                lines.append(
                    "ON DUPLICATE KEY UPDATE section_order = VALUES(section_order), question_order = VALUES(question_order), type = VALUES(type), stem = VALUES(stem), options = VALUES(options), correct_answers = VALUES(correct_answers), explanation = VALUES(explanation), timestamp = VALUES(timestamp), word_limit = VALUES(word_limit);"
                )
                lines.append("")

    output_sql_path.parent.mkdir(parents=True, exist_ok=True)
    output_sql_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(
        f"Đã sinh file SQL seed listening thành công tại: {output_sql_path} "
        f"({len(exams)} đề thi, {total_sections} phần nghe, tổng cộng {total_questions} câu hỏi)"
    )


def seed_to_database(bank_path: Path) -> bool:
    """Nạp trực tiếp dữ liệu từ listening_bank.json vào MySQL thông qua Connection Pool."""
    exams = load_exams_from_bank(bank_path)
    if not exams:
        return False

    sql_exam = """
        INSERT INTO listening_exams (id, title, category, time_limit_minutes)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            title = VALUES(title),
            category = VALUES(category),
            time_limit_minutes = VALUES(time_limit_minutes)
    """

    sql_section = """
        INSERT INTO listening_sections (section_id, exam_id, section_order, title, audio_url, audioscript_text, question_count, tags)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            section_order = VALUES(section_order),
            title = VALUES(title),
            audio_url = VALUES(audio_url),
            audioscript_text = VALUES(audioscript_text),
            question_count = VALUES(question_count),
            tags = VALUES(tags)
    """

    sql_question = """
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

    manager = DatabaseConnectionManager.get_instance()
    try:
        with manager.transaction() as cur:
            exam_count = 0
            section_count = 0
            question_count = 0

            for exam in exams:
                eid = exam.get("id", "")
                title = exam.get("title", "")
                category = exam.get("category", "IELTS Academic / General Training")
                time_limit = int(exam.get("time_limit_minutes", 30))

                cur.execute(sql_exam, (eid, title, category, time_limit))
                exam_count += 1

                for sec in exam.get("sections", []):
                    sec_id = sec.get("section_id", "")
                    sec_order = int(sec.get("section_order", 1))
                    sec_title = sec.get("title", "")
                    audio_url = sec.get("audio_url", "")
                    audioscript = sec.get("audioscript_text", "")
                    q_count = int(sec.get("question_count", len(sec.get("questions", []))))
                    tags_json = json.dumps(sec.get("tags", []), ensure_ascii=False)

                    cur.execute(
                        sql_section,
                        (sec_id, eid, sec_order, sec_title, audio_url, audioscript, q_count, tags_json)
                    )
                    section_count += 1

                    for q_idx, q in enumerate(sec.get("questions", []), start=1):
                        qid = q.get("id", "")
                        q_sec_order = int(q.get("section_order", sec_order))
                        q_type = q.get("type", "FORM_COMPLETION")
                        stem = q.get("stem", "")
                        options_json = json.dumps(q.get("options", {}), ensure_ascii=False)
                        correct_answers_json = json.dumps(q.get("correct_answers", []), ensure_ascii=False)
                        explanation = q.get("explanation", "")
                        timestamp = q.get("timestamp")
                        word_limit = q.get("word_limit", 1)

                        cur.execute(
                            sql_question,
                            (
                                qid,
                                sec_id,
                                q_sec_order,
                                q_idx,
                                q_type,
                                stem,
                                options_json,
                                correct_answers_json,
                                explanation,
                                timestamp,
                                word_limit,
                            ),
                        )
                        question_count += 1

        logger.info(
            f"Seed CSDL Listening thành công: {exam_count} đề thi, "
            f"{section_count} phần nghe, {question_count} câu hỏi vào MySQL."
        )
        return True
    except Exception as e:
        logger.error(f"Lỗi khi seed Listening vào MySQL: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    bank = PROJECT_ROOT / "data" / "listening_bank.json"
    target_sql = PROJECT_ROOT / "database" / "sql" / "seed_listening.sql"

    logger.info("--- BẮT ĐẦU TIẾN TRÌNH SEED KHO ĐỀ LISTENING ---")
    generate_seed_listening_sql(bank, target_sql)

    # Thử seed vào MySQL
    try:
        success = seed_to_database(bank)
        if success:
            logger.info("Hoàn tất nạp dữ liệu Listening vào Database.")
        else:
            logger.warning("Không thể nạp trực tiếp vào DB, file seed_listening.sql đã sẵn sàng.")
    except Exception as exc:
        logger.warning(f"Bỏ qua nạp trực tiếp do DB chưa sẵn sàng: {exc}")
