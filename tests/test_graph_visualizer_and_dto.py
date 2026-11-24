"""
Unit tests cho GraphVisualizer (ui/graph_visualizer.py) và DashboardViewModel (models/dto.py).
Kiểm tra tính đúng đắn của mã Graphviz DOT, hệ thống màu sắc theo DESIGN.md và DTO.
"""

from unittest.mock import MagicMock, patch

from models.dto import DashboardViewModel
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPathResult
from models.progress import UserProgress
from ui.graph_visualizer import GraphVisualizer


def test_dashboard_view_model_creation():
    vm = DashboardViewModel(
        user_id=1,
        target_node_id="N8",
        focus_node_id="N2",
        average_mastery_pct=65,
        mastered_count=3,
        in_progress_count=2,
        locked_count=3,
        is_target_unlocked=False,
        decision_message="Cần củng cố N2 trước.",
    )
    assert vm.user_id == 1
    assert vm.target_node_id == "N8"
    assert vm.focus_node_id == "N2"
    assert vm.average_mastery_pct == 65
    data = vm.to_dict()
    assert data["user_id"] == 1
    assert data["is_target_unlocked"] is False
    assert data["mastered_count"] == 3


def test_graph_visualizer_dot_structure():
    graph = KnowledgeGraph.create_default_8_node_graph()

    # Tạo progress map giả lập
    progress_map = {
        "N1": UserProgress(user_id=1, node_id="N1", weakness_score=2.0, is_unlocked=True),   # Mastered (<= 3.5)
        "N2": UserProgress(user_id=1, node_id="N2", weakness_score=6.0, is_unlocked=True),   # Focus
        "N3": UserProgress(user_id=1, node_id="N3", weakness_score=4.5, is_unlocked=True),   # Review (> 3.5)
        "N4": UserProgress(user_id=1, node_id="N4", weakness_score=5.0, is_unlocked=False),  # Locked
        "N5": UserProgress(user_id=1, node_id="N5", weakness_score=5.0, is_unlocked=False),
        "N6": UserProgress(user_id=1, node_id="N6", weakness_score=5.0, is_unlocked=False),
        "N7": UserProgress(user_id=1, node_id="N7", weakness_score=5.0, is_unlocked=False),
        "N8": UserProgress(user_id=1, node_id="N8", weakness_score=5.0, is_unlocked=False),  # Target
    }

    learning_path = LearningPathResult(
        target_node_id="N8",
        focus_node_id="N2",
        ordered_node_ids=["N2", "N4", "N8"],
        total_cost=6.5,
        algorithm_used="ASTAR",
        is_target_unlocked=False,
    )

    dot = GraphVisualizer.build_graphviz_dot(
        graph=graph,
        progress_map=progress_map,
        learning_path=learning_path,
        target_node_id="N8",
        focus_node_id="N2",
    )

    # 1. Đảm bảo là directed graph hợp lệ
    assert "digraph PrepAI_Knowledge_Graph" in dot
    assert "rankdir=LR" in dot

    # 2. Đảm bảo chứa đủ 8 nút
    for i in range(1, 9):
        assert f"\"N{i}\"" in dot

    # 3. Nút N1 đã nắm vững -> fillcolor = #DCFCE7
    assert "#DCFCE7" in dot

    # 4. Nút N2 là focus hôm nay -> fillcolor = #FEF3C7
    assert "#FEF3C7" in dot

    # 5. Nút N3 cần củng cố -> fillcolor = #FFE4E6
    assert "#FFE4E6" in dot

    # 6. Nút N4 bị khóa -> fillcolor = #F1F5F9 và dashed
    assert "#F1F5F9" in dot
    assert "dashed" in dot

    # 7. Cạnh nằm trên lộ trình A* (N2 -> N4, N4 -> N8) được highlight màu #4F46E5
    assert "#4F46E5" in dot

    # 8. Chứa các subgraphs căn chỉnh cột theo 3 cấp độ
    assert "rank=same" in dot


def test_graph_visualizer_render_legend():
    # Kiểm tra hàm render_legend gọi streamlit markdown mà không lỗi
    with patch("streamlit.markdown") as mock_markdown:
        GraphVisualizer.render_legend()
        mock_markdown.assert_called_once()
        args, kwargs = mock_markdown.call_args
        html_content = args[0]
        assert "Đã nắm vững" in html_content
        assert "Bài học hôm nay" in html_content
        assert "Chưa mở khóa" in html_content
        assert "#2563EB" in html_content


def test_graph_visualizer_only_weak_nodes_filter():
    graph = KnowledgeGraph.create_default_8_node_graph()
    progress_map = {
        "N1": UserProgress(user_id=1, node_id="N1", weakness_score=2.0, is_unlocked=True),
        "N2": UserProgress(user_id=1, node_id="N2", weakness_score=6.5, is_unlocked=True),
        "N3": UserProgress(user_id=1, node_id="N3", weakness_score=5.5, is_unlocked=True),
        "N4": UserProgress(user_id=1, node_id="N4", weakness_score=5.0, is_unlocked=False),
    }

    dot = GraphVisualizer.build_graphviz_dot(
        graph=graph,
        progress_map=progress_map,
        target_node_id="N8",
        focus_node_id="N2",
        only_weak_nodes=True,
    )

    assert "Đã đạt / Chưa mở" in dot
    assert "dotted" in dot
    assert "#FEF3C7" in dot
    assert "#FFE4E6" in dot
