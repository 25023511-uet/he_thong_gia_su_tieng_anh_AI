"""
Unit Test cho A* Search và NavigationService (UT-02, UT-03, UT-04, REQ-13).
Kiểm tra tính toán Cost, kiểm tra tiên quyết, chuyển hướng tối ưu A* và so sánh với Greedy.
"""

from models.graph_models import KnowledgeGraph
from models.progress import UserProgress
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from services.routing_strategies import AStarRoutingStrategy, GreedyThresholdRoutingStrategy


def test_astar_eligible_target_unlocked():
    """UT-02: Học sinh đã đạt toàn bộ tiên quyết -> Mở khóa trực tiếp"""
    graph = KnowledgeGraph.create_default_8_node_graph()
    astar = AStarRoutingStrategy()

    # Học sinh vững N1 (2.0), N2 (1.5), N3 (2.0), N4 (2.0) -> Cost của N8 = 2.0+2.0+2.0 = 6.0 <= 6.0
    progress_map = {
        "N1": UserProgress(1, "N1", weakness_score=2.0, is_unlocked=True),
        "N2": UserProgress(1, "N2", weakness_score=1.5, is_unlocked=True),
        "N3": UserProgress(1, "N3", weakness_score=2.0, is_unlocked=True),
        "N4": UserProgress(1, "N4", weakness_score=2.0, is_unlocked=True),
    }

    result = astar.compute_path(graph, progress_map, "N8")
    assert result.is_target_unlocked is True
    assert result.focus_node_id == "N8"
    assert result.ordered_node_ids == ["N8"]
    assert result.total_cost == 6.0


def test_astar_single_gap_redirection():
    """UT-03: Chọn N4 (cần N1, N2), N1 đạt (3.0), N2 bị hổng (8.0) -> Chặn và chuyển hướng N2"""
    graph = KnowledgeGraph.create_default_8_node_graph()
    astar = AStarRoutingStrategy()

    progress_map = {
        "N1": UserProgress(1, "N1", weakness_score=3.0, is_unlocked=True),
        "N2": UserProgress(1, "N2", weakness_score=8.0, is_unlocked=True),
    }

    result = astar.compute_path(graph, progress_map, "N4")
    assert result.is_target_unlocked is False
    assert result.focus_node_id == "N2"
    assert result.ordered_node_ids == ["N2", "N4"]


def test_astar_multi_tier_complex_gap():
    """UT-04: Chọn N8, hổng đa tầng: N2 (7.0, Tier 1) và N4 (6.5, Tier 2) -> A* sắp N2 -> N4 -> N8"""
    graph = KnowledgeGraph.create_default_8_node_graph()
    astar = AStarRoutingStrategy()

    progress_map = {
        "N1": UserProgress(1, "N1", weakness_score=2.0, is_unlocked=True),
        "N2": UserProgress(1, "N2", weakness_score=7.0, is_unlocked=True),
        "N3": UserProgress(1, "N3", weakness_score=2.0, is_unlocked=True),
        "N4": UserProgress(1, "N4", weakness_score=6.5, is_unlocked=False),
    }

    result = astar.compute_path(graph, progress_map, "N8")
    assert result.is_target_unlocked is False
    assert result.ordered_node_ids == ["N2", "N4", "N8"]
    assert result.focus_node_id == "N2"


def test_navigation_service_compare_strategies():
    """REQ-13: So sánh thực nghiệm A* Search vs Greedy Routing"""
    graph = KnowledgeGraph.create_default_8_node_graph()
    prog_svc = ProgressService(graph=graph)
    prog_svc.initialize_default_progress(user_id=1)
    prog_svc.update_weakness_score(user_id=1, node_id="N1", new_score=2.0)
    prog_svc.update_weakness_score(user_id=1, node_id="N2", new_score=8.0)

    nav_svc = NavigationService(graph=graph, progress_service=prog_svc)
    comp = nav_svc.compare_strategies(user_id=1, target_node_id="N8")

    assert "astar" in comp
    assert "greedy" in comp
    assert "analysis" in comp
    assert comp["astar"]["is_unlocked"] is False
    assert comp["astar"]["focus_node"] in ("N2", "N3")
    assert comp["analysis"]["is_astar_optimal"] is True

