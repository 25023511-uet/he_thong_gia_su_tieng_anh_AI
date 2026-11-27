from __future__ import annotations

import os
import re
import threading
from contextlib import contextmanager
from typing import Any, Iterator, Optional

try:
    import mysql.connector
    from mysql.connector import pooling
    from mysql.connector.pooling import PooledMySQLConnection
except ImportError:
    mysql = None
    pooling = None
    PooledMySQLConnection = Any  # type: ignore

from config.settings import DBConfig, settings
from utils.exceptions import DatabaseConnectionError, DatabaseError

_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class DatabaseConnectionManager:
    """Singleton quản lý Connection Pool và Transaction Context."""
    _instance: Optional[DatabaseConnectionManager] = None
    _lock: threading.Lock = threading.Lock()

    def __init__(self, config: Optional[DBConfig] = None):
        if DatabaseConnectionManager._instance is not None:
            raise Exception("Sử dụng get_instance() để lấy đối tượng Singleton.")

        self.config = config or settings.db
        if pooling is None or mysql is None:
            raise DatabaseConnectionError(
                "Thư viện 'mysql-connector-python' chưa được cài đặt. "
                "Vui lòng chạy: pip install mysql-connector-python"
            )

        connect_timeout = int(os.getenv("DB_CONNECT_TIMEOUT", "5"))
        pool_kwargs = {
            "pool_name": self.config.pool_name,
            "pool_size": self.config.pool_size,
            "pool_reset_session": True,
            "host": self.config.host,
            "port": self.config.port,
            "user": self.config.user,
            "password": self.config.password,
            "database": self.config.database,
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "use_unicode": True,
            "connection_timeout": connect_timeout,
        }
        try:
            self._pool = pooling.MySQLConnectionPool(**pool_kwargs)
        except Exception as e:
            err_no = getattr(e, "errno", None)
            if err_no == 1049 or "unknown database" in str(e).lower():
                self._create_database_if_missing(connect_timeout)
                try:
                    self._pool = pooling.MySQLConnectionPool(**pool_kwargs)
                    return
                except Exception as retry_err:
                    raise DatabaseConnectionError(f"Lỗi khởi tạo Pool sau khi tạo DB: {retry_err}") from retry_err
            raise DatabaseConnectionError(f"Lỗi khởi tạo Pool: {e}")

    def _create_database_if_missing(self, connect_timeout: int) -> None:
        """Tự động tạo database utf8mb4 nếu kết nối MySQL báo lỗi Unknown database (1049)."""
        db_name = (self.config.database or "").strip()
        if not _DB_NAME_RE.fullmatch(db_name):
            raise DatabaseConnectionError(f"Tên database không hợp lệ: {db_name!r}")

        temp_conn = None
        temp_cursor = None
        try:
            temp_conn = mysql.connector.connect(
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
                use_unicode=True,
                connection_timeout=connect_timeout,
            )
            temp_cursor = temp_conn.cursor()
            temp_cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            temp_conn.commit()
        except Exception as exc:
            raise DatabaseConnectionError(f"Không thể tự động tạo database '{db_name}': {exc}") from exc
        finally:
            if temp_cursor is not None:
                temp_cursor.close()
            if temp_conn is not None:
                temp_conn.close()

    @classmethod
    def get_instance(cls, config: Optional[DBConfig] = None) -> DatabaseConnectionManager:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls(config)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Đặt lại Singleton (phục vụ kiểm thử hoặc tái kết nối)."""
        with cls._lock:
            cls._instance = None

    def get_connection(self) -> PooledMySQLConnection:
        if not hasattr(self, "_pool") or self._pool is None:
            raise DatabaseConnectionError("MySQL Connection Pool chưa được khởi tạo.")
        try:
            return self._pool.get_connection()
        except Exception as e:
            raise DatabaseConnectionError(f"Không thể lấy kết nối từ Pool: {e}")

    @contextmanager
    def transaction(self) -> Iterator[Any]:
        """Context manager đảm bảo tính nguyên tử (Atomicity)."""
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise DatabaseError(f"Transaction thất bại, đã rollback: {e}") from e
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
