from typing import Any, Dict, List, Optional
from database.connection import DatabaseConnectionManager
from utils.exceptions import DatabaseError

class BaseRepository:
    """Lớp cơ sở trừu tượng cho mọi Repository"""
    
    def __init__(self, db_manager: Optional[DatabaseConnectionManager] = None):
        self._db_manager = db_manager or DatabaseConnectionManager.get_instance()

    def execute_query(self, sql: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Chạy lệnh SELECT và trả về danh sách dictionary"""
        conn = self._db_manager.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Exception as e:
            raise DatabaseError(f"Lỗi truy vấn SQL: {e}") from e
        finally:
            cursor.close()
            conn.close()

    def execute_write(self, sql: str, params: tuple = (), cursor=None, return_last_id: bool = False) -> int:
        """Chạy lệnh INSERT/UPDATE/DELETE. Có thể dùng chung cursor của transaction.
        Nếu return_last_id=True, trả về cursor.lastrowid; ngược lại trả về cursor.rowcount.
        """
        if cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid if return_last_id else cursor.rowcount
            
        conn = self._db_manager.get_connection()
        local_cursor = conn.cursor()
        try:
            local_cursor.execute(sql, params)
            conn.commit()
            return local_cursor.lastrowid if return_last_id else local_cursor.rowcount
        except Exception as e:
            conn.rollback()
            raise DatabaseError(f"Lỗi ghi dữ liệu SQL: {e}") from e
        finally:
            local_cursor.close()
            conn.close()