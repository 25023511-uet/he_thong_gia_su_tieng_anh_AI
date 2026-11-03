"""
Dashboard View Module (PrepAI English)
Bảng điều khiển Tiến độ & Bản đồ Chuyên đề Ngữ pháp chuẩn Commercial EdTech SaaS
kết hợp trực quan hóa Đồ thị tri thức (Knowledge Graph DAG) bằng GraphVisualizer.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import streamlit as st

from models.dto import DashboardViewModel
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPath, LearningPathResult
from models.progress import UserProgress
from models.user import User
from services.navigation_service import NavigationService
from services.progress_service import ProgressService
from ui.graph_visualizer import GraphVisualizer
from ui.state_manager import SessionStateManager


class DashboardView:
    """
    Giao diện Bảng điều khiển học tập cá nhân hóa.
    Hiển thị Thẻ Gợi ý Lộ trình Thông minh và Bản đồ Chuyên đề Ngữ pháp 3 cấp độ.
    """

    # Danh mục 8 Chuyên đề chuẩn hóa theo Knowledge Graph
    TOPICS_CATALOG: Dict[str, Dict[str, Any]] = {
        "N1": {"name": "Động từ 'To Be' (am/is/are)", "tier": 1, "desc": "Cấu trúc am/is/are ở hiện tại và quá khứ"},
        "N2": {"name": "Trợ động từ (Do/Does/Did)", "tier": 1, "desc": "Cách dùng trợ động từ trong câu hỏi và phủ định"},
        "N3": {"name": "Động từ Bất quy tắc & Phân từ 2", "tier": 1, "desc": "Bảng động từ bất quy tắc và phân từ 2 (V3/V-ed)"},
        "N4": {"name": "Thì Hiện tại đơn (Present Simple)", "tier": 2, "desc": "Cấu trúc, dấu hiệu và cách dùng thì hiện tại đơn"},
        "N5": {"name": "Thì Hiện tại tiếp diễn", "tier": 2, "desc": "Cấu trúc S + be + V-ing diễn tả hành động đang diễn ra"},
        "N6": {"name": "Thì Quá khứ đơn (Past Simple)", "tier": 2, "desc": "Cấu trúc S + V2/V-ed với trợ động từ Did"},
        "N7": {"name": "Thì Hiện tại hoàn thành", "tier": 3, "desc": "Cấu trúc S + have/has + V3 diễn tả trải nghiệm"},
        "N8": {"name": "Câu bị động cơ bản (Passive Voice)", "tier": 3, "desc": "Cấu trúc S + be + V3 trong các thì ngữ pháp"},
    }

    def __init__(
        self,
        dashboard_controller: Optional[Any] = None,
        navigation_controller: Optional[Any] = None,
    ) -> None:
        self.dashboard_controller = dashboard_controller
        self.navigation_controller = navigation_controller

    def _resolve_dashboard_data(self, user_id: int) -> tuple[KnowledgeGraph, Dict[str, UserProgress], Any]:
        """
        Nạp dữ liệu bảng điều khiển từ DashboardController nếu có,
        hoặc fallback sang Services lõi của Module 1 (KnowledgeGraph, ProgressService, NavigationService).
        """
        # 1. Thử lấy từ DashboardController
        if self.dashboard_controller and hasattr(self.dashboard_controller, "get_dashboard_data"):
            try:
                res = self.dashboard_controller.get_dashboard_data(user_id)
                if res and res.success and res.data:
                    vm: DashboardViewModel = res.data
                    graph = vm.knowledge_graph or KnowledgeGraph.create_default_8_node_graph()
                    progress_map = vm.progress_map
                    learning_path = vm.learning_path
                    return graph, progress_map, learning_path
            except Exception:
                pass

        # 2. Fallback sử dụng trực tiếp Module 1 Services
        graph: KnowledgeGraph = st.session_state.get("cached_knowledge_graph")
        if not graph:
            graph = KnowledgeGraph.create_default_8_node_graph()
            st.session_state["cached_knowledge_graph"] = graph

        progress_service = ProgressService(graph=graph)
        progress_map = progress_service.get_user_progress_map(user_id)

        target_node_id = st.session_state.get("selected_target_node_id", "N8")
        learning_path = st.session_state.get("current_learning_path")

        if learning_path is None:
            try:
                nav_service = NavigationService(graph=graph, progress_service=progress_service)
                learning_path = nav_service.route_decision(user_id, target_node_id)
                st.session_state["current_learning_path"] = learning_path
            except Exception:
                learning_path = None

        return graph, progress_map, learning_path

    def render(self, user_id: int) -> None:
        """Render toàn bộ màn hình Dashboard học tập"""
        user: Optional[User] = SessionStateManager.get_current_user()
        if not user:
            st.warning("Vui lòng đăng nhập để xem lộ trình học tập.")
            return

        target_node_id = st.session_state.get("selected_target_node_id", user.target_node_id or "N8")
        target_info = self.TOPICS_CATALOG.get(target_node_id, self.TOPICS_CATALOG["N8"])

        # Lấy dữ liệu đồ thị, điểm yếu và lộ trình
        graph, progress_map, learning_path = self._resolve_dashboard_data(user_id)

        # Tính toán thống kê nhanh
        mastered_count = sum(1 for p in progress_map.values() if p.weakness_score <= 3.5 and p.is_unlocked)
        total_count = len(graph.get_all_nodes())
        avg_mastery = int(round(sum((10.0 - p.weakness_score) * 10 for p in progress_map.values()) / max(1, total_count)))

        # 1. Header khu vực làm việc & Thanh chỉ số nhanh
        col_header, col_stats = st.columns([2.5, 1.5])
        with col_header:
            st.markdown(
                f"""
                <div style="margin-bottom: 12px;">
                    <h1 style="margin: 0; font-size: 1.6rem; font-weight: 800; color: #0F172A;">
                        Lộ trình Chinh phục Ngữ pháp Tiếng Anh
                    </h1>
                    <p style="margin: 4px 0 0 0; color: #475569; font-size: 0.95rem;">
                        Hệ thống gia sư AI liên tục phân tích và thiết kế lộ trình ngắn nhất giúp bạn đạt mục tiêu.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_stats:
            st.markdown(
                f"""
                <div style="display: flex; gap: 12px; justify-content: flex-end; align-items: center; padding-top: 8px;">
                    <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 6px 14px; text-align: center;">
                        <div style="font-size: 0.75rem; color: #64748B; font-weight: 600;">ĐÃ VỮNG</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #15803D;">{mastered_count}/{total_count}</div>
                    </div>
                    <div style="background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 6px 14px; text-align: center;">
                        <div style="font-size: 0.75rem; color: #64748B; font-weight: 600;">ĐỘ VỮNG TB</div>
                        <div style="font-size: 1.15rem; font-weight: 800; color: #4F46E5;">{avg_mastery}%</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # 2. Thẻ Gợi ý Lộ trình Thông minh (Hero Recommendation Card theo DESIGN.md)
        self._render_hero_recommendation_card(user, target_node_id, target_info, learning_path)

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # 3. Khu vực Bản đồ Chuyên đề Ngữ pháp với 2 chế độ hiển thị
        st.markdown(
            """
            <h3 style="margin-bottom: 8px; font-size: 1.15rem; font-weight: 700; color: #0F172A;">
                🗺️ Bản đồ Chuyên đề Ngữ pháp
            </h3>
            """,
            unsafe_allow_html=True,
        )

        tab_graph, tab_cards = st.tabs(["🌐 Bản đồ Đồ thị Tri thức (DAG)", "📋 Danh sách Chuyên đề chi tiết"])

        with tab_graph:
            with st.container(border=True):
                focus_id = getattr(learning_path, "focus_node_id", None) or user.focus_node_id or "N2"
                dot_code = GraphVisualizer.build_graphviz_dot(
                    graph=graph,
                    progress_map=progress_map,
                    learning_path=learning_path,
                    target_node_id=target_node_id,
                    focus_node_id=focus_id,
                )
                st.graphviz_chart(dot_code, use_container_width=True)
                GraphVisualizer.render_legend()

        with tab_cards:
            col_tier1, col_tier2, col_tier3 = st.columns(3)

            with col_tier1:
                st.markdown(
                    """
                    <div style="font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                        Cấp độ 1 • Nền tảng cốt lõi
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                for nid in ["N1", "N2", "N3"]:
                    prog = progress_map.get(nid)
                    w = prog.weakness_score if prog else 5.0
                    u = prog.is_unlocked if prog else True
                    self._render_node_card(nid, user_id, weakness_score=w, is_unlocked=u)

            with col_tier2:
                st.markdown(
                    """
                    <div style="font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                        Cấp độ 2 • Ứng dụng & Phát triển
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                for nid in ["N4", "N5", "N6"]:
                    prog = progress_map.get(nid)
                    w = prog.weakness_score if prog else 5.0
                    u = prog.is_unlocked if prog else False
                    self._render_node_card(nid, user_id, weakness_score=w, is_unlocked=u)

            with col_tier3:
                st.markdown(
                    """
                    <div style="font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                        Cấp độ 3 • Tổng hợp Chuyên sâu
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                for nid in ["N7", "N8"]:
                    prog = progress_map.get(nid)
                    w = prog.weakness_score if prog else 5.0
                    u = prog.is_unlocked if prog else False
                    self._render_node_card(nid, user_id, weakness_score=w, is_unlocked=u)

    def _render_hero_recommendation_card(
        self,
        user: User,
        target_node_id: str,
        target_info: Dict[str, Any],
        learning_path: Optional[Any] = None,
    ) -> None:
        """Render thẻ gợi ý thông minh chuyển ngữ tự nhiên, không lộ thuật toán kỹ thuật"""
        path = learning_path or st.session_state.get("current_learning_path")
        focus_node_id = getattr(path, "focus_node_id", None) or user.focus_node_id or "N2"
        focus_info = self.TOPICS_CATALOG.get(focus_node_id, self.TOPICS_CATALOG["N2"])

        is_unlocked = getattr(path, "is_target_unlocked", False)

        with st.container(border=True):
            if not is_unlocked:
                st.markdown(
                    f"""
                    <div style="display: flex; flex-direction: column; gap: 8px;">
                        <div style="font-size: 1.15rem; font-weight: 700; color: #0F172A;">
                            👋 Chào {user.full_name}, hãy hoàn thành bài học nền tảng để mở khóa chuyên đề <strong>{target_info['name']}</strong> nhé!
                        </div>
                        <div style="font-size: 0.95rem; color: #475569; line-height: 1.6;">
                            Để nắm chắc <strong>{target_info['name']}</strong>, hệ thống gợi ý bạn củng cố nhanh phần 
                            <strong>{focus_info['name']}</strong> trước (chỉ 5 câu hỏi ngắn • ~3 phút).
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                col_btn, _ = st.columns([1.5, 2.5])
                with col_btn:
                    if st.button(
                        f"▶️ Bắt đầu luyện tập: {focus_info['name']}",
                        type="primary",
                        use_container_width=True,
                        key="btn_hero_start_practice",
                    ):
                        self.on_start_remedial_practice(user.user_id or 1, focus_node_id)
            else:
                st.markdown(
                    f"""
                    <div style="display: flex; flex-direction: column; gap: 8px;">
                        <div style="font-size: 1.15rem; font-weight: 700; color: #15803D;">
                            🎉 Bạn đã đủ nền tảng để chinh phục chuyên đề <strong>{target_info['name']}</strong>!
                        </div>
                        <div style="font-size: 0.95rem; color: #475569; line-height: 1.6;">
                            Tất cả kiến thức tiên quyết đã đạt chuẩn độ vững. Hãy bắt đầu bài học chuyên sâu ngay bây giờ.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                col_btn, _ = st.columns([1.5, 2.5])
                with col_btn:
                    if st.button(
                        f"▶️ Vào học ngay: {target_info['name']}",
                        type="primary",
                        use_container_width=True,
                        key="btn_hero_start_target",
                    ):
                        self.on_start_remedial_practice(user.user_id or 1, target_node_id)

    def _render_node_card(self, node_id: str, user_id: int, weakness_score: float, is_unlocked: bool) -> None:
        """Render thẻ chuyên đề đơn lẻ với huy hiệu thương mại và nút chọn mục tiêu"""
        node_info = self.TOPICS_CATALOG.get(node_id, {})
        current_target = st.session_state.get("selected_target_node_id", "N8")
        current_focus = getattr(SessionStateManager.get_current_user(), "focus_node_id", "N2") or "N2"

        learning_path = st.session_state.get("current_learning_path")
        if learning_path and hasattr(learning_path, "focus_node_id"):
            current_focus = learning_path.focus_node_id

        is_focus = (node_id == current_focus)
        is_target = (node_id == current_target)

        mastery_pct = SessionStateManager.weakness_to_mastery_pct(weakness_score)
        label, badge_class = SessionStateManager.get_skill_status_label(
            weakness_score=weakness_score,
            is_unlocked=is_unlocked,
            is_focus=is_focus,
        )

        with st.container(border=True):
            col_title, col_badge = st.columns([2, 1.4])
            with col_title:
                st.markdown(
                    f"""
                    <div style="font-weight: 700; font-size: 0.95rem; color: #0F172A;">
                        {node_id}. {node_info.get('name', '')}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with col_badge:
                st.markdown(
                    f"""
                    <div style="text-align: right;">
                        <span class="skill-badge {badge_class}">
                            {label}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown(
                f"""
                <div style="font-size: 0.8rem; color: #64748B; margin: 6px 0 10px 0;">
                    {node_info.get('desc', '')}
                </div>
                <div style="font-size: 0.75rem; color: #334155; margin-bottom: 10px; display: flex; justify-content: space-between;">
                    <span>Độ vững kiến thức:</span>
                    <strong class="tabular-nums" style="color: {'#15803D' if mastery_pct >= 65 else '#B45309'};">{mastery_pct}%</strong>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if not is_target:
                    if st.button("🎯 Chọn đích", key=f"btn_target_{node_id}", use_container_width=True):
                        self.on_select_topic(user_id, node_id)
                else:
                    st.button("🎯 Đang chọn", key=f"btn_target_{node_id}_active", disabled=True, use_container_width=True)

            with col_btn2:
                if is_unlocked or is_focus:
                    if st.button("✍️ Ôn tập", key=f"btn_quiz_{node_id}", use_container_width=True):
                        self.on_start_remedial_practice(user_id, node_id)
                else:
                    st.button("🔒 Đang khóa", key=f"btn_locked_{node_id}", disabled=True, use_container_width=True)

    def on_select_topic(self, user_id: int, target_node_id: str) -> None:
        """Xử lý sự kiện khi học sinh thay đổi chuyên đề mục tiêu muốn chinh phục"""
        st.session_state["selected_target_node_id"] = target_node_id
        user = SessionStateManager.get_current_user()
        if user:
            user.target_node_id = target_node_id

        # 1. Thử gọi NavigationController
        if self.navigation_controller and hasattr(self.navigation_controller, "select_target_topic"):
            try:
                res = self.navigation_controller.select_target_topic(user_id=user_id, target_node_id=target_node_id)
                if res.success and res.data:
                    st.session_state["current_learning_path"] = res.data
                    if user:
                        user.focus_node_id = res.data.focus_node_id
                    st.rerun()
                    return
            except Exception as e:
                st.error(f"Lỗi cập nhật lộ trình: {e}")

        # 2. Fallback trực tiếp gọi NavigationService tính toán lộ trình A*
        try:
            graph = st.session_state.get("cached_knowledge_graph") or KnowledgeGraph.create_default_8_node_graph()
            progress_service = ProgressService(graph=graph)
            nav_service = NavigationService(graph=graph, progress_service=progress_service)
            new_path = nav_service.route_decision(user_id, target_node_id)
            st.session_state["current_learning_path"] = new_path
            if user:
                user.focus_node_id = new_path.focus_node_id
        except Exception:
            pass

        st.rerun()

    def on_start_remedial_practice(self, user_id: int, focus_node_id: str) -> None:
        """Chuyển sang phòng luyện tập theo chuyên đề được chỉ định"""
        SessionStateManager.reset_quiz_session_state()
        st.session_state["current_quiz_topic"] = focus_node_id
        SessionStateManager.navigate_to("QUIZ")
        st.rerun()
