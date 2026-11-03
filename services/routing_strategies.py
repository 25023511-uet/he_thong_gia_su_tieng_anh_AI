"""
Routing Strategies Module (Module 1 - Classical AI Search)
Áp dụng mẫu thiết kế Strategy Pattern để cài đặt các giải thuật tìm kiếm lộ trình học:
1. RoutingStrategy: Interface trừu tượng
2. AStarRoutingStrategy: Giải thuật A* Search tối ưu với hàm đánh giá f(n) = g(n) + h(n)
3. GreedyThresholdRoutingStrategy: Chiến lược Tham lam cục bộ phục vụ đối chuẩn thực nghiệm
"""

from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Set, Tuple

from config.settings import RoutingConfig, settings
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPathResult
from models.progress import UserProgress


class RoutingStrategy(ABC):
    """
    Interface Chiến lược Điều hướng (Strategy Pattern - REQ-11).
    Cho phép hoán đổi linh hoạt giữa thuật toán A* Search và Greedy
    mà không cần chỉnh sửa mã nguồn của NavigationService.
    """

    @abstractmethod
    def compute_path(
        self,
        graph: KnowledgeGraph,
        progress_map: Dict[str, UserProgress],
        target_node_id: str,
    ) -> LearningPathResult:
        """
        Tìm kiếm lộ trình học tập tối ưu từ trạng thái năng lực hiện tại
        tới nút mục tiêu target_node_id.
        """
        pass


class AStarRoutingStrategy(RoutingStrategy):
    """
    Chiến lược điều hướng tối ưu bằng Giải thuật Tìm kiếm A* (A* Search Algorithm).

    Định nghĩa bài toán không gian trạng thái:
    - Trạng thái S (State): Tập hợp các nút kiến thức đã đạt chuẩn (weakness <= pass_threshold).
    - Trạng thái ban đầu S0: Các nút mà học sinh đã thành thạo sẵn.
    - Trạng thái đích S_goal: Trạng thái mà TẤT CẢ các nút tổ tiên của target_node đều thuộc S
      (tức target_node đã đủ điều kiện tiên quyết để mở khóa).
    - Hành động hợp lệ: Chọn học một nút v chưa đạt chuẩn sao cho mọi nút tiên quyết trực tiếp
      của v đều đã nằm trong S (prerequisites(v) ⊆ S).
    - Chi phí bước thực tế g(v):
        g(v) = level_tier(v) * 10.0 + (10.0 - weakness(v))
        -> Ưu tiên giải quyết nút cấp nền tảng (Tier 1) trước, và trong cùng cấp thì
           ưu tiên nút có điểm yếu cao hơn (10 - weakness nhỏ hơn).
    - Hàm Heuristic h(S):
        Tổng chi phí ước lượng tối thiểu của các nút tổ tiên còn bị hổng (Admissible & Consistent).
    """

    def __init__(self, config: Optional[RoutingConfig] = None):
        self.config: RoutingConfig = config or settings.routing
        self.node_pass_threshold: float = self.config.node_pass_threshold
        self.prereq_cost_threshold: float = self.config.prereq_cost_threshold

    def _calculate_step_cost(self, node_id: str, graph: KnowledgeGraph, progress_map: Dict[str, UserProgress]) -> float:
        """
        Tính chi phí thực tế khi học nút node_id.
        Ưu tiên: Level Tier thấp hơn -> Điểm yếu cao hơn.
        """
        node = graph.get_node(node_id)
        prog = progress_map.get(node_id)
        weakness = prog.weakness_score if prog else 5.0
        # Tier 1 có cost base = 10, Tier 2 = 20, Tier 3 = 30
        # weakness càng lớn (VD: 8.5) thì (10.0 - 8.5) = 1.5 -> chi phí càng nhỏ -> A* duyệt trước!
        return float(node.level_tier * 10.0 + (10.0 - weakness))

    def _heuristic(
        self,
        current_state: FrozenSet[str],
        unmastered_ancestors: Set[str],
        graph: KnowledgeGraph,
        progress_map: Dict[str, UserProgress],
    ) -> float:
        """
        Hàm Heuristic h(S): Ước lượng chi phí tối thiểu còn lại để đạt S_goal.
        Tính tổng step_cost của các nút tổ tiên còn thiếu trong trạng thái hiện tại.
        Đảm bảo tính chấp nhận được (Admissible) vì mỗi nút còn thiếu bắt buộc phải được học.
        """
        remaining = unmastered_ancestors - current_state
        return sum(self._calculate_step_cost(nid, graph, progress_map) for nid in remaining)

    def compute_path(
        self,
        graph: KnowledgeGraph,
        progress_map: Dict[str, UserProgress],
        target_node_id: str,
    ) -> LearningPathResult:
        target_id = target_node_id.strip().upper()
        target_node = graph.get_node(target_id)

        # 1. Thu thập tập tiên quyết trực tiếp và toàn bộ tổ tiên
        direct_prereqs = graph.get_prerequisites(target_id)
        all_ancestors = graph.get_all_ancestors(target_id)

        # Tính tổng chi phí điểm yếu của các nút tiên quyết trực tiếp
        total_direct_cost = sum(
            progress_map[p].weakness_score for p in direct_prereqs if p in progress_map
        )

        # Kiểm tra danh sách các nút tổ tiên bị hổng (weakness > pass_threshold)
        unmastered_ancestors = {
            anc for anc in all_ancestors
            if anc not in progress_map or progress_map[anc].weakness_score > self.node_pass_threshold
        }

        # 2. Trường hợp ĐẠT: Không có nút tổ tiên nào bị hổng và tổng Cost <= ngưỡng
        if not unmastered_ancestors and total_direct_cost <= self.prereq_cost_threshold:
            return LearningPathResult(
                target_node_id=target_id,
                focus_node_id=target_id,
                ordered_node_ids=[target_id],
                total_cost=round(total_direct_cost, 2),
                algorithm_used="ASTAR",
                is_target_unlocked=True,
                decision_message=f"Bạn đã đáp ứng đầy đủ điều kiện tiên quyết. Chủ đề [{target_node.node_name}] đã được mở khóa!",
            )

        # 3. Trường hợp CHƯA ĐẠT: Chạy thuật toán A* Search tìm đường đi qua các nút bị hổng
        # Khởi tạo trạng thái ban đầu: Các nút trong all_ancestors đã đạt chuẩn
        initial_mastered: FrozenSet[str] = frozenset(
            anc for anc in all_ancestors
            if anc in progress_map and progress_map[anc].weakness_score <= self.node_pass_threshold
        )

        # Hàng đợi ưu tiên heapq lưu: (f_score, tie_breaker, current_state, path_action_nodes)
        tie_breaker = 0
        h_start = self._heuristic(initial_mastered, unmastered_ancestors, graph, progress_map)
        open_set: List[Tuple[float, int, FrozenSet[str], List[str], float]] = [
            (h_start, tie_breaker, initial_mastered, [], 0.0)
        ]

        # Lưu chi phí g_score nhỏ nhất đã biết tới mỗi trạng thái
        g_scores: Dict[FrozenSet[str], float] = {initial_mastered: 0.0}
        visited_states: Set[FrozenSet[str]] = set()

        optimal_path: List[str] = []

        while open_set:
            f, _, current_state, action_path, current_g = heapq.heappop(open_set)

            # Kiểm tra trạng thái đích: Toàn bộ tổ tiên đều đã được học
            if unmastered_ancestors.issubset(current_state):
                optimal_path = action_path
                break

            if current_state in visited_states:
                continue
            visited_states.add(current_state)

            # Xác định các hành động hợp lệ từ trạng thái hiện tại:
            # Chọn các nút trong unmastered_ancestors chưa có trong current_state
            # mà TẤT CẢ các nút tiên quyết trực tiếp của nó đã nằm trong current_state
            candidate_nodes = []
            for candidate in (unmastered_ancestors - current_state):
                cand_prereqs = set(graph.get_prerequisites(candidate))
                if cand_prereqs.issubset(current_state):
                    candidate_nodes.append(candidate)

            for next_node in candidate_nodes:
                next_state = current_state | frozenset([next_node])
                step_cost = self._calculate_step_cost(next_node, graph, progress_map)
                tentative_g = current_g + step_cost

                if tentative_g < g_scores.get(next_state, float("inf")):
                    g_scores[next_state] = tentative_g
                    h_score = self._heuristic(next_state, unmastered_ancestors, graph, progress_map)
                    f_score = tentative_g + h_score
                    tie_breaker += 1
                    heapq.heappush(
                        open_set,
                        (f_score, tie_breaker, next_state, action_path + [next_node], tentative_g),
                    )

        # Nếu vì lý do nào đó A* không tìm thấy (đồ thị thưa), dùng Topological Sort làm bảo hiểm
        if not optimal_path and unmastered_ancestors:
            optimal_path = graph.topological_sort(unmastered_ancestors)

        # Lộ trình hoàn chỉnh kết thúc tại target_node
        final_ordered_nodes = optimal_path + [target_id]
        focus_node_id = final_ordered_nodes[0]
        focus_node = graph.get_node(focus_node_id)

        decision_msg = (
            f"Hệ thống phát hiện bạn đang có lỗ hổng kiến thức tại [{focus_node.node_name}] "
            f"(Điểm yếu: {progress_map.get(focus_node_id, UserProgress(0, focus_node_id, 5.0)).weakness_score:.2f} > {self.node_pass_threshold}). "
            f"Thuật toán A* đã tự động thiết lập lộ trình ôn tập: {' ➔ '.join(final_ordered_nodes)}."
        )

        return LearningPathResult(
            target_node_id=target_id,
            focus_node_id=focus_node_id,
            ordered_node_ids=final_ordered_nodes,
            total_cost=round(total_direct_cost, 2),
            algorithm_used="ASTAR",
            is_target_unlocked=False,
            decision_message=decision_msg,
        )


class GreedyThresholdRoutingStrategy(RoutingStrategy):
    """
    Chiến lược điều hướng Tham lam cục bộ (Greedy Strategy - Baseline).
    Tại mỗi bước, thuật toán chỉ quan tâm chọn nút có điểm yếu cao nhất (weakness_score lớn nhất)
    trong số các nút khả dụng trước mắt mà không tính toán Heuristic hay tổng chi phí toàn cục.
    Dùng để đối chuẩn và so sánh hiệu quả với thuật toán A* Search (REQ-13).
    """

    def __init__(self, config: Optional[RoutingConfig] = None):
        self.config: RoutingConfig = config or settings.routing
        self.node_pass_threshold: float = self.config.node_pass_threshold
        self.prereq_cost_threshold: float = self.config.prereq_cost_threshold

    def compute_path(
        self,
        graph: KnowledgeGraph,
        progress_map: Dict[str, UserProgress],
        target_node_id: str,
    ) -> LearningPathResult:
        target_id = target_node_id.strip().upper()
        target_node = graph.get_node(target_id)

        direct_prereqs = graph.get_prerequisites(target_id)
        all_ancestors = graph.get_all_ancestors(target_id)

        total_direct_cost = sum(
            progress_map[p].weakness_score for p in direct_prereqs if p in progress_map
        )

        unmastered_ancestors = {
            anc for anc in all_ancestors
            if anc not in progress_map or progress_map[anc].weakness_score > self.node_pass_threshold
        }

        # Nếu đã đạt chuẩn
        if not unmastered_ancestors and total_direct_cost <= self.prereq_cost_threshold:
            return LearningPathResult(
                target_node_id=target_id,
                focus_node_id=target_id,
                ordered_node_ids=[target_id],
                total_cost=round(total_direct_cost, 2),
                algorithm_used="GREEDY",
                is_target_unlocked=True,
                decision_message=f"Đạt điều kiện mở khóa chủ đề [{target_node.node_name}] (Greedy).",
            )

        # Lựa chọn tham lam: Tìm các nút khả dụng (đã thỏa mãn tiên quyết)
        # và luôn bốc nút có weakness_score cao nhất
        current_mastered: Set[str] = {
            anc for anc in all_ancestors
            if anc in progress_map and progress_map[anc].weakness_score <= self.node_pass_threshold
        }
        remaining_unmastered = set(unmastered_ancestors)
        greedy_path: List[str] = []

        while remaining_unmastered:
            available_candidates = [
                node for node in remaining_unmastered
                if set(graph.get_prerequisites(node)).issubset(current_mastered)
            ]

            if not available_candidates:
                # Nếu bế tắc (fallback tô-pô)
                fallback_sort = graph.topological_sort(remaining_unmastered)
                greedy_path.extend(fallback_sort)
                break

            # Tham lam cục bộ: Chọn nút có điểm yếu cao nhất trước
            available_candidates.sort(
                key=lambda n: progress_map.get(n, UserProgress(0, n, 5.0)).weakness_score,
                reverse=True,
            )
            best_local_choice = available_candidates[0]
            greedy_path.append(best_local_choice)
            current_mastered.add(best_local_choice)
            remaining_unmastered.remove(best_local_choice)

        final_ordered_nodes = greedy_path + [target_id]
        focus_node_id = final_ordered_nodes[0]
        focus_node = graph.get_node(focus_node_id)

        return LearningPathResult(
            target_node_id=target_id,
            focus_node_id=focus_node_id,
            ordered_node_ids=final_ordered_nodes,
            total_cost=round(total_direct_cost, 2),
            algorithm_used="GREEDY",
            is_target_unlocked=False,
            decision_message=(
                f"Đã chuyển hướng học sinh về [{focus_node.node_name}] theo chiến lược Greedy (Điểm yếu cục bộ cao nhất)."
            ),
        )

