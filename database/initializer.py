"""
Database Initializer Module (Module 4 - Data Access & Infrastructure)
Tự động kiểm tra tính toàn vẹn của CSDL và nạp dữ liệu gốc (schema.sql & seed_questions.sql)
khi ứng dụng khởi chạy lần đầu theo đặc tả thiết kế hệ thống.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from database.connection import DatabaseConnectionManager
from utils.exceptions import DatabaseConnectionError, DatabaseError

logger = logging.getLogger("PrepAI.DatabaseInitializer")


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
        Kiểm tra bảng reading_passages đã có dữ liệu bài đọc IELTS hay chưa.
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
            return total > 0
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
        Kiểm tra bảng listening_exams đã có dữ liệu đề thi nghe IELTS hay chưa.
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
            return total > 0
        except Exception:
            return False
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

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

        # Tách các câu lệnh SQL theo dấu chấm phẩy an toàn
        statements = []
        current_stmt: list[str] = []
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("--"):
                continue
            current_stmt.append(line)
            if stripped.endswith(";"):
                statements.append("\n".join(current_stmt))
                current_stmt = []

        if current_stmt:
            remaining = "\n".join(current_stmt).strip()
            if remaining and not remaining.startswith("--"):
                statements.append(remaining)

        manager = db_manager or DatabaseConnectionManager.get_instance()
        conn = None
        cursor = None
        try:
            conn = manager.get_connection()
            cursor = conn.cursor()
            for stmt in statements:
                stmt_clean = stmt.strip()
                if stmt_clean:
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
    def ensure_schema_and_seed(
        cls,
        db_manager: Optional[DatabaseConnectionManager] = None,
        schema_path: Optional[Path] = None,
    ) -> bool:
        """
        Hàm điều phối kiểm tra và nạp dữ liệu:
        1. Nếu bảng knowledge_nodes chưa có -> Tự động nạp schema.sql và seed 8 nút kiến thức.
        2. Nếu bảng questions chưa có câu hỏi -> Tự động nạp seed_questions.sql.
        """
        try:
            # 1. Khởi tạo schema và danh mục nút nếu chưa có
            if not cls.is_database_initialized(db_manager):
                logger.info("Phát hiện CSDL chưa có cấu trúc bảng hoặc nút kiến thức. Bắt đầu nạp schema.sql...")
                cls.run_schema_script(schema_path=schema_path, db_manager=db_manager)
            else:
                logger.info("CSDL đã có sẵn dữ liệu Đồ thị tri thức. Bỏ qua nạp lại schema.")

            # 2. Khởi tạo ngân hàng câu hỏi gốc nếu bảng questions còn trống
            if not cls.has_questions_data(db_manager):
                questions_file = cls.get_default_questions_seed_path()
                if questions_file.is_file():
                    logger.info("Phát hiện bảng questions chưa có câu hỏi. Bắt đầu nạp seed_questions.sql...")
                    cls.run_schema_script(schema_path=questions_file, db_manager=db_manager)

            # 3. Khởi tạo ngân hàng bài đọc IELTS nếu bảng reading_passages còn trống
            if not cls.has_reading_data(db_manager):
                reading_file = cls.get_default_reading_seed_path()
                if reading_file.is_file():
                    logger.info("Phát hiện bảng reading_passages chưa có bài đọc. Bắt đầu nạp seed_reading.sql...")
                    cls.run_schema_script(schema_path=reading_file, db_manager=db_manager)

            # 4. Khởi tạo ngân hàng đề thi nghe IELTS nếu bảng listening_exams còn trống
            if not cls.has_listening_data(db_manager):
                listening_file = cls.get_default_listening_seed_path()
                if listening_file.is_file():
                    logger.info("Phát hiện bảng listening_exams chưa có đề thi nghe. Bắt đầu nạp seed_listening.sql...")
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
