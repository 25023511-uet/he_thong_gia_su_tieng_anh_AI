from typing import Optional, Dict, Any
from repositories.base_repository import BaseRepository
# from models.user import User  # Nhắc thành viên làm models hoàn thiện file này

class UserRepository(BaseRepository):
    
    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Lấy thông tin tài khoản qua username"""
        sql = "SELECT * FROM users WHERE username = %s"
        result = self.execute_query(sql, (username,))
        return result[0] if result else None

    def update_anchors(self, user_id: int, target_node_id: Optional[str], focus_node_id: Optional[str]) -> bool:
        """Cập nhật điểm neo điều hướng của thuật toán A*"""
        sql = """
            UPDATE users 
            SET target_node_id = %s, focus_node_id = %s 
            WHERE user_id = %s
        """
        affected = self.execute_write(sql, (target_node_id, focus_node_id, user_id))
        return affected > 0

    def mark_diagnostic_completed(self, user_id: int, cursor=None) -> bool:
        """Đánh dấu học sinh đã hoàn thành bài kiểm tra đầu vào"""
        sql = "UPDATE users SET has_completed_diagnostic = 1 WHERE user_id = %s"
        affected = self.execute_write(sql, (user_id,), cursor)
        return affected > 0