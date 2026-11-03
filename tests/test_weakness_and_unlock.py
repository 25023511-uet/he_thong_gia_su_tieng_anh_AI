"""
Unit Test cho UserProgress và ProgressService (UT-03, UT-05).
Kiểm tra biến thiên điểm yếu, mã màu trực quan UI và mở khóa lan truyền theo đồ thị.
"""

from models.graph_models import KnowledgeGraph
from models.progress import UserProgress
from services.progress_service import ProgressService


def test_user_progress_color_codes():
    # Điểm yếu 2.0 <= 3.5 -> Xanh lá
    p_green = UserProgress(1, "N1", weakness_score=2.0, is_unlocked=True)
    assert p_green.get_ui_color_code() == "#21C354"

    # Điểm yếu 7.5 > 3.5 -> Đỏ
    p_red = UserProgress(1, "N2", weakness_score=7.5, is_unlocked=True)
    assert p_red.get_ui_color_code() == "#FF4B4B"

    # Nút đang bị khóa -> Xám
    p_gray = UserProgress(1, "N8", weakness_score=5.0, is_unlocked=False)
    assert p_gray.get_ui_color_code() == "#808495"

    # Nút trọng tâm focus_node -> Vàng cam
    assert p_red.get_ui_color_code(is_focus=True) == "#FACA2B"


def test_propagation_unlocking():
    """Kiểm tra mở khóa lan truyền: N4 cần N1 và N2. Khi N1, N2 đạt -> N4 tự động mở khóa"""
    graph = KnowledgeGraph.create_default_8_node_graph()
    prog_svc = ProgressService(graph=graph)

    # Ban đầu N4 bị khóa
    prog_map = prog_svc.initialize_default_progress(user_id=1)
    assert prog_map["N4"].is_unlocked is False

    # Học sinh hạ điểm yếu N1 xuống 2.5 và N2 xuống 3.0
    prog_svc.update_weakness_score(user_id=1, node_id="N1", new_score=2.5)
    prog_svc.update_weakness_score(user_id=1, node_id="N2", new_score=3.0)

    # Kích hoạt mở khóa lan truyền
    newly_unlocked = prog_svc.evaluate_and_unlock_nodes(user_id=1)
    assert "N4" in newly_unlocked
    assert prog_svc.get_user_progress_map(user_id=1)["N4"].is_unlocked is True

