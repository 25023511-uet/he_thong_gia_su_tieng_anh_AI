"""
Graph Visualizer Module (PrepAI English)
Trực quan hóa Đồ thị tri thức (Knowledge Graph - DAG) bằng Graphviz DOT
kết hợp hệ thống Token thiết kế Semantic Color Palette theo chuẩn DESIGN.md & WCAG.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

import streamlit as st

from models.graph_models import KnowledgeGraph, KnowledgeNode
from models.learning_path import LearningPath, LearningPathResult
from models.progress import UserProgress


class GraphVisualizer:
    """
    Công cụ chuyển đổi cấu trúc Đồ thị tri thức (DAG) và Điểm yếu học viên
    thành mã Graphviz DOT để hiển thị trực quan trên Streamlit UI.
    """

    # Tên rút gọn thân thiện cho các chuyên đề ngữ pháp
    SHORT_NODE_NAMES: Dict[str, str] = {
        "N1": "To Be (am/is/are)",
        "N2": "Trợ động từ (Do/Does)",
        "N3": "Bất quy tắc (V3/V-ed)",
        "N4": "Hiện tại đơn",
        "N5": "Hiện tại tiếp diễn",
        "N6": "Quá khứ đơn",
        "N7": "Hiện tại hoàn thành",
        "N8": "Câu bị động (Passive)",
    }

    @classmethod
    def build_graphviz_dot(
        cls,
        graph: KnowledgeGraph,
        progress_map: Dict[str, UserProgress],
        learning_path: Optional[Any] = None,
        target_node_id: Optional[str] = None,
        focus_node_id: Optional[str] = None,
        only_weak_nodes: bool = False,
    ) -> str:
        """
        Sinh chuỗi mã Graphviz DOT biểu diễn đồ thị tri thức có hướng không chu trình.

        Quy ước hiển thị (Semantic Color Tokens theo DESIGN.md):
        - 🟢 Đã nắm vững (#DCFCE7 / #15803D): weakness_score <= 3.5 và is_unlocked == True
        - 🟡 Bài học hôm nay (#FEF3C7 / #B45309): node_id trùng focus_node_id
        - 🔴 Cần củng cố (#FFE4E6 / #BE123C): weakness_score > 3.5 và is_unlocked == True
        - ⚪ Chưa mở khóa (#F1F5F9 / #64748B): is_unlocked == False
        """
        # Xác định target và focus node
        effective_target = target_node_id
        effective_focus = focus_node_id

        if learning_path:
            effective_target = getattr(learning_path, "target_node_id", effective_target)
            effective_focus = getattr(learning_path, "focus_node_id", effective_focus)

        path_nodes: Set[str] = set()
        if learning_path and hasattr(learning_path, "ordered_node_ids"):
            path_nodes = set(learning_path.ordered_node_ids)

        all_nodes = graph.get_all_nodes()

        # Phân chia các nút theo 3 cấp độ (Tier) để sắp xếp cột
        tier1_nodes: List[str] = []
        tier2_nodes: List[str] = []
        tier3_nodes: List[str] = []

        dot_lines: List[str] = [
            "digraph PrepAI_Knowledge_Graph {",
            "    rankdir=LR;",
            "    bgcolor=\"transparent\";",
            "    nodesep=0.35;",
            "    ranksep=0.75;",
            "    splines=spline;",
            "    node [fontname=\"Plus Jakarta Sans, sans-serif\", fontsize=10, shape=box, style=\"filled,rounded\", margin=\"0.15,0.1\"];",
            "    edge [fontname=\"Plus Jakarta Sans, sans-serif\", fontsize=8, arrowsize=0.75, color=\"#CBD5E1\", penwidth=1.2];",
            "",
        ]

        # 1. Định nghĩa từng Node với màu sắc và nhãn thương mại
        for node_id, node in all_nodes.items():
            if node.level_tier == 1:
                tier1_nodes.append(node_id)
            elif node.level_tier == 2:
                tier2_nodes.append(node_id)
            else:
                tier3_nodes.append(node_id)

            prog = progress_map.get(node_id)
            weakness = prog.weakness_score if prog else 5.0
            is_unlocked = prog.is_unlocked if prog else (node.level_tier == 1)

            # Quy đổi weakness (0-10) sang Mastery % (100% - 0%)
            mastery_pct = int(round((10.0 - weakness) * 10))

            is_focus = (node_id == effective_focus)
            is_target = (node_id == effective_target)
            is_gap = is_unlocked and (weakness > 3.5)

            short_title = cls.SHORT_NODE_NAMES.get(node_id, node.node_name)
            target_badge = " [🎯 Mục tiêu]" if is_target else ""

            # Xác định Style và Color Token (làm mờ các nút không phải lỗ hổng khi lọc only_weak_nodes)
            if only_weak_nodes and not is_gap:
                fillcolor = "#F8FAFC"
                color = "#E2E8F0"
                fontcolor = "#94A3B8"
                penwidth = "0.9"
                style = "filled,rounded,dotted"
                sublabel = "⚪ Đã đạt / Chưa mở"
            elif is_focus:
                fillcolor = "#FEF3C7"
                color = "#B45309"
                fontcolor = "#92400E"
                penwidth = "2.8"
                style = "filled,rounded"
                sublabel = f"🟡 Bài học hôm nay ({mastery_pct}%)"
            elif not is_unlocked:
                fillcolor = "#F1F5F9"
                color = "#94A3B8"
                fontcolor = "#64748B"
                penwidth = "1.0"
                style = "filled,rounded,dashed"
                sublabel = "⚪ Chưa mở khóa"
            elif weakness <= 3.5:
                fillcolor = "#DCFCE7"
                color = "#15803D"
                fontcolor = "#14532D"
                penwidth = "1.6"
                style = "filled,rounded"
                sublabel = f"🟢 Đã vững ({mastery_pct}%)"
            else:
                fillcolor = "#FFE4E6"
                color = "#BE123C"
                fontcolor = "#881337"
                penwidth = "1.6"
                style = "filled,rounded"
                sublabel = f"🔴 Cần củng cố ({mastery_pct}%)"

            label_text = f"{node_id}: {short_title}{target_badge}\\n{sublabel}"

            node_stmt = (
                f"    \"{node_id}\" ["
                f"label=\"{label_text}\", "
                f"fillcolor=\"{fillcolor}\", "
                f"color=\"{color}\", "
                f"fontcolor=\"{fontcolor}\", "
                f"penwidth={penwidth}, "
                f"style=\"{style}\""
                f"];"
            )
            dot_lines.append(node_stmt)

        dot_lines.append("")

        # 2. Cố định hàng dọc cho từng Cấp độ (Rank Subgraphs)
        if tier1_nodes:
            t1_str = "; ".join(f'"{n}"' for n in sorted(tier1_nodes))
            dot_lines.append(f"    {{ rank=same; {t1_str}; }}")
        if tier2_nodes:
            t2_str = "; ".join(f'"{n}"' for n in sorted(tier2_nodes))
            dot_lines.append(f"    {{ rank=same; {t2_str}; }}")
        if tier3_nodes:
            t3_str = "; ".join(f'"{n}"' for n in sorted(tier3_nodes))
            dot_lines.append(f"    {{ rank=same; {t3_str}; }}")

        dot_lines.append("")

        # 3. Định nghĩa các cạnh quan hệ tiên quyết (Prerequisite Edges)
        for node_id, node in all_nodes.items():
            for prereq_id in node.prerequisite_ids:
                is_on_learning_path = (prereq_id in path_nodes and node_id in path_nodes)

                if is_on_learning_path:
                    # Highlight cạnh nằm trên lộ trình điều hướng A* (Màu xanh đơn sắc #2563EB)
                    edge_stmt = (
                        f"    \"{prereq_id}\" -> \"{node_id}\" ["
                        f"color=\"#2563EB\", "
                        f"penwidth=2.5, "
                        f"arrowsize=0.85, "
                        f"comment=\"#4F46E5\""
                        f"];"
                    )
                else:
                    edge_stmt = f"    \"{prereq_id}\" -> \"{node_id}\";"
                dot_lines.append(edge_stmt)

        dot_lines.append("}")
        return "\n".join(dot_lines)

    @classmethod
    def render_legend(cls) -> None:
        """Render bảng chú giải trạng thái màu sắc theo chuẩn DESIGN.md"""
        legend_html = """
        <div style="display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: center;
                    padding: 10px 16px; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; margin-top: 10px;">
            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; font-weight: 600; color: #15803D;">
                <span style="display: inline-block; width: 12px; height: 12px; background: #DCFCE7; border: 1.5px solid #15803D; border-radius: 3px;"></span>
                🟢 Đã nắm vững (≥ 65%)
            </div>
            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; font-weight: 600; color: #B45309;">
                <span style="display: inline-block; width: 12px; height: 12px; background: #FEF3C7; border: 2px solid #B45309; border-radius: 3px;"></span>
                🟡 Bài học hôm nay (Trọng tâm)
            </div>
            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; font-weight: 600; color: #BE123C;">
                <span style="display: inline-block; width: 12px; height: 12px; background: #FFE4E6; border: 1.5px solid #BE123C; border-radius: 3px;"></span>
                🔴 Cần củng cố (< 65%)
            </div>
            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; font-weight: 600; color: #64748B;">
                <span style="display: inline-block; width: 12px; height: 12px; background: #F1F5F9; border: 1px dashed #94A3B8; border-radius: 3px;"></span>
                ⚪ Chưa mở khóa
            </div>
            <div style="display: flex; align-items: center; gap: 6px; font-size: 0.8rem; font-weight: 600; color: #2563EB;">
                <span style="display: inline-block; width: 16px; height: 3px; background: #2563EB;"></span>
                🔵 Cạnh lộ trình A*
            </div>
        </div>
        """
        st.markdown(legend_html, unsafe_allow_html=True)
