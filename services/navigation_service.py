"""
Navigation Service Module (Module 1 - Knowledge Graph & Routing)
Trung tâm điều phối lộ trình học tập thích ứng của hệ thống:
1. check_prerequisite(): Kiểm tra điều kiện tiên quyết và xác định các lỗ hổng
2. calculate_cost(): Tính tổng chi phí điểm yếu của các nút tiên quyết
3. route_decision(): Ra quyết định mở khóa hay chặn lại & vạch lộ trình bằng thuật toán
4. compare_strategies(): So sánh thực nghiệm A* Search vs. Greedy Routing (REQ-13)
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from config.settings import RoutingConfig, settings
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPath, LearningPathResult, LearningPathStep, PrerequisiteCheckResult
from models.progress import UserProgress
from services.progress_service import ProgressService
from services.routing_strategies import (
    AStarRoutingStrategy,
    GreedyThresholdRoutingStrategy,
    RoutingStrategy,
)
from utils.exceptions import EntityNotFoundError, ValidationError


class NavigationService:
    """
    Dịch vụ Điều hướng và Lập Lộ trình Học tập Thích ứng (Module 1).
    Đóng vai trò 'Nhạc trưởng' kết nối Đồ thị tri thức, Dữ liệu điểm yếu và Thuật toán tìm kiếm.
    """

    def __init__(
        self,
        graph: Optional[KnowledgeGraph] = None,
        progress_service: Optional[ProgressService] = None,
        strategy: Optional[RoutingStrategy] = None,
        path_repo: Optional[Any] = None,
        config: Optional[RoutingConfig] = None,
    ):
        self._graph: KnowledgeGraph = graph or KnowledgeGraph.create_default_8_node_graph()
        self._config: RoutingConfig = config or settings.routing
        self._progress_service: ProgressService = (
            progress_service or ProgressService(graph=self._graph, config=self._config)
        )
        self._strategy: RoutingStrategy = strategy or AStarRoutingStrategy(config=self._config)
        self._path_repo = path_repo

        self._pass_threshold: float = self._config.node_pass_threshold
        self._cost_threshold: float = self._config.prereq_cost_threshold

    def set_strategy(self, strategy: RoutingStrategy) -> None:
        """Hoán đổi chiến lược điều hướng linh hoạt (Strategy Pattern - REQ-11)"""
        self._strategy = strategy

    def calculate_cost(self, user_id: int, prerequisite_node_ids: List[str]) -> float:
        """
        Tính tổng chi phí điểm yếu của tập các nút tiên quyết trực tiếp:
        Cost = sum(weakness_score(p)) cho mọi p thuộc prerequisite_node_ids
        """
        if not prerequisite_node_ids:
            return 0.00

        progress_map = self._progress_service.get_user_progress_map(user_id)
        total = sum(
            progress_map[p].weakness_score
            for p in prerequisite_node_ids
            if p in progress_map
        )
        return round(float(total), 2)

    def check_prerequisite(self, user_id: int, target_node_id: str) -> PrerequisiteCheckResult:
        """
        Kiểm tra toàn diện điều kiện tiên quyết trước khi cho phép học chủ đề target_node_id:
        1. Quét tìm các nút tiên quyết trực tiếp và toàn bộ các nút tổ tiên
        2. Tính toán tổng chi phí điểm yếu Cost
        3. Thống kê danh sách các nút bị hổng kiến thức (weakness > pass_threshold)
        4. Kết luận học sinh đủ điều kiện (is_eligible) hay bị chặn lại
        """
        t_id = target_node_id.strip().upper()
        if t_id not in self._graph.get_all_nodes():
            raise EntityNotFoundError("KnowledgeNode", t_id)

        target_node = self._graph.get_node(t_id)
        direct_prereqs = self._graph.get_prerequisites(t_id)
        all_ancestors = sorted(list(self._graph.get_all_ancestors(t_id)))

        progress_map = self._progress_service.get_user_progress_map(user_id)
        total_cost = self.calculate_cost(user_id, direct_prereqs)

        # Lọc các nút tổ tiên bị hổng kiến thức
        weak_nodes = [
            anc for anc in all_ancestors
            if anc not in progress_map or progress_map[anc].weakness_score > self._pass_threshold
        ]

        # Đủ điều kiện khi: (1) Cost <= cost_threshold VÀ (2) Không có nút tổ tiên nào bị hổng
        is_cost_ok = total_cost <= self._cost_threshold
        has_no_weak_ancestors = len(weak_nodes) == 0
        is_eligible = is_cost_ok and has_no_weak_ancestors

        if is_eligible:
            reason = (
                f"Đủ điều kiện học [{target_node.node_name}]! "
                f"Tổng chi phí tiên quyết: {total_cost:.2f} <= {self._cost_threshold:.2f}."
            )
        else:
            reasons = []
            if not is_cost_ok:
                reasons.append(f"Tổng chi phí tiên quyết ({total_cost:.2f}) vượt quá ngưỡng ({self._cost_threshold:.2f})")
            if weak_nodes:
                weak_names = [self._graph.get_node(n).node_name for n in weak_nodes]
                reasons.append(f"Hổng kiến thức tại các nút: {', '.join(weak_names)}")
            reason = "; ".join(reasons)

        return PrerequisiteCheckResult(
            target_node_id=t_id,
            direct_prerequisites=direct_prereqs,
            all_ancestors=all_ancestors,
            weak_nodes=weak_nodes,
            total_cost=total_cost,
            cost_threshold=self._cost_threshold,
            is_eligible=is_eligible,
            reason=reason,
        )

    def route_decision(self, user_id: int, target_node_id: str) -> LearningPathResult:
        """
        Ra quyết định điều hướng lộ trình học tập (Trọng tâm của Module 1):
        - Nếu check_prerequisite() đạt: Cho phép học ngay target_node_id.
        - Nếu chưa đạt: Kích hoạt thuật toán A* Search để tìm đường đi ngắn nhất qua các nút hổng,
          gán focus_node_id cho nút nền tảng yếu nhất cần ôn tập trước.
        """
        t_id = target_node_id.strip().upper()
        if t_id not in self._graph.get_all_nodes():
            raise EntityNotFoundError("KnowledgeNode", t_id)

        progress_map = self._progress_service.get_user_progress_map(user_id)
        result = self._strategy.compute_path(self._graph, progress_map, t_id)

        # Lưu lộ trình vào Database nếu repository khả dụng (bỏ qua nếu trùng hoàn toàn lộ trình active hiện tại)
        if self._path_repo is not None and hasattr(self._path_repo, "save_learning_path"):
            should_save = True
            if hasattr(self._path_repo, "get_active_path"):
                try:
                    existing = self._path_repo.get_active_path(user_id)
                    if existing is not None and (
                        existing.target_node_id == t_id
                        and existing.focus_node_id == result.focus_node_id
                        and list(existing.ordered_node_ids) == list(result.ordered_node_ids)
                        and bool(existing.is_target_unlocked) == bool(result.is_target_unlocked)
                    ):
                        should_save = False
                except Exception:
                    should_save = True

            if should_save:
                steps: List[LearningPathStep] = []
                for idx, nid in enumerate(result.ordered_node_ids, start=1):
                    prog = progress_map.get(nid)
                    snap_weak = float(prog.weakness_score) if prog is not None else 5.0
                    is_passed = bool(prog is not None and prog.is_passed(self._pass_threshold))
                    if nid == result.focus_node_id:
                        step_status = "CURRENT_FOCUS"
                    elif is_passed and nid != t_id:
                        step_status = "COMPLETED"
                    else:
                        step_status = "PENDING"
                    steps.append(
                        LearningPathStep(
                            step_order=idx,
                            node_id=nid,
                            snapshot_weakness=snap_weak,
                            step_status=step_status,
                        )
                    )

                path_entity = LearningPath(
                    user_id=user_id,
                    target_node_id=t_id,
                    focus_node_id=result.focus_node_id,
                    ordered_node_ids=result.ordered_node_ids,
                    total_cost=result.total_cost,
                    algorithm_used=result.algorithm_used,
                    is_target_unlocked=result.is_target_unlocked,
                    decision_message=result.decision_message,
                    steps=steps,
                )
                self._path_repo.save_learning_path(path_entity)

        return result

    def compare_strategies(self, user_id: int, target_node_id: str) -> Dict[str, Any]:
        """
        So sánh thực nghiệm giữa 2 thuật toán: A* Search vs. Greedy Routing (REQ-13).
        Phục vụ trực tiếp việc lập Báo cáo Sản phẩm 2 của Đồ án AI.
        """
        t_id = target_node_id.strip().upper()
        progress_map = self._progress_service.get_user_progress_map(user_id)

        # 1. Chạy thuật toán A*
        astar_strat = AStarRoutingStrategy(config=self._config)
        start_astar = time.perf_counter()
        res_astar = astar_strat.compute_path(self._graph, progress_map, t_id)
        time_astar_ms = round((time.perf_counter() - start_astar) * 1000, 3)

        # 2. Chạy thuật toán Greedy
        greedy_strat = GreedyThresholdRoutingStrategy(config=self._config)
        start_greedy = time.perf_counter()
        res_greedy = greedy_strat.compute_path(self._graph, progress_map, t_id)
        time_greedy_ms = round((time.perf_counter() - start_greedy) * 1000, 3)

        # Tính tổng chi phí step_cost thực tế của từng lộ trình
        def _calc_path_cost(ordered_nodes: List[str]) -> float:
            cost = 0.0
            for nid in ordered_nodes[:-1]:  # Bỏ qua nút đích cuối cùng
                node = self._graph.get_node(nid)
                score = progress_map[nid].weakness_score if nid in progress_map else 5.0
                cost += float(node.level_tier * 10.0 + (10.0 - score))
            return round(cost, 2)

        astar_path_cost = _calc_path_cost(res_astar.ordered_node_ids)
        greedy_path_cost = _calc_path_cost(res_greedy.ordered_node_ids)

        return {
            "target_node_id": t_id,
            "astar": {
                "algorithm": "A* Search (f = g + h)",
                "ordered_path": res_astar.ordered_node_ids,
                "step_count": len(res_astar.ordered_node_ids),
                "focus_node": res_astar.focus_node_id,
                "path_cost": astar_path_cost,
                "execution_time_ms": time_astar_ms,
                "is_unlocked": res_astar.is_target_unlocked,
            },
            "greedy": {
                "algorithm": "Greedy Routing (Max Weakness Local)",
                "ordered_path": res_greedy.ordered_node_ids,
                "step_count": len(res_greedy.ordered_node_ids),
                "focus_node": res_greedy.focus_node_id,
                "path_cost": greedy_path_cost,
                "execution_time_ms": time_greedy_ms,
                "is_unlocked": res_greedy.is_target_unlocked,
            },
            "analysis": {
                "is_same_focus": res_astar.focus_node_id == res_greedy.focus_node_id,
                "is_astar_optimal": astar_path_cost <= greedy_path_cost,
                "summary": (
                    "Thuật toán A* Search đảm bảo tính tối ưu toàn cục nhờ kết hợp hàm Heuristic h(n) "
                    "với chi phí thực tế g(n), tôn trọng chặt chẽ cấp độ tiên quyết trên DAG."
                ),
            },
        }

