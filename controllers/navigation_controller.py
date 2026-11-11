"""
Navigation Controller Module (PrepAI English)
Điều phối chọn chuyên đề mục tiêu và tính toán lộ trình thích ứng bằng A* Search (REQ-04, REQ-05).
"""

from __future__ import annotations

from typing import Any, Optional

from controllers.base import BaseController
from models.dto import ServiceResponse
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPath, LearningPathResult
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from services.user_service import UserService
from utils.exceptions import ValidationError


class NavigationController(BaseController):
    """
    Bộ điều phối Điều hướng & Lộ trình Học tập (Navigation Controller - Module 1).
    Giao tiếp giữa DashboardView và NavigationService.
    """

    def __init__(
        self,
        navigation_service: Optional[NavigationService] = None,
        progress_service: Optional[ProgressService] = None,
        user_service: Optional[UserService] = None,
        graph: Optional[KnowledgeGraph] = None,
    ) -> None:
        super().__init__(logger_name="PrepAI.NavigationController")
        self._graph = graph or KnowledgeGraph.create_default_8_node_graph()
        self._progress_service = progress_service or ProgressService(graph=self._graph)
        self._navigation_service = (
            navigation_service
            or NavigationService(graph=self._graph, progress_service=self._progress_service)
        )
        self._user_service = user_service or UserService()

    def select_target_topic(self, user_id: int, target_node_id: str) -> ServiceResponse[Any]:
        """
        Xử lý khi học sinh chọn một chuyên đề mục tiêu muốn chinh phục (INT-03).
        Gọi NavigationService.route_decision() để chạy thuật toán A* và cập nhật focus_node.
        """
        def _action() -> Any:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

            clean_node_id = target_node_id.strip().upper() if target_node_id else ""
            if not clean_node_id:
                raise ValidationError("Mã chuyên đề mục tiêu (target_node_id) không được để trống.", field_name="target_node_id")

            # Tính toán đường đi tối ưu thông qua NavigationService
            path_result = self._navigation_service.route_decision(user_id=user_id, target_node_id=clean_node_id)

            # Cập nhật Điểm Neo (anchors) vào hồ sơ người dùng nếu người dùng tồn tại
            try:
                self._user_service.update_learning_anchors(
                    user_id=user_id,
                    target_node_id=clean_node_id,
                    focus_node_id=path_result.focus_node_id,
                )
            except Exception:
                pass

            return path_result

        return self._safe_execute("select_target_topic", _action)

    def get_current_learning_path(self, user_id: int) -> ServiceResponse[Any]:
        """
        Truy xuất lộ trình học tập hiện tại của học sinh.
        Nếu hệ thống chưa lưu lộ trình, tự động kích hoạt tính toán dựa trên mục tiêu của học sinh.
        """
        def _action() -> Any:
            if user_id <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

            target_node_id = "N8"
            user = self._user_service.get_user_by_id(user_id)
            if user and user.target_node_id:
                target_node_id = user.target_node_id

            return self._navigation_service.route_decision(user_id=user_id, target_node_id=target_node_id)

        return self._safe_execute("get_current_learning_path", _action)
