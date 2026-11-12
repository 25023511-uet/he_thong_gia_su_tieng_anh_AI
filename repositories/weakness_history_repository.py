from typing import List, Optional
from repositories.base_repository import BaseRepository
from models.progress import WeaknessHistoryEntry

class WeaknessHistoryRepository(BaseRepository):

    def save_history(self, entry: WeaknessHistoryEntry, cursor=None) -> int:
        sql = """
            INSERT INTO weakness_history (user_id, node_id, session_id, old_score, new_score, recorded_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """
        params = (entry.user_id, entry.node_id, entry.session_id, entry.old_score, entry.new_score)
        return self.execute_write(sql, params, cursor=cursor, return_last_id=True)

    def get_by_user(self, user_id: int, node_id: Optional[str] = None) -> List[WeaknessHistoryEntry]:
        if node_id:
            sql = "SELECT * FROM weakness_history WHERE user_id = %s AND node_id = %s ORDER BY recorded_at ASC"
            rows = self.execute_query(sql, (user_id, node_id.strip().upper()))
        else:
            sql = "SELECT * FROM weakness_history WHERE user_id = %s ORDER BY recorded_at ASC"
            rows = self.execute_query(sql, (user_id,))

        return [
            WeaknessHistoryEntry(
                history_id=r["history_id"],
                user_id=r["user_id"],
                node_id=r["node_id"],
                session_id=r["session_id"],
                old_score=float(r["old_score"]),
                new_score=float(r["new_score"]),
                recorded_at=r["recorded_at"]
            )
            for r in rows
        ]