from typing import Optional, Dict, Any
from repositories.base_repository import BaseRepository
from models.user import User
from models.enums import UserRole

class UserRepository(BaseRepository):

    def _map_to_entity(self, row: Dict[str, Any]) -> Optional[User]:
        """Hàm phụ trợ ánh xạ từ dòng dữ liệu MySQL Dict sang thực thể User."""
        if not row:
            return None
        return User(
            user_id=row.get("user_id"),
            username=row.get("username", ""),
            password_hash=row.get("password_hash", ""),
            full_name=row.get("full_name", ""),
            role=UserRole(row.get("role", "STUDENT")),
            has_completed_diagnostic=bool(row.get("has_completed_diagnostic", 0)),
            target_node_id=row.get("target_node_id"),
            focus_node_id=row.get("focus_node_id"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    def create_user(self, user: User, cursor=None) -> User:
        """Thêm tài khoản học sinh mới vào CSDL."""
        sql = """
            INSERT INTO users (username, password_hash, full_name, role, has_completed_diagnostic, target_node_id, focus_node_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            user.username,
            user.password_hash,
            user.full_name,
            user.role.value if hasattr(user.role, 'value') else str(user.role),
            1 if user.has_completed_diagnostic else 0,
            user.target_node_id,
            user.focus_node_id,
        )
        user_id = self.execute_write(sql, params, cursor=cursor, return_last_id=True)
        user.user_id = user_id
        return user

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Truy xuất tài khoản học sinh theo user_id."""
        sql = "SELECT * FROM users WHERE user_id = %s"
        rows = self.execute_query(sql, (user_id,))
        return self._map_to_entity(rows[0]) if rows else None

    def get_by_username(self, username: str) -> Optional[User]:
        """Lấy thông tin tài khoản qua username (trả về đối tượng User)."""
        sql = "SELECT * FROM users WHERE username = %s"
        rows = self.execute_query(sql, (username.strip().lower(),))
        return self._map_to_entity(rows[0]) if rows else None

    def update_anchors(self, user_id: int, target_node_id: Optional[str], focus_node_id: Optional[str]) -> bool:
        """Cập nhật điểm neo điều hướng của thuật toán A*."""
        sql = """
            UPDATE users 
            SET target_node_id = %s, focus_node_id = %s 
            WHERE user_id = %s
        """
        affected = self.execute_write(sql, (target_node_id, focus_node_id, user_id))
        return affected > 0

    def mark_diagnostic_completed(self, user_id: int, cursor=None) -> bool:
        """Đánh dấu học sinh đã hoàn thành bài kiểm tra đầu vào."""
        sql = "UPDATE users SET has_completed_diagnostic = 1 WHERE user_id = %s"
        affected = self.execute_write(sql, (user_id,), cursor)
        return affected > 0