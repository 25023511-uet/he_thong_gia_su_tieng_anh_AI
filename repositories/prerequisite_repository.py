from repositories.base_repository import BaseRepository

class PrerequisiteRepository(BaseRepository):

    def get_prerequisites_for_node(self, node_id: int) -> list:
        """Lấy danh sách các nút kiến thức tiên quyết mà node_id này yêu cầu."""
        sql = """
            SELECT kn.* 
            FROM knowledge_nodes kn
            JOIN prerequisites p ON kn.node_id = p.prerequisite_node_id
            WHERE p.node_id = %s
        """
        return self.execute_query(sql, (node_id,), fetch_all=True)

    def get_dependent_nodes(self, node_id: int) -> list:
        """Lấy danh sách các nút kiến thức phụ thuộc vào node_id này."""
        sql = """
            SELECT kn.* 
            FROM knowledge_nodes kn
            JOIN prerequisites p ON kn.node_id = p.node_id
            WHERE p.prerequisite_node_id = %s
        """
        return self.execute_query(sql, (node_id,), fetch_all=True)