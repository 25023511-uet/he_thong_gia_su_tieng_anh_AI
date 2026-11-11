from typing import List, Optional
from repositories.base_repository import BaseRepository
from models.progress import UserProgress

class UserProgressRepository(BaseRepository):

    def get_by_user(self, user_id: int) -> List[UserProgress]:
        sql = "SELECT * FROM user_progress WHERE user_id = %s"
        rows = self.execute_query(sql, (user_id,))
        return [
            UserProgress(
                progress_id=r["progress_id"],
                user_id=r["user_id"],
                node_id=r["node_id"],
                weakness_score=float(r["weakness_score"]),
                is_unlocked=bool(r["is_unlocked"]),
                attempts_count=r["attempts_count"],
                last_practiced_at=r.get("last_practiced_at"),
                created_at=r.get("created_at"),
                updated_at=r.get("updated_at")
            )
            for r in rows
        ]

    def get_by_user_and_node(self, user_id: int, node_id: str) -> Optional[UserProgress]:
        sql = "SELECT * FROM user_progress WHERE user_id = %s AND node_id = %s"
        rows = self.execute_query(sql, (user_id, node_id.strip().upper()))
        if not rows:
            return None
        r = rows[0]
        return UserProgress(
            progress_id=r["progress_id"],
            user_id=r["user_id"],
            node_id=r["node_id"],
            weakness_score=float(r["weakness_score"]),
            is_unlocked=bool(r["is_unlocked"]),
            attempts_count=r["attempts_count"],
            last_practiced_at=r.get("last_practiced_at"),
            created_at=r.get("created_at"),
            updated_at=r.get("updated_at")
        )

    def upsert_progress(self, progress: UserProgress, cursor=None) -> bool:
        sql = """
            INSERT INTO user_progress (user_id, node_id, weakness_score, is_unlocked, attempts_count, last_practiced_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                weakness_score = VALUES(weakness_score),
                is_unlocked = VALUES(is_unlocked),
                attempts_count = VALUES(attempts_count),
                last_practiced_at = VALUES(last_practiced_at)
        """
        params = (
            progress.user_id,
            progress.node_id,
            progress.weakness_score,
            1 if progress.is_unlocked else 0,
            progress.attempts_count,
            progress.last_practiced_at
        )
        affected = self.execute_write(sql, params, cursor=cursor)
        return affected > 0

    def bulk_upsert_progress(self, progress_list: List[UserProgress], cursor=None) -> bool:
        for prog in progress_list:
            self.upsert_progress(prog, cursor=cursor)
        return True

# Alias alias tương thích
UserKnowledgeStateRepository = UserProgressRepository