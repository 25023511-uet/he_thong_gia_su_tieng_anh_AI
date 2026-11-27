"""
Knowledge Graph Domain Models Module
Biểu diễn Đồ thị tri thức ngữ pháp tiếng Anh (Knowledge Graph - DAG 8 nút 3 cấp độ):
1. KnowledgeNode: Thực thể Nút kiến thức
2. KnowledgeGraph: Cấu trúc dữ liệu Đồ thị có hướng không chu trình (DAG)
   hỗ trợ truy vết tổ tiên (ancestors), sắp xếp tô-pô (topological sort), và phát hiện chu trình.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from models.base import BaseEntity
from utils.exceptions import EntityNotFoundError, GraphCycleError, ValidationError


class KnowledgeNode(BaseEntity):
    """
    Thực thể Nút kiến thức tiếng Anh trên Đồ thị tri thức.
    """

    def __init__(
        self,
        node_id: str,
        node_name: str,
        level_tier: int = 1,
        description: str = "",
        pass_threshold: float = 3.50,
        prerequisite_ids: Optional[List[str]] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.node_id: str = node_id.strip().upper()
        self.node_name: str = node_name.strip()
        self.level_tier: int = level_tier
        self.description: str = description.strip()
        self.pass_threshold: float = pass_threshold
        self.prerequisite_ids: List[str] = (
            [p.strip().upper() for p in prerequisite_ids] if prerequisite_ids else []
        )

    def validate(self) -> bool:
        if not self.node_id:
            raise ValidationError("Mã nút node_id không được để trống.", field_name="node_id")
        if not self.node_name:
            raise ValidationError("Tên chủ đề node_name không được để trống.", field_name="node_name")
        if self.level_tier not in (1, 2, 3):
            raise ValidationError(
                f"Cấp độ level_tier phải là 1, 2 hoặc 3 (nhận được: {self.level_tier})",
                field_name="level_tier",
            )
        if not (0.0 <= self.pass_threshold <= 10.0):
            raise ValidationError(
                f"Ngưỡng đạt pass_threshold phải trong [0.0, 10.0] (nhận được: {self.pass_threshold})",
                field_name="pass_threshold",
            )
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "node_name": self.node_name,
            "level_tier": self.level_tier,
            "description": self.description,
            "pass_threshold": self.pass_threshold,
            "prerequisite_ids": self.prerequisite_ids,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class KnowledgeGraph:
    """
    Cấu trúc dữ liệu Đồ thị tri thức có hướng không chu trình (Directed Acyclic Graph - DAG).
    Cung cấp các thuật toán cốt lõi cho Module 1:
    - Tìm nút tiên quyết trực tiếp và bắc cầu (get_prerequisites, get_all_ancestors)
    - Sắp xếp tô-pô (topological_sort theo thuật toán Kahn)
    - Kiểm tra tính hợp lệ và phát hiện chu trình (validate_dag)
    """

    def __init__(self):
        self._nodes: Dict[str, KnowledgeNode] = {}
        # Danh sách kề xuôi: prereq_id -> [các nút con phụ thuộc]
        self._adj_list: Dict[str, List[str]] = {}
        # Danh sách kề ngược: node_id -> [các nút cha tiên quyết trực tiếp]
        self._prereq_map: Dict[str, List[str]] = {}

    def add_node(self, node: KnowledgeNode) -> None:
        """Thêm một nút kiến thức vào đồ thị"""
        node.validate()
        n_id = node.node_id
        self._nodes[n_id] = node
        self._adj_list.setdefault(n_id, [])
        self._prereq_map.setdefault(n_id, [])

        # Thêm các cạnh tiên quyết nếu có sẵn trong node
        for prereq_id in node.prerequisite_ids:
            self.add_prerequisite(n_id, prereq_id)

    def add_prerequisite(self, node_id: str, prereq_id: str) -> None:
        """
        Thêm quan hệ tiên quyết: prereq_id -> node_id
        (Muốn học node_id thì phải học qua prereq_id trước)
        """
        n_id = node_id.strip().upper()
        p_id = prereq_id.strip().upper()

        if n_id == p_id:
            raise GraphCycleError([n_id, p_id])

        self._adj_list.setdefault(p_id, [])
        self._prereq_map.setdefault(n_id, [])

        if n_id not in self._adj_list[p_id]:
            self._adj_list[p_id].append(n_id)

        if p_id not in self._prereq_map[n_id]:
            self._prereq_map[n_id].append(p_id)

        if n_id in self._nodes and p_id not in self._nodes[n_id].prerequisite_ids:
            self._nodes[n_id].prerequisite_ids.append(p_id)

    def get_node(self, node_id: str) -> KnowledgeNode:
        """Lấy thông tin của một nút kiến thức"""
        n_id = node_id.strip().upper()
        if n_id not in self._nodes:
            raise EntityNotFoundError("KnowledgeNode", n_id)
        return self._nodes[n_id]

    def get_all_nodes(self) -> Dict[str, KnowledgeNode]:
        """Lấy toàn bộ danh sách nút trong đồ thị"""
        return dict(self._nodes)

    def get_prerequisites(self, node_id: str) -> List[str]:
        """
        Lấy danh sách các nút tiên quyết trực tiếp của node_id.
        VD: get_prerequisites('N8') -> ['N1', 'N3', 'N4']
        """
        n_id = node_id.strip().upper()
        if n_id not in self._nodes:
            raise EntityNotFoundError("KnowledgeNode", n_id)
        return list(self._prereq_map.get(n_id, []))

    def get_dependents(self, node_id: str) -> List[str]:
        """Lấy danh sách các nút phụ thuộc trực tiếp vào node_id"""
        n_id = node_id.strip().upper()
        if n_id not in self._nodes:
            raise EntityNotFoundError("KnowledgeNode", n_id)
        return list(self._adj_list.get(n_id, []))

    def get_all_ancestors(self, node_id: str) -> Set[str]:
        """
        Truy vết toàn bộ các nút tổ tiên (tiên quyết trực tiếp + bắc cầu) bằng BFS ngược.
        VD: N8 cần N1, N3, N4; N4 cần N1, N2 -> get_all_ancestors('N8') = {'N1', 'N2', 'N3', 'N4'}
        """
        n_id = node_id.strip().upper()
        if n_id not in self._nodes:
            raise EntityNotFoundError("KnowledgeNode", n_id)

        ancestors: Set[str] = set()
        queue: deque[str] = deque(self._prereq_map.get(n_id, []))

        while queue:
            curr = queue.popleft()
            if curr not in ancestors:
                ancestors.add(curr)
                for parent in self._prereq_map.get(curr, []):
                    if parent not in ancestors:
                        queue.append(parent)

        return ancestors

    def topological_sort(self, subset_nodes: Optional[Set[str]] = None) -> List[str]:
        """
        Sắp xếp Tô-pô các nút theo đúng thứ tự tiên quyết từ cấp thấp lên cấp cao.
        Sử dụng thuật toán Kahn.
        Nếu subset_nodes được truyền vào, chỉ sắp xếp trên tập nút con đó.
        """
        target_nodes = set(self._nodes.keys()) if subset_nodes is None else set(subset_nodes)

        # Tính bán bậc vào (in-degree) chỉ xét các cạnh trong target_nodes
        in_degree: Dict[str, int] = {node: 0 for node in target_nodes}
        for u in target_nodes:
            for v in self._adj_list.get(u, []):
                if v in target_nodes:
                    in_degree[v] += 1

        # Hàng đợi chứa các nút có in-degree = 0 (không cần tiên quyết nào trong tập xét)
        # Sắp xếp theo level_tier tăng dần để đảm bảo tính ổn định
        zero_in_degree = [node for node, deg in in_degree.items() if deg == 0]
        zero_in_degree.sort(key=lambda n: (self._nodes[n].level_tier, n))
        queue = deque(zero_in_degree)

        sorted_result: List[str] = []

        while queue:
            curr = queue.popleft()
            sorted_result.append(curr)

            # Cập nhật bậc vào cho các nút con
            next_nodes = []
            for neighbor in self._adj_list.get(curr, []):
                if neighbor in target_nodes:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        next_nodes.append(neighbor)

            # Sắp xếp các nút con vừa đạt bậc 0 theo level_tier
            next_nodes.sort(key=lambda n: (self._nodes[n].level_tier, n))
            for n in next_nodes:
                queue.append(n)

        if len(sorted_result) != len(target_nodes):
            # Phát hiện chu trình nếu không duyệt hết tất cả các nút
            remaining = target_nodes - set(sorted_result)
            raise GraphCycleError(list(remaining))

        return sorted_result

    def validate_dag(self) -> bool:
        """
        Kiểm tra tính toàn vẹn của đồ thị:
        1. Không chứa chu trình (Cycle Detection bằng thuật toán Tô-pô)
        2. Mọi quan hệ tiên quyết đều tham chiếu tới nút có thực
        Ném ngoại lệ GraphCycleError nếu phát hiện vòng lặp vô hạn.
        """
        # Kiểm tra tính toàn vẹn khóa ngoại
        for node_id, prereqs in self._prereq_map.items():
            for p in prereqs:
                if p not in self._nodes:
                    raise ValidationError(
                        f"Nút tiên quyết [{p}] của nút [{node_id}] không tồn tại trong đồ thị.",
                        field_name="prerequisite_ids",
                    )

        # Chạy thuật toán Kahn trên toàn bộ đồ thị
        self.topological_sort()
        return True

    @classmethod
    def create_default_8_node_graph(cls) -> KnowledgeGraph:
        """
        Factory Method: Khởi tạo Đồ thị tri thức 8 nút chuẩn theo đặc tả bài tập lớn:
        - Cấp 1 (Gốc): N1 (To Be), N2 (Trợ động từ), N3 (Bất quy tắc V3)
        - Cấp 2 (Ứng dụng): N4 (Hiện tại đơn), N5 (Hiện tại tiếp diễn), N6 (Quá khứ đơn)
        - Cấp 3 (Phức hợp): N7 (Hiện tại hoàn thành), N8 (Câu bị động)
        """
        graph = cls()

        nodes = [
            KnowledgeNode("N1", "Động từ 'To Be' (am/is/are/was/were)", 1, "Cách chia và sử dụng To Be"),
            KnowledgeNode("N2", "Trợ động từ (Do/Does/Did)", 1, "Cách dùng trợ động từ trong câu hỏi và phủ định"),
            KnowledgeNode("N3", "Động từ Bất quy tắc & Phân từ 2 (V3/V-ed)", 1, "Bảng động từ bất quy tắc và phân từ 2"),
            KnowledgeNode("N4", "Thì Hiện tại đơn (Present Simple)", 2, "Cấu trúc, dấu hiệu và cách dùng", prerequisite_ids=["N1", "N2"]),
            KnowledgeNode("N5", "Thì Hiện tại tiếp diễn (Present Continuous)", 2, "Cấu trúc S + be + V-ing", prerequisite_ids=["N1"]),
            KnowledgeNode("N6", "Thì Quá khứ đơn (Past Simple)", 2, "Cấu trúc S + V2/V-ed với Did", prerequisite_ids=["N1", "N2"]),
            KnowledgeNode("N7", "Thì Hiện tại hoàn thành (Present Perfect)", 3, "Cấu trúc S + have/has + V3", prerequisite_ids=["N2", "N3"]),
            KnowledgeNode("N8", "Câu bị động cơ bản (Passive Voice)", 3, "Cấu trúc S + be + V3", prerequisite_ids=["N1", "N3", "N4"]),
        ]

        for node in nodes:
            graph.add_node(node)

        # Kiểm tra tính toàn vẹn ngay sau khi nạp
        graph.validate_dag()
        return graph

    @classmethod
    def from_repository(cls, kg_repo: Any) -> KnowledgeGraph:
        """
        Khởi tạo KnowledgeGraph từ CSDL thông qua KnowledgeNodeRepository.
        Nếu repository trống hoặc lỗi kết nối, tự động fallback về đồ thị mặc định 8 nút.
        """
        if kg_repo is None or not hasattr(kg_repo, "get_all_nodes"):
            return cls.create_default_8_node_graph()

        try:
            node_rows = kg_repo.get_all_nodes() or []
            if not node_rows:
                return cls.create_default_8_node_graph()

            edges: List[Dict[str, Any]] = []
            if hasattr(kg_repo, "get_all_prerequisite_edges"):
                edges = kg_repo.get_all_prerequisite_edges() or []

            prereqs_map: Dict[str, List[str]] = {}
            for edge in edges:
                nid = str(edge.get("node_id", "")).strip().upper()
                pid = str(edge.get("prereq_node_id", "")).strip().upper()
                if nid and pid:
                    prereqs_map.setdefault(nid, []).append(pid)

            graph = cls()
            for r in node_rows:
                nid = str(r.get("node_id", "")).strip().upper()
                if not nid:
                    continue
                node = KnowledgeNode(
                    node_id=nid,
                    node_name=str(r.get("node_name", nid)),
                    level_tier=int(r.get("level_tier", 1)),
                    description=str(r.get("description") or ""),
                    pass_threshold=float(r.get("pass_threshold", 3.50)),
                    prerequisite_ids=prereqs_map.get(nid, []),
                )
                graph.add_node(node)

            if not graph.get_all_nodes():
                return cls.create_default_8_node_graph()

            graph.validate_dag()
            return graph
        except Exception:
            return cls.create_default_8_node_graph()

