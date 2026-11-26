"""
Script Seed Dữ liệu Bài đọc IELTS từ data/reading_bank.json vào MySQL
Hỗ trợ cả định dạng mới (Dict có keys 'passages', 'tests') và định dạng cũ (List).
Tự động nạp:
1. Danh mục 3 bài đọc kèm thẻ tags vào bảng `reading_passages`
2. Danh sách 40 câu hỏi kèm đáp án và dẫn chứng vào bảng `reading_questions`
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
logger = logging.getLogger("SeedReadingBank")


def load_passages_from_bank(bank_path: Path) -> list:
    """Đọc dữ liệu bài đọc từ JSON hỗ trợ cả định dạng dict và list."""
    if not bank_path.is_file():
        logger.error(f"Không tìm thấy file nguồn JSON tại: {bank_path}")
        return []

    data = json.loads(bank_path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("passages", [])
    elif isinstance(data, list):
        return data
    return []


def generate_seed_reading_sql(bank_path: Path, output_sql_path: Path) -> None:
    """Sinh file SQL seed_reading.sql phục vụ DatabaseInitializer và quản lý DDL."""
    passages = load_passages_from_bank(bank_path)
    if not passages:
        logger.warning(f"Không có dữ liệu bài đọc từ {bank_path}")
        return

    lines = [
        "-- ============================================================================",
        "-- SEED DATA: 3 BÀI ĐỌC HIỂU IELTS ACADEMIC KÈM FULL 40 CÂU HỎI VÀ TAGS",
        "-- ============================================================================",
        "USE english_tutor_ai;",
        "",
    ]

    def esc(val):
        if val is None:
            return "NULL"
        cleaned = str(val).replace("\\", "\\\\").replace("'", "\\'")
        return f"'{cleaned}'"

    total_questions = 0
    for p in passages:
        pid = p["id"]
        test_id = p.get("test_id", "ielts_actual_test_01")
        test_title = p.get("test_title", "IELTS Academic Reading Actual Test 01")
        p_num = int(p.get("passage_number", 1))
        title = p["title"]
        topic = p.get("topic", "")
        level = p.get("level", "IELTS 6.5 - 7.5")
        text = p.get("passage", "")
        tags_json = json.dumps(p.get("tags", []), ensure_ascii=False)
        supported_types = json.dumps(p.get("supported_types", []), ensure_ascii=False)

        lines.append(
            "INSERT INTO reading_passages (passage_id, test_id, test_title, passage_number, title, topic, level, passage_text, tags, supported_types, is_active) VALUES"
        )
        lines.append(
            f"({esc(pid)}, {esc(test_id)}, {esc(test_title)}, {p_num}, {esc(title)}, {esc(topic)}, {esc(level)}, {esc(text)}, {esc(tags_json)}, {esc(supported_types)}, 1)"
        )
        lines.append(
            "ON DUPLICATE KEY UPDATE test_id = VALUES(test_id), test_title = VALUES(test_title), passage_number = VALUES(passage_number), title = VALUES(title), topic = VALUES(topic), level = VALUES(level), passage_text = VALUES(passage_text), tags = VALUES(tags), supported_types = VALUES(supported_types);"
        )
        lines.append("")

        q_rows = []
        for idx, q in enumerate(p.get("questions", []), start=1):
            qid = q["id"]
            qtype = q.get("type", "MULTIPLE_CHOICE")
            stem = q.get("stem", "")
            opts = q.get("options", {})
            opt_a = opts.get("A", "")
            opt_b = opts.get("B", "")
            opt_c = opts.get("C", "")
            opt_d = opts.get("D")
            opts_json = json.dumps(opts, ensure_ascii=False)
            raw_corr = str(q.get("correct_option", "A")).strip()
            corr = raw_corr.upper() if len(raw_corr) == 1 and raw_corr.isalpha() else raw_corr
            exp = q.get("explanation", "")

            q_rows.append(
                f"({esc(qid)}, {esc(pid)}, {idx}, {esc(qtype)}, {esc(stem)}, {esc(opt_a)}, {esc(opt_b)}, {esc(opt_c)}, {esc(opt_d)}, {esc(opts_json)}, {esc(corr)}, {esc(exp)})"
            )
            total_questions += 1

        if q_rows:
            lines.append(
                "INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, options_json, correct_option, explanation) VALUES"
            )
            lines.append(",\n".join(q_rows))
            lines.append(
                "ON DUPLICATE KEY UPDATE question_order = VALUES(question_order), question_type = VALUES(question_type), stem = VALUES(stem), option_a = VALUES(option_a), option_b = VALUES(option_b), option_c = VALUES(option_c), option_d = VALUES(option_d), options_json = VALUES(options_json), correct_option = VALUES(correct_option), explanation = VALUES(explanation);"
            )
            lines.append("")

    output_sql_path.parent.mkdir(parents=True, exist_ok=True)
    output_sql_path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(
        f"Đã sinh file SQL seed thành công tại: {output_sql_path} "
        f"({len(passages)} bài đọc, tổng cộng {total_questions} câu hỏi)"
    )


def seed_to_database(bank_path: Path) -> bool:
    """Nạp trực tiếp dữ liệu từ reading_bank.json vào MySQL thông qua Connection Pool."""
    passages = load_passages_from_bank(bank_path)
    if not passages:
        return False

    sql_passage = """
        INSERT INTO reading_passages (passage_id, test_id, test_title, passage_number, title, topic, level, passage_text, tags, supported_types, is_active)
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

    sql_question = """
        INSERT INTO reading_questions (question_id, passage_id, question_order, question_type, stem, option_a, option_b, option_c, option_d, options_json, correct_option, explanation)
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

    try:
        manager = DatabaseConnectionManager.get_instance()
        with manager.transaction() as cur:
            passage_count = 0
            question_count = 0
            for p in passages:
                pid = p["id"]
                test_id = p.get("test_id", "ielts_actual_test_01")
                test_title = p.get("test_title", "IELTS Academic Reading Actual Test 01")
                p_num = int(p.get("passage_number", 1))
                title = p["title"]
                topic = p.get("topic", "")
                level = p.get("level", "IELTS 6.5 - 7.5")
                text = p.get("passage", "")
                tags_json = json.dumps(p.get("tags", []), ensure_ascii=False)
                types_json = json.dumps(p.get("supported_types", []), ensure_ascii=False)

                cur.execute(sql_passage, (pid, test_id, test_title, p_num, title, topic, level, text, tags_json, types_json))
                passage_count += 1

                for idx, q in enumerate(p.get("questions", []), start=1):
                    qid = q["id"]
                    qtype = q.get("type", "MULTIPLE_CHOICE")
                    stem = q.get("stem", "")
                    opts = q.get("options", {})
                    opt_a = opts.get("A", "")
                    opt_b = opts.get("B", "")
                    opt_c = opts.get("C", "")
                    opt_d = opts.get("D")
                    opts_json = json.dumps(opts, ensure_ascii=False)
                    raw_corr = str(q.get("correct_option", "A")).strip()
                    corr = raw_corr.upper() if len(raw_corr) == 1 and raw_corr.isalpha() else raw_corr
                    exp = q.get("explanation", "")

                    cur.execute(
                        sql_question,
                        (qid, pid, idx, qtype, stem, opt_a, opt_b, opt_c, opt_d, opts_json, corr, exp),
                    )
                    question_count += 1

        logger.info(f"Nạp CSDL thành công: {passage_count} bài đọc, {question_count} câu hỏi.")
        return True
    except Exception as exc:
        logger.warning(f"Chưa thể kết nối CSDL MySQL để seed trực tiếp (chế độ offline): {exc}")
        return False


def main():
    bank_path = PROJECT_ROOT / "data" / "reading_bank.json"
    output_sql = PROJECT_ROOT / "database" / "sql" / "seed_reading.sql"

    logger.info("1. Sinh file DDL Seed SQL...")
    generate_seed_reading_sql(bank_path, output_sql)

    logger.info("2. Thử nạp trực tiếp vào CSDL MySQL (nếu có kết nối)...")
    seed_to_database(bank_path)


if __name__ == "__main__":
    main()
