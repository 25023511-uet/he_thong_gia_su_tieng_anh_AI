from __future__ import annotations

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


class DatabaseConnectionManager:
    """Singleton quản lý Connection Pool và Transaction Context."""
    _instance: Optional[DatabaseConnectionManager] = None

    def __init__(self, config: Optional[DBConfig] = None):
        if DatabaseConnectionManager._instance is not None:
            raise Exception("Sử dụng get_instance() để lấy đối tượng Singleton.")
        
        self.config = config or settings.db
        if pooling is None:
            raise DatabaseConnectionError(
                "Thư viện 'mysql-connector-python' chưa được cài đặt. "
                "Vui lòng chạy: pip install mysql-connector-python"
            )
        try:
            self._pool = pooling.MySQLConnectionPool(
                pool_name=self.config.pool_name,
                pool_size=self.config.pool_size,
                pool_reset_session=True,
                host=self.config.host,
                port=self.config.port,
                user=self.config.user,
                password=self.config.password,
                database=self.config.database
            )
        except Exception as e:
            raise DatabaseConnectionError(f"Lỗi khởi tạo Pool: {e}")

    @classmethod
    def get_instance(cls, config: Optional[DBConfig] = None) -> DatabaseConnectionManager:
        if cls._instance is None:
            cls._instance = cls(config)
        return cls._instance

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
