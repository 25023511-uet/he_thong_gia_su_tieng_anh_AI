"""
Dashboard Controller Module (PrepAI English)
Tổng hợp dữ liệu toàn diện cho Bảng điều khiển học tập cá nhân hóa (REQ-10).
"""

from __future__ import annotations

from typing import Optional

from controllers.base import BaseController
from models.dto import DashboardViewModel, ServiceResponse
from models.graph_models import KnowledgeGraph
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from services.user_service import UserService
from utils.exceptions import ValidationError


class DashboardController(BaseController):
    """
    Bộ điều phối Bảng điều khiển Tiến độ (Dashboard Controller - Module 3).
    Giao tiếp giữa DashboardView và các Service của Module 1.
    """

    def __init__(
        self,
        progress_service: Optional[ProgressService] = None,
        navigation_service: Optional[NavigationService] = None,
        user_service: Optional[UserService] = None,
        graph: Optional[KnowledgeGraph] = None,
    ) -> None:
        super().__init__(logger_name="PrepAI.DashboardController")
        self._graph = graph or KnowledgeGraph.create_default_8_node_graph()
        self._progress_service = progress_service or ProgressService(graph=self._graph)
        self._navigation_service = (
            navigation_service
            or NavigationService(graph=self._graph, progress_service=self._progress_service)
        )
        self._user_service = user_service or UserService()

    def get_dashboard_data(self, user_id: int) -> ServiceResponse[DashboardViewModel]:
        """
        Truy xuất và tổng hợp toàn bộ dữ liệu bảng điều khiển (Luồng 6):
        1. Lấy bản đồ điểm yếu (progress_map)
        2. Xác định điểm neo mục tiêu (target_node_id)
        3. Chạy thuật toán A* tính lộ trình tối ưu và focus_node
        4. Thống kê tỷ lệ thành thạo và đóng gói DashboardViewModel
        """
        def _action() -> DashboardViewModel:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

            progress_map = self._progress_service.get_user_progress_map(user_id)

            # Xác định target_node_id từ hồ sơ học sinh
            target_node_id = "N8"
            user = self._user_service.get_user_by_id(user_id)
            if user and user.target_node_id:
                target_node_id = user.target_node_id

            # Tính lộ trình học tập thông qua NavigationService (A* Search)
            learning_path = self._navigation_service.route_decision(user_id=user_id, target_node_id=target_node_id)

            # Thống kê số lượng chuyên đề
            mastered_count = sum(
                1 for p in progress_map.values() if p.weakness_score <= 3.5 and p.is_unlocked
            )
            in_progress_count = sum(
                1 for p in progress_map.values() if p.weakness_score > 3.5 and p.is_unlocked
            )
            locked_count = sum(1 for p in progress_map.values() if not p.is_unlocked)
            total_nodes = max(1, len(self._graph.get_all_nodes()))

            # Tính tỷ lệ thành thạo trung bình (%)
            mastery_percent_map = {
                nid: int(round((10.0 - p.weakness_score) * 10))
                for nid, p in progress_map.items()
            }
            avg_mastery = int(round(sum(mastery_percent_map.values()) / total_nodes))

            return DashboardViewModel(
                user_id=user_id,
                target_node_id=target_node_id,
                focus_node_id=learning_path.focus_node_id,
                knowledge_graph=self._graph,
                progress_map=progress_map,
                learning_path=learning_path,
                mastery_percent_map=mastery_percent_map,
                average_mastery_pct=avg_mastery,
                mastered_count=mastered_count,
                in_progress_count=in_progress_count,
                locked_count=locked_count,
                decision_message=learning_path.decision_message,
                is_target_unlocked=learning_path.is_target_unlocked,
            )

        return self._safe_execute("get_dashboard_data", _action)
