"""
Unit Test cho KnowledgeGraph và KnowledgeNode (UT-01).
Kiểm tra cấu trúc DAG 8 nút 3 cấp độ, quan hệ tiên quyết, sắp xếp Tô-pô và phát hiện chu trình.
"""

from models.graph_models import KnowledgeGraph, KnowledgeNode
from utils.exceptions import EntityNotFoundError, GraphCycleError, ValidationError


def test_knowledge_node_validation():
    # Nút hợp lệ
    node = KnowledgeNode("N1", "To Be", level_tier=1, pass_threshold=3.5)
    assert node.validate() is True

    # Nút thiếu tên
    try:
        invalid_node = KnowledgeNode("N1", "", level_tier=1)
        invalid_node.validate()
        assert False, "Should have raised ValidationError for empty node_name"
    except ValidationError:
        pass


def test_default_8_node_graph_structure():
    graph = KnowledgeGraph.create_default_8_node_graph()
    nodes = graph.get_all_nodes()
    assert len(nodes) == 8

    # Kiểm tra các nút cấp 1 (Gốc) không có tiên quyết
    assert len(graph.get_prerequisites("N1")) == 0
    assert len(graph.get_prerequisites("N2")) == 0
    assert len(graph.get_prerequisites("N3")) == 0

    # Kiểm tra tiên quyết trực tiếp của N4: N1 và N2
    assert sorted(graph.get_prerequisites("N4")) == ["N1", "N2"]

    # Kiểm tra tiên quyết trực tiếp của N8: N1, N3, N4
    assert sorted(graph.get_prerequisites("N8")) == ["N1", "N3", "N4"]


def test_all_ancestors_traversal():
    graph = KnowledgeGraph.create_default_8_node_graph()

    # N8 cần N1, N3, N4; N4 cần N1, N2 -> Tổ tiên gồm {N1, N2, N3, N4}
    ancestors_n8 = graph.get_all_ancestors("N8")
    assert ancestors_n8 == {"N1", "N2", "N3", "N4"}

    # N7 cần N2, N3 -> Tổ tiên gồm {N2, N3}
    ancestors_n7 = graph.get_all_ancestors("N7")
    assert ancestors_n7 == {"N2", "N3"}

    # N1 là gốc -> không có tổ tiên
    assert len(graph.get_all_ancestors("N1")) == 0


def test_topological_sort_kahn():
    graph = KnowledgeGraph.create_default_8_node_graph()
    order = graph.topological_sort()
    assert len(order) == 8

    # Đảm bảo các nút tiên quyết luôn đứng trước nút con
    assert order.index("N1") < order.index("N4")
    assert order.index("N2") < order.index("N4")
    assert order.index("N4") < order.index("N8")
    assert order.index("N3") < order.index("N8")


def test_cycle_detection():
    graph = KnowledgeGraph()
    graph.add_node(KnowledgeNode("A", "Node A", 1))
    graph.add_node(KnowledgeNode("B", "Node B", 1, prerequisite_ids=["A"]))
    # Tạo vòng lặp chu trình: A -> B -> A
    graph.add_prerequisite("A", "B")

    try:
        graph.validate_dag()
        assert False, "Should have raised GraphCycleError"
    except GraphCycleError:
        pass

