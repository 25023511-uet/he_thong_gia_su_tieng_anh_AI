"""
Progress Service Module (Module 1 - Knowledge Graph & Routing)
Quản lý Năng lực học tập của học sinh trên Đồ thị tri thức:
1. Khởi tạo và truy xuất bản đồ điểm yếu (Progress Map) 8 nút kiến thức
2. Cập nhật biến thiên điểm yếu (weakness_score) và lưu vết lịch sử
3. Đánh giá và tự động mở khóa lan truyền các nút kiến thức khi đủ điều kiện tiên quyết
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from config.settings import RoutingConfig, settings
from models.graph_models import KnowledgeGraph
from models.progress import UserProgress, WeaknessHistoryEntry
from utils.exceptions import EntityNotFoundError, ValidationError


class ProgressService:
    """
    Dịch vụ quản lý tiến độ và điểm yếu của học sinh (Module 1).
    Phối hợp cùng KnowledgeGraph để theo dõi trạng thái mở khóa trên toàn bộ đồ thị.
    """

    def __init__(
        self,
        graph: Optional[KnowledgeGraph] = None,
        progress_repo: Optional[Any] = None,
        history_repo: Optional[Any] = None,
        config: Optional[RoutingConfig] = None,
    ):
        self._graph: KnowledgeGraph = graph or KnowledgeGraph.create_default_8_node_graph()
        self._progress_repo = progress_repo
        self._history_repo = history_repo
        self._config: RoutingConfig = config or settings.routing
        self._pass_threshold: float = self._config.node_pass_threshold

        # In-memory storage dự phòng khi chạy offline hoặc chạy test không có DB
        self._in_memory_progress: Dict[int, Dict[str, UserProgress]] = {}
        self._in_memory_history: List[WeaknessHistoryEntry] = []

    def initialize_default_progress(self, user_id: int) -> Dict[str, UserProgress]:
        """
        Khởi tạo tiến độ mặc định cho học sinh mới:
        - Mở khóa các nút Cấp độ 1 (Nền tảng gốc: N1, N2, N3) với điểm yếu mặc định 5.0
        - Khóa các nút Cấp độ 2 (N4, N5, N6) và Cấp độ 3 (N7, N8) với điểm yếu mặc định 5.0
        """
        if user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

        progress_map: Dict[str, UserProgress] = {}
        for node_id, node in self._graph.get_all_nodes().items():
            # Nút Cấp 1 không có tiên quyết -> mở khóa mặc định
            is_unlocked = len(node.prerequisite_ids) == 0
            prog = UserProgress(
                user_id=user_id,
                node_id=node_id,
                weakness_score=5.00,
                is_unlocked=is_unlocked,
                attempts_count=0,
            )
            progress_map[node_id] = prog

        if self._progress_repo is not None and hasattr(self._progress_repo, "bulk_upsert_progress"):
            self._progress_repo.bulk_upsert_progress(list(progress_map.values()))

        self._in_memory_progress[user_id] = progress_map
        return progress_map

    def get_user_progress_map(self, user_id: int) -> Dict[str, UserProgress]:
        """
        Lấy toàn bộ bản đồ điểm yếu của học sinh theo mã nút (N1..N8).
        Nếu học sinh chưa có dữ liệu trong hệ thống, tự động Lazy Initialization.
        """
        if user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

        # 1. Thử lấy từ Database Repository nếu có
        if self._progress_repo is not None and hasattr(self._progress_repo, "get_by_user"):
            records = self._progress_repo.get_by_user(user_id)
            if records:
                db_map = {p.node_id: p for p in records}
                # Bổ sung các nút còn thiếu nếu đồ thị có cập nhật nút mới
                for node_id in self._graph.get_all_nodes():
                    if node_id not in db_map:
                        node = self._graph.get_node(node_id)
                        db_map[node_id] = UserProgress(
                            user_id=user_id,
                            node_id=node_id,
                            weakness_score=5.00,
                            is_unlocked=(len(node.prerequisite_ids) == 0),
                        )
                return db_map

        # 2. Sử dụng bộ nhớ in-memory
        if user_id not in self._in_memory_progress:
            return self.initialize_default_progress(user_id)

        return self._in_memory_progress[user_id]

    def update_weakness_score(
        self,
        user_id: int,
        node_id: str,
        new_score: float,
        session_id: Optional[int] = None,
    ) -> UserProgress:
        """
        Cập nhật điểm yếu mới sau khi học sinh hoàn thành một bài luyện tập.
        Tự động ghi vết vào lịch sử (Weakness History).
        """
        n_id = node_id.strip().upper()
        if n_id not in self._graph.get_all_nodes():
            raise EntityNotFoundError("KnowledgeNode", n_id)

        progress_map = self.get_user_progress_map(user_id)
        prog = progress_map.get(n_id)

        if prog is None:
            prog = UserProgress(user_id=user_id, node_id=n_id, weakness_score=new_score)
            progress_map[n_id] = prog

        old_score = prog.weakness_score
        prog.record_practice(new_score)

        # Lưu vết biến thiên điểm yếu vào lịch sử
        history_entry = WeaknessHistoryEntry(
            user_id=user_id,
            node_id=n_id,
            session_id=session_id,
            old_score=old_score,
            new_score=prog.weakness_score,
            recorded_at=datetime.now(),
        )

        if self._history_repo is not None and hasattr(self._history_repo, "save_history"):
            self._history_repo.save_history(history_entry)
        else:
            self._in_memory_history.append(history_entry)

        if self._progress_repo is not None and hasattr(self._progress_repo, "upsert_progress"):
            self._progress_repo.upsert_progress(prog)

        return prog

    def evaluate_and_unlock_nodes(self, user_id: int) -> List[str]:
        """
        Đánh giá và tự động mở khóa lan truyền (Propagation Unlocking) trên DAG:
        Duyệt qua tất cả các nút đang bị khóa. Nếu TẤT CẢ các nút tiên quyết trực tiếp của nó
        đều đã được mở khóa VÀ có điểm yếu <= pass_threshold (3.50), thì mở khóa nút đó!
        Trả về danh sách mã các nút vừa được mở khóa mới.
        """
        progress_map = self.get_user_progress_map(user_id)
        newly_unlocked: List[str] = []

        # Sắp xếp tô-pô để đảm bảo xét nút cha trước, nút con sau
        topo_order = self._graph.topological_sort()

        for node_id in topo_order:
            prog = progress_map[node_id]
            if prog.is_unlocked:
                continue

            prereqs = self._graph.get_prerequisites(node_id)
            if not prereqs:
                prog.is_unlocked = True
                newly_unlocked.append(node_id)
                if self._progress_repo is not None and hasattr(self._progress_repo, "upsert_progress"):
                    self._progress_repo.upsert_progress(prog)
                continue

            # Kiểm tra: Tất cả nút tiên quyết trực tiếp đã mở khóa VÀ đạt chuẩn <= 3.5 chưa?
            can_unlock = all(
                prereq_id in progress_map
                and progress_map[prereq_id].is_unlocked
                and progress_map[prereq_id].weakness_score <= self._pass_threshold
                for prereq_id in prereqs
            )

            if can_unlock:
                prog.is_unlocked = True
                newly_unlocked.append(node_id)
                if self._progress_repo is not None and hasattr(self._progress_repo, "upsert_progress"):
                    self._progress_repo.upsert_progress(prog)

        return newly_unlocked

    def get_weakness_history(self, user_id: int, node_id: Optional[str] = None) -> List[WeaknessHistoryEntry]:
        """Truy xuất lịch sử thay đổi điểm yếu để vẽ biểu đồ tiến độ"""
        if self._history_repo is not None and hasattr(self._history_repo, "get_by_user"):
            return self._history_repo.get_by_user(user_id, node_id)

        entries = [e for e in self._in_memory_history if e.user_id == user_id]
        if node_id:
            n_id = node_id.strip().upper()
            entries = [e for e in entries if e.node_id == n_id]
        return entries

