from typing import Any, Dict, List
from repositories.base_repository import BaseRepository


class PrerequisiteRepository(BaseRepository):

    def get_prerequisites_for_node(self, node_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách các nút kiến thức tiên quyết mà node_id này yêu cầu."""
        sql = """
            SELECT kn.* 
            FROM knowledge_nodes kn
            JOIN node_prerequisites p ON kn.node_id = p.prereq_node_id
            WHERE p.node_id = %s
            ORDER BY kn.level_tier ASC, kn.node_id ASC
        """
        return self.execute_query(sql, (str(node_id).strip().upper(),))

    def get_dependent_nodes(self, node_id: str) -> List[Dict[str, Any]]:
        """Lấy danh sách các nút kiến thức phụ thuộc vào node_id này."""
        sql = """
            SELECT kn.* 
            FROM knowledge_nodes kn
            JOIN node_prerequisites p ON kn.node_id = p.node_id
            WHERE p.prereq_node_id = %s
            ORDER BY kn.level_tier ASC, kn.node_id ASC
        """
        return self.execute_query(sql, (str(node_id).strip().upper(),))

    def get_all_edges(self) -> List[Dict[str, str]]:
        """Lấy toàn bộ các cạnh tiên quyết (node_id, prereq_node_id) trong đồ thị."""
        sql = "SELECT node_id, prereq_node_id FROM node_prerequisites ORDER BY node_id, prereq_node_id"
        return self.execute_query(sql)

    def get_prerequisite_ids(self, node_id: str) -> List[str]:
        """Lấy danh sách mã các nút tiên quyết trực tiếp của node_id (VD: ['N1', 'N3', 'N4'])."""
        sql = "SELECT prereq_node_id FROM node_prerequisites WHERE node_id = %s ORDER BY prereq_node_id ASC"
        rows = self.execute_query(sql, (str(node_id).strip().upper(),))
        return [r["prereq_node_id"] for r in rows]

    def get_prerequisites(self, node_id: str) -> List[str]:
        """Bí danh của get_prerequisite_ids theo Hợp đồng INT-04. Trả về list[str] (VD: ['N1', 'N3', 'N4'])."""
        return self.get_prerequisite_ids(node_id)
