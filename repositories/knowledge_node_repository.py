from repositories.base_repository import BaseRepository

class KnowledgeNodeRepository(BaseRepository):

    def get_all_nodes(self) -> list:
        """Lấy danh sách tất cả nút kiến thức."""
        sql = "SELECT * FROM knowledge_nodes ORDER BY node_id ASC"
        return self.execute_query(sql, fetch_all=True)

    def get_node_by_code(self, node_code: str) -> dict:
        """Lấy thông tin nút kiến thức theo mã (VD: 'N1', 'N2')."""
        sql = "SELECT * FROM knowledge_nodes WHERE node_code = %s"
        return self.execute_query(sql, (node_code,), fetch_one=True)

    def get_node_by_id(self, node_id: int) -> dict:
        """Lấy chi tiết nút kiến thức theo ID."""
        sql = "SELECT * FROM knowledge_nodes WHERE node_id = %s"
        return self.execute_query(sql, (node_id,), fetch_one=True)