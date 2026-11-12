from typing import Any, Dict, List, Optional
from repositories.base_repository import BaseRepository


class KnowledgeNodeRepository(BaseRepository):

    def get_all_nodes(self) -> List[Dict[str, Any]]:
        """Lấy danh sách tất cả nút kiến thức."""
        sql = "SELECT * FROM knowledge_nodes ORDER BY level_tier ASC, node_id ASC"
        return self.execute_query(sql)

    def get_node_by_id(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Lấy chi tiết nút kiến thức theo node_id (VD: 'N1', 'N2')."""
        sql = "SELECT * FROM knowledge_nodes WHERE node_id = %s"
        rows = self.execute_query(sql, (str(node_id).strip().upper(),))
        return rows[0] if rows else None

    def get_node_by_code(self, node_code: str) -> Optional[Dict[str, Any]]:
        """Lấy thông tin nút kiến thức theo mã (VD: 'N1', 'N2') - tương thích ngược."""
        return self.get_node_by_id(node_code)
