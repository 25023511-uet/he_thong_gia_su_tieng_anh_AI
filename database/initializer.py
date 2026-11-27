"""
Database Initializer Module (Module 4 - Data Access & Infrastructure)
Tự động kiểm tra tính toàn vẹn của CSDL và nạp dữ liệu gốc (schema.sql & seed_questions.sql)
khi ứng dụng khởi chạy lần đầu theo đặc tả thiết kế hệ thống.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

from database.connection import DatabaseConnectionManager
from utils.exceptions import DatabaseConnectionError, DatabaseError

logger = logging.getLogger("PrepAI.DatabaseInitializer")
_VALID_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class DatabaseInitializer:
    """
    Quản lý khởi tạo lược đồ dữ liệu (Schema DDL) và nạp dữ liệu gốc (Seed Data) cho MySQL 8.0+.
    """

    @classmethod
    def get_default_schema_path(cls) -> Path:
        """Đường dẫn tới file schema.sql chuẩn trong thư mục database/sql/"""
        return Path(__file__).resolve().parent / "sql" / "schema.sql"

    @classmethod
    def get_default_questions_seed_path(cls) -> Path:
        """Đường dẫn tới file seed_questions.sql chuẩn trong thư mục database/sql/"""
        return Path(__file__).resolve().parent / "sql" / "seed_questions.sql"

    @classmethod
    def get_default_reading_seed_path(cls) -> Path:
        """Đường dẫn tới file seed_reading.sql chuẩn trong thư mục database/sql/"""
        return Path(__file__).resolve().parent / "sql" / "seed_reading.sql"

    @classmethod
    def get_default_listening_seed_path(cls) -> Path:
        """Đường dẫn tới file seed_listening.sql chuẩn trong thư mục database/sql/"""
        return Path(__file__).resolve().parent / "sql" / "seed_listening.sql"

    @classmethod
    def is_database_initialized(
        cls, db_manager: Optional[DatabaseConnectionManager] = None
    ) -> bool:
        """
        Kiểm tra CSDL đã được khởi tạo và có dữ liệu 8 nút kiến thức gốc hay chưa.
        Trả về True nếu bảng knowledge_nodes tồn tại và có ít nhất 1 bản ghi.
        """
        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS total FROM knowledge_nodes")
            row = cursor.fetchone()
            total = row["total"] if row else 0
            return total > 0
        except Exception as exc:
            # Bảng chưa tồn tại (errno 1146) hoặc CSDL chưa có bảng
            logger.debug(f"CSDL chưa được khởi tạo đầy đủ: {exc}")
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def has_questions_data(
        cls, db_manager: Optional[DatabaseConnectionManager] = None
    ) -> bool:
        """
        Kiểm tra bảng questions đã có dữ liệu câu hỏi hay chưa.
        """
        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS total FROM questions")
            row = cursor.fetchone()
            total = row["total"] if row else 0
            return total > 0
        except Exception:
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def has_reading_data(
        cls, db_manager: Optional[DatabaseConnectionManager] = None
    ) -> bool:
        """
        Kiểm tra bảng reading_passages đã có dữ liệu đầy đủ (bao gồm Cambridge 21) hay chưa.
        """
        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS total FROM reading_passages")
            row = cursor.fetchone()
            total = row["total"] if row else 0
            if total <= 0:
                return False
            cursor.execute(
                "SELECT 1 AS ok FROM reading_passages WHERE passage_id = 'cam21_r01_p1' LIMIT 1"
            )
            cam21_row = cursor.fetchone()
            return bool(cam21_row)
        except Exception:
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def has_listening_data(
        cls, db_manager: Optional[DatabaseConnectionManager] = None
    ) -> bool:
        """
        Kiểm tra bảng listening_exams đã có dữ liệu đầy đủ (bao gồm Cambridge 21) hay chưa.
        """
        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT COUNT(*) AS total FROM listening_exams")
            row = cursor.fetchone()
            total = row["total"] if row else 0
            if total <= 0:
                return False
            cursor.execute(
                "SELECT 1 AS ok FROM listening_exams WHERE id = 'cam21_listening_test_01' LIMIT 1"
            )
            cam21_row = cursor.fetchone()
            return bool(cam21_row)
        except Exception:
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def _split_sql_statements(cls, content: str) -> list[str]:
        """
        Tách kịch bản SQL thành từng câu lệnh dựa trên dấu `;` ngoài chuỗi và comment.
        Tránh cắt nhầm câu lệnh khi nội dung văn bản (passage_text, audioscript) chứa dấu `;`.
        """
        statements: list[str] = []
        buf: list[str] = []
        i = 0
        n = len(content)
        in_single = False
        in_double = False
        in_line_comment = False
        in_block_comment = False

        while i < n:
            ch = content[i]
            nxt = content[i + 1] if i + 1 < n else ""

            if in_line_comment:
                if ch == "\n":
                    in_line_comment = False
                    buf.append(ch)
                i += 1
                continue

            if in_block_comment:
                if ch == "*" and nxt == "/":
                    in_block_comment = False
                    i += 2
                else:
                    i += 1
                continue

            if in_single:
                buf.append(ch)
                if ch == "\\":
                    if i + 1 < n:
                        buf.append(content[i + 1])
                        i += 2
                        continue
                elif ch == "'":
                    if nxt == "'":
                        buf.append(nxt)
                        i += 2
                        continue
                    in_single = False
                i += 1
                continue

            if in_double:
                buf.append(ch)
                if ch == "\\":
                    if i + 1 < n:
                        buf.append(content[i + 1])
                        i += 2
                        continue
                elif ch == '"':
                    if nxt == '"':
                        buf.append(nxt)
                        i += 2
                        continue
                    in_double = False
                i += 1
                continue

            # Ngoài chuỗi & ngoài comment
            if ch == "-" and nxt == "-":
                in_line_comment = True
                i += 2
                continue
            if ch == "/" and nxt == "*":
                in_block_comment = True
                i += 2
                continue
            if ch == "'":
                in_single = True
                buf.append(ch)
                i += 1
                continue
            if ch == '"':
                in_double = True
                buf.append(ch)
                i += 1
                continue
            if ch == ";":
                stmt = "".join(buf).strip()
                if stmt:
                    statements.append(stmt)
                buf = []
                i += 1
                continue

            buf.append(ch)
            i += 1

        tail = "".join(buf).strip()
        if tail:
            statements.append(tail)

        return statements

    @classmethod
    def run_schema_script(
        cls,
        schema_path: Optional[Path] = None,
        db_manager: Optional[DatabaseConnectionManager] = None,
    ) -> bool:
        """
        Đọc và thực thi toàn bộ kịch bản DDL/Seed từ file .sql vào MySQL.
        """
        sql_file = schema_path or cls.get_default_schema_path()
        if not sql_file.is_file():
            raise FileNotFoundError(f"Không tìm thấy file DDL schema tại: {sql_file}")

        logger.info(f"Đang thực thi kịch bản SQL từ: {sql_file}")
        content = sql_file.read_text(encoding="utf-8")
        statements = cls._split_sql_statements(content)

        manager = db_manager or DatabaseConnectionManager.get_instance()
        target_db = str(getattr(getattr(manager, "config", None), "database", "") or "").strip()
        rewrite_db = (
            bool(target_db)
            and _VALID_DB_NAME_RE.fullmatch(target_db) is not None
            and target_db != "english_tutor_ai"
        )

        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor()
            for stmt in statements:
                stmt_clean = stmt.strip()
                if not stmt_clean:
                    continue
                if rewrite_db:
                    upper_stmt = stmt_clean.upper()
                    if upper_stmt.startswith("CREATE DATABASE") or upper_stmt.startswith("USE "):
                        stmt_clean = re.sub(
                            r"\benglish_tutor_ai\b",
                            f"`{target_db}`",
                            stmt_clean,
                            flags=re.IGNORECASE,
                        )
                cursor.execute(stmt_clean)
            conn.commit()
            logger.info(f"Thực thi thành công {len(statements)} câu lệnh từ {sql_file.name}.")
            return True
        except Exception as exc:
            if conn is not None:
                conn.rollback()
            raise DatabaseError(f"Lỗi khi thực thi kịch bản {sql_file.name}: {exc}") from exc
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def ensure_schema_migrations(
        cls, db_manager: Optional[DatabaseConnectionManager] = None
    ) -> None:
        """
        Nâng cấp schema an toàn (idempotent) cho CSDL cũ đã tồn tại từ phiên bản trước:
        - Bổ sung bảng mới (reading_passages, reading_questions, listening_*, reading_attempts) nếu thiếu.
        - Bổ sung cột mới (test_id, test_title, passage_number, tags, options_json, question_order).
        - Nới rộng correct_option lên VARCHAR(255) và bỏ constraint cũ chk_reading_correct_option.
        - Mở rộng ENUM interaction_type của ai_interaction_logs để khớp AIInteractionType.
        """
        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor(dictionary=True)

            target_tables = (
                "reading_passages",
                "reading_questions",
                "listening_exams",
                "listening_sections",
                "listening_questions",
                "listening_attempts",
                "reading_attempts",
                "ai_interaction_logs",
            )
            placeholders = ", ".join(["%s"] * len(target_tables))
            cursor.execute(
                f"SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
                f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ({placeholders})",
                target_tables,
            )
            table_rows = cursor.fetchall()
            # Thoát an toàn khi chạy dưới mock DB trả về list rỗng / non-dict
            if not isinstance(table_rows, list) or not table_rows:
                return
            existing_tables = {
                str(r.get("TABLE_NAME") or r.get("table_name") or "").lower()
                for r in table_rows
                if isinstance(r, dict) and (r.get("TABLE_NAME") or r.get("table_name"))
            }
            if not existing_tables:
                return

            # Nếu thiếu bất kỳ bảng IELTS Reading / Listening nào thì nạp lại schema.sql (CREATE TABLE IF NOT EXISTS)
            required_core_ielts = {
                "reading_passages",
                "reading_questions",
                "listening_exams",
                "listening_sections",
                "listening_questions",
                "listening_attempts",
            }
            if not required_core_ielts.issubset(existing_tables):
                cls.run_schema_script(db_manager=manager)
                # Refresh lại existing_tables sau khi tạo bảng mới
                cursor.execute(
                    f"SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
                    f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ({placeholders})",
                    target_tables,
                )
                refreshed = cursor.fetchall() or []
                existing_tables = {
                    str(r.get("TABLE_NAME") or r.get("table_name") or "").lower()
                    for r in refreshed
                    if isinstance(r, dict)
                }

            # Đọc metadata các cột hiện tại
            cursor.execute(
                f"SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, CHARACTER_MAXIMUM_LENGTH "
                f"FROM INFORMATION_SCHEMA.COLUMNS "
                f"WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ({placeholders})",
                target_tables,
            )
            col_rows = cursor.fetchall() or []
            cols_by_table: dict[str, dict[str, dict]] = {}
            for cr in col_rows:
                if not isinstance(cr, dict):
                    continue
                t_name = str(cr.get("TABLE_NAME") or cr.get("table_name") or "").lower()
                c_name = str(cr.get("COLUMN_NAME") or cr.get("column_name") or "").lower()
                if t_name and c_name:
                    cols_by_table.setdefault(t_name, {})[c_name] = cr

            ddl_cursor = conn.cursor()
            try:
                # 1. Nâng cấp reading_passages
                rp_cols = cols_by_table.get("reading_passages", {})
                if rp_cols:
                    if "test_id" not in rp_cols:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_passages "
                            "ADD COLUMN test_id VARCHAR(64) NOT NULL DEFAULT 'ielts_actual_test_01' AFTER passage_id"
                        )
                    if "test_title" not in rp_cols:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_passages "
                            "ADD COLUMN test_title VARCHAR(255) NULL AFTER test_id"
                        )
                    if "passage_number" not in rp_cols:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_passages "
                            "ADD COLUMN passage_number TINYINT NOT NULL DEFAULT 1 AFTER test_title"
                        )
                    if "tags" not in rp_cols:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_passages "
                            "ADD COLUMN tags JSON NULL AFTER passage_text"
                        )

                # 2. Nâng cấp reading_questions
                rq_cols = cols_by_table.get("reading_questions", {})
                if rq_cols:
                    if "options_json" not in rq_cols:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_questions "
                            "ADD COLUMN options_json JSON NULL AFTER option_d"
                        )
                    cursor.execute(
                        "SELECT CONSTRAINT_NAME FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS "
                        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'reading_questions' "
                        "AND CONSTRAINT_TYPE = 'CHECK' AND CONSTRAINT_NAME = 'chk_reading_correct_option'"
                    )
                    if cursor.fetchone():
                        ddl_cursor.execute(
                            "ALTER TABLE reading_questions DROP CHECK chk_reading_correct_option"
                        )
                    corr_meta = rq_cols.get("correct_option", {})
                    corr_len = corr_meta.get("CHARACTER_MAXIMUM_LENGTH") or corr_meta.get("character_maximum_length") or 0
                    if int(corr_len) < 255:
                        ddl_cursor.execute(
                            "ALTER TABLE reading_questions MODIFY COLUMN correct_option VARCHAR(255) NOT NULL"
                        )

                # 3. Nâng cấp listening_questions
                lq_cols = cols_by_table.get("listening_questions", {})
                if lq_cols and "question_order" not in lq_cols:
                    ddl_cursor.execute(
                        "ALTER TABLE listening_questions "
                        "ADD COLUMN question_order INT NOT NULL DEFAULT 1 AFTER section_order"
                    )

                # 4. Nâng cấp ENUM interaction_type của ai_interaction_logs
                ai_cols = cols_by_table.get("ai_interaction_logs", {})
                itype_meta = ai_cols.get("interaction_type", {})
                itype_def = str(
                    itype_meta.get("COLUMN_TYPE") or itype_meta.get("column_type") or ""
                ).upper()
                if itype_def and ("SPEAKING_COACH" not in itype_def or "CHAT_TUTOR" not in itype_def):
                    ddl_cursor.execute(
                        "ALTER TABLE ai_interaction_logs MODIFY COLUMN interaction_type "
                        "ENUM('EXPLAIN_ERROR', 'GENERATE_QUIZ', 'CHATBOT_QUERY', 'CHAT_TUTOR', 'SPEAKING_COACH') NOT NULL"
                    )

                # 5. Tạo bảng reading_attempts nếu chưa có
                if "reading_attempts" not in existing_tables:
                    ddl_cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS reading_attempts (
                            id VARCHAR(64) NOT NULL,
                            user_id INT NOT NULL,
                            test_id VARCHAR(64) NOT NULL,
                            passage_id VARCHAR(50) NULL,
                            total_questions INT NOT NULL,
                            correct_count INT NOT NULL,
                            score_10 DECIMAL(4, 1) NOT NULL,
                            band_score DECIMAL(2, 1) NOT NULL,
                            time_taken_seconds INT NULL,
                            user_answers JSON NOT NULL,
                            completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (id),
                            INDEX idx_reading_attempt_user (user_id),
                            INDEX idx_reading_attempt_test (test_id),
                            CONSTRAINT fk_reading_attempt_user FOREIGN KEY (user_id)
                                REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                        """
                    )

                conn.commit()
            finally:
                ddl_cursor.close()
        except Exception as exc:
            logger.debug(f"Bỏ qua migration schema tự động: {exc}")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    @classmethod
    def ensure_schema_and_seed(
        cls,
        db_manager: Optional[DatabaseConnectionManager] = None,
        schema_path: Optional[Path] = None,
    ) -> bool:
        """
        Hàm điều phối kiểm tra và nạp dữ liệu:
        1. Nếu bảng knowledge_nodes chưa có -> Tự động nạp schema.sql và seed 8 nút kiến thức.
        2. Nếu đã khởi tạo -> Kiểm tra migration nâng cấp cột/bảng mới an toàn.
        3. Nếu bảng questions / reading_passages / listening_exams còn thiếu dữ liệu -> Tự động nạp seed.
        """
        try:
            # 1. Khởi tạo schema và danh mục nút nếu chưa có
            if not cls.is_database_initialized(db_manager):
                logger.info("Phát hiện CSDL chưa có cấu trúc bảng hoặc nút kiến thức. Bắt đầu nạp schema.sql...")
                cls.run_schema_script(schema_path=schema_path, db_manager=db_manager)
            else:
                logger.info("CSDL đã có sẵn dữ liệu Đồ thị tri thức. Kiểm tra migration nâng cấp...")
                cls.ensure_schema_migrations(db_manager=db_manager)

            # 2. Khởi tạo ngân hàng câu hỏi gốc nếu bảng questions còn trống
            if not cls.has_questions_data(db_manager):
                questions_file = cls.get_default_questions_seed_path()
                if questions_file.is_file():
                    logger.info("Phát hiện bảng questions chưa có câu hỏi. Bắt đầu nạp seed_questions.sql...")
                    cls.run_schema_script(schema_path=questions_file, db_manager=db_manager)

            # 3. Khởi tạo ngân hàng bài đọc IELTS nếu bảng reading_passages còn thiếu
            if not cls.has_reading_data(db_manager):
                reading_file = cls.get_default_reading_seed_path()
                if reading_file.is_file():
                    logger.info("Phát hiện bảng reading_passages chưa đầy đủ bài đọc. Bắt đầu nạp seed_reading.sql...")
                    cls.run_schema_script(schema_path=reading_file, db_manager=db_manager)

            # 4. Khởi tạo ngân hàng đề thi nghe IELTS nếu bảng listening_exams còn thiếu
            if not cls.has_listening_data(db_manager):
                listening_file = cls.get_default_listening_seed_path()
                if listening_file.is_file():
                    logger.info("Phát hiện bảng listening_exams chưa đầy đủ đề thi nghe. Bắt đầu nạp seed_listening.sql...")
                    cls.run_schema_script(schema_path=listening_file, db_manager=db_manager)

            return True
        except DatabaseConnectionError as conn_err:
            logger.warning(
                f"Không thể kết nối MySQL để kiểm tra/nạp schema (chế độ offline): {conn_err}"
            )
            return False
        except Exception as exc:
            logger.error(f"Lỗi trong quá trình ensure_schema_and_seed: {exc}", exc_info=True)
            return False
