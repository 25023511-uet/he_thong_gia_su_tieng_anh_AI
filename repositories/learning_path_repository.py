from typing import Optional
from repositories.base_repository import BaseRepository
from models.learning_path import LearningPath, LearningPathStep

class LearningPathRepository(BaseRepository):

    def save_learning_path(self, path: LearningPath, cursor=None) -> LearningPath:
        def _execute(cur):
            # 1. Đánh dấu các lộ trình cũ không còn active
            self.execute_write(
                "UPDATE learning_paths SET is_active = 0 WHERE user_id = %s",
                (path.user_id,),
                cursor=cur
            )

            # 2. Tạo bản ghi lộ trình mới và lấy lastrowid
            sql_path = """
                INSERT INTO learning_paths (
                    user_id, target_node_id, focus_node_id, 
                    algorithm_used, total_cost, is_target_unlocked, decision_message, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, 1)
            """
            params_path = (
                path.user_id,
                path.target_node_id,
                path.focus_node_id,
                path.algorithm_used,
                path.total_cost,
                1 if path.is_target_unlocked else 0,
                path.decision_message
            )
            path_id = self.execute_write(sql_path, params_path, cursor=cur, return_last_id=True)
            path.path_id = path_id

            # 3. Tạo các bước chi tiết trong lộ trình (lấy snapshot_weakness và step_status từ path.steps nếu có)
            steps_by_node = {
                s.node_id: s for s in (getattr(path, "steps", None) or [])
            }
            sql_step = """
                INSERT INTO learning_path_steps (path_id, step_order, node_id, snapshot_weakness, step_status)
                VALUES (%s, %s, %s, %s, %s)
            """
            for idx, node_id in enumerate(path.ordered_node_ids, start=1):
                step_obj = steps_by_node.get(node_id)
                snap_weakness = float(getattr(step_obj, "snapshot_weakness", 0.0)) if step_obj else 0.0
                status = (
                    getattr(step_obj, "step_status", None)
                    or ("CURRENT_FOCUS" if node_id == path.focus_node_id else "PENDING")
                )
                self.execute_write(sql_step, (path_id, idx, node_id, snap_weakness, status), cursor=cur)

            return path

        if cursor is not None:
            return _execute(cursor)
        else:
            with self._db_manager.transaction() as cur:
                return _execute(cur)

    def get_active_path(self, user_id: int) -> Optional[LearningPath]:
        sql_path = "SELECT * FROM learning_paths WHERE user_id = %s AND is_active = 1 ORDER BY created_at DESC, path_id DESC LIMIT 1"
        rows = self.execute_query(sql_path, (user_id,))
        if not rows:
            return None

        path_row = rows[0]
        path_id = path_row["path_id"]

        sql_steps = (
            "SELECT step_id, path_id, step_order, node_id, snapshot_weakness, step_status "
            "FROM learning_path_steps WHERE path_id = %s ORDER BY step_order ASC"
        )
        step_rows = self.execute_query(sql_steps, (path_id,))
        ordered_nodes = [s["node_id"] for s in step_rows]
        steps = [
            LearningPathStep(
                step_id=s.get("step_id"),
                path_id=s.get("path_id", path_id),
                step_order=int(s.get("step_order", idx)),
                node_id=s["node_id"],
                snapshot_weakness=float(s.get("snapshot_weakness", 0.0)),
                step_status=str(s.get("step_status", "PENDING")),
            )
            for idx, s in enumerate(step_rows, start=1)
        ]

        return LearningPath(
            path_id=path_id,
            user_id=path_row["user_id"],
            target_node_id=path_row["target_node_id"],
            focus_node_id=path_row["focus_node_id"],
            ordered_node_ids=ordered_nodes,
            algorithm_used=path_row["algorithm_used"],
            total_cost=float(path_row["total_cost"]),
            is_target_unlocked=bool(path_row["is_target_unlocked"]),
            decision_message=path_row.get("decision_message", ""),
            steps=steps,
            created_at=path_row.get("created_at")
        )