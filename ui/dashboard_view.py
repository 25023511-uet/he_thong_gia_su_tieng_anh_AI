"""
Dashboard View Module (PrepAI English)
Bảng điều khiển Tiến độ & Bản đồ Chuyên đề Ngữ pháp chuẩn Commercial EdTech SaaS
kết hợp trực quan hóa Đồ thị tri thức (Knowledge Graph DAG) bằng GraphVisualizer.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from models.dto import DashboardViewModel
from models.graph_models import KnowledgeGraph
from models.learning_path import LearningPath, LearningPathResult
from models.progress import UserProgress
from models.user import User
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

        # 2. Fallback thông qua DashboardController mặc định (không gọi trực tiếp Service từ View)
        try:
            from controllers.dashboard_controller import DashboardController

            fallback_ctrl = DashboardController()
            res = fallback_ctrl.get_dashboard_data(user_id)
            if res and res.success and res.data:
                vm = res.data
                graph = vm.knowledge_graph or KnowledgeGraph.create_default_8_node_graph()
                st.session_state["cached_knowledge_graph"] = graph
                if vm.learning_path is not None:
                    st.session_state["current_learning_path"] = vm.learning_path
                return graph, vm.progress_map, vm.learning_path
        except Exception:
            pass

        graph = st.session_state.get("cached_knowledge_graph") or KnowledgeGraph.create_default_8_node_graph()
        return graph, {}, st.session_state.get("current_learning_path")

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

        # 1. Header khu vực làm việc
        st.markdown(
            """
            <div style="margin-bottom: 16px;">
                <h1 style="margin: 0; font-size: 1.6rem; font-weight: 800; color: #0F172A;">
                    Tổng quan &amp; Lộ trình Chinh phục Tiếng Anh
                </h1>
                <p style="margin: 4px 0 0 0; color: #475569; font-size: 0.95rem;">
                    Hệ thống Gia sư AI thiết kế lộ trình Ngữ pháp tối ưu và hỗ trợ luyện 3 kỹ năng Speaking, Reading &amp; Listening chuẩn IELTS.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        focus_node_current = getattr(learning_path, "focus_node_id", None) or user.focus_node_id or "N2"
        if avg_mastery >= 75:
            mastery_status = "Nền tảng rất vững chắc"
            mastery_color = "#16A34A"
        elif avg_mastery >= 50:
            mastery_status = "Đang tiến bộ ổn định"
            mastery_color = "#2563EB"
        else:
            mastery_status = "Giai đoạn khởi đầu"
            mastery_color = "#D97706"

        # 4 Thẻ KPI hàng đầu chuẩn SaaS
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                f"""
                <div class="metric-box-blue">
                    <div class="metric-label-blue">Độ thành thạo trung bình</div>
                    <div class="metric-value-blue" style="color: #2563EB;">{avg_mastery}%</div>
                    <div style="font-size: 0.75rem; color: {mastery_color}; margin-top: 4px; font-weight: 600;">{mastery_status}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f"""
                <div class="metric-box-blue">
                    <div class="metric-label-blue">Chuyên đề đã vững</div>
                    <div class="metric-value-blue" style="color: #15803D;">{mastered_count} / {total_count}</div>
                    <div style="font-size: 0.75rem; color: #64748B; margin-top: 4px;">Điểm yếu ≤ 3.50</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                f"""
                <div class="metric-box-blue">
                    <div class="metric-label-blue">Trọng tâm cần bù đắp</div>
                    <div class="metric-value-blue" style="color: #D97706;">{focus_node_current}</div>
                    <div style="font-size: 0.75rem; color: #D97706; margin-top: 4px; font-weight: 600;">Cần củng cố trước</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c4:
            st.markdown(
                f"""
                <div class="metric-box-blue">
                    <div class="metric-label-blue">Chuyên đề mục tiêu</div>
                    <div class="metric-value-blue" style="color: #0284C7;">{target_node_id}</div>
                    <div style="font-size: 0.75rem; color: #64748B; margin-top: 4px;">Điểm neo đang hướng tới</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

        # 2. Thẻ Gợi ý Lộ trình Thông minh (Hero Recommendation Card theo DESIGN.md)
        self._render_hero_recommendation_card(
            user,
            target_node_id,
            target_info,
            learning_path,
            progress_map=progress_map,
        )

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # 3. Khu vực Tiến trình & Danh mục Chuyên đề (Đồng bộ 1:1 với ui_preview_demo.py, không có đồ thị ở tổng quan)
        st.markdown(
            "<div style='font-size: 1.05rem; font-weight: 700; margin-bottom: 8px;'>Tiến trình & Danh mục 8 Chuyên đề</div>",
            unsafe_allow_html=True,
        )

        try:
            import streamlit_antd_components as sac
        except ImportError:
            sac = None

        if sac:
            view_submode = sac.segmented(
                items=[
                    sac.SegmentedItem(label="Lộ trình thích ứng (Steps Timeline)", icon="signpost-2"),
                    sac.SegmentedItem(label="Bản đồ 8 Chuyên đề Phân cấp (Grid Cards)", icon="grid-3x3-gap"),
                ],
                align="start",
                size="md",
                color="#2563EB",
                key="dashboard_submode_segmented",
            )
        else:
            view_submode = st.radio(
                "Chế độ hiển thị:",
                ["Lộ trình thích ứng (Steps Timeline)", "Bản đồ 8 Chuyên đề Phân cấp (Grid Cards)"],
                horizontal=True,
                label_visibility="collapsed",
            )

        if not view_submode or "Steps Timeline" in view_submode:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="margin-bottom: 14px;">
                        <strong style="color: #0F172A; font-size: 0.95rem;">Các chặng dẫn đến mục tiêu:</strong>
                        <span style="font-size: 0.85rem; color: #64748B;"> — Sắp xếp theo thuật toán A* Search và cây phụ thuộc DAG</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                ordered_ids = list(getattr(learning_path, "ordered_node_ids", []) or [])
                if not ordered_ids:
                    ordered_ids = [focus_node_current] if focus_node_current == target_node_id else [focus_node_current, target_node_id]

                if sac:
                    step_items = []
                    focus_step_idx = 0
                    for idx, nid in enumerate(ordered_ids):
                        prog = progress_map.get(nid)
                        weakness_val = prog.weakness_score if prog else 5.0
                        unlocked_val = prog.is_unlocked if prog else (nid in ("N1", "N2", "N3"))
                        topic_name = self.TOPICS_CATALOG.get(nid, {}).get("name", nid)
                        short_topic = topic_name.split(" (")[0]
                        if nid == focus_node_current:
                            focus_step_idx = idx
                            step_items.append(
                                sac.StepsItem(
                                    title=f"{nid} • {short_topic}",
                                    subtitle=f"Điểm yếu: {weakness_val:.2f}",
                                    description="⚡ Trọng tâm cần củng cố",
                                    icon="lightning-charge-fill",
                                )
                            )
                        elif unlocked_val and weakness_val <= 3.5:
                            step_items.append(
                                sac.StepsItem(
                                    title=f"{nid} • {short_topic}",
                                    subtitle=f"Điểm yếu: {weakness_val:.2f}",
                                    description="Đã thành thạo (Mở khóa)",
                                    icon="check-circle-fill",
                                )
                            )
                        elif unlocked_val:
                            step_items.append(
                                sac.StepsItem(
                                    title=f"{nid} • {short_topic}",
                                    subtitle=f"Điểm yếu: {weakness_val:.2f}",
                                    description="Chặng kế tiếp cần đạt",
                                    icon="clock",
                                )
                            )
                        else:
                            step_items.append(
                                sac.StepsItem(
                                    title=f"{nid} • {short_topic}",
                                    subtitle="Đích đến" if nid == target_node_id else "Chưa mở khóa",
                                    description="Khóa (Cần vượt qua bước đệm)",
                                    icon="lock-fill",
                                )
                            )
                    sac.steps(
                        items=step_items,
                        index=focus_step_idx,
                        color="#2563EB",
                        direction="horizontal",
                    )
                else:
                    st.info(" ➔ ".join(ordered_ids))

        else:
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

        st.markdown("<div style='height: 22px;'></div>", unsafe_allow_html=True)
        self._render_ielts_quick_launch_section()

    @staticmethod
    def _render_ielts_quick_launch_section() -> None:
        """Khu vực tổng quan & lối tắt nhanh sang 3 phân hệ luyện kỹ năng Speaking, Reading & Listening."""
        st.markdown(
            "<div style='font-size: 1.05rem; font-weight: 700; color: #0F172A; margin-bottom: 10px;'>"
            "Tổng quan Luyện 3 Kỹ năng IELTS (Speaking • Reading • Listening)</div>",
            unsafe_allow_html=True,
        )

        # Tổng hợp trạng thái phiên học gần nhất cho từng kỹ năng IELTS
        speaking_summary = st.session_state.get("speaking_latest_summary") or {}
        last_ra = st.session_state.get("last_read_aloud_result")
        last_topic = st.session_state.get("last_topic_result")
        if speaking_summary and speaking_summary.get("total_sessions", 0) > 0:
            sp_badge = (
                f"✅ {speaking_summary.get('total_sessions', 0)} buổi • "
                f"TB Phát âm {speaking_summary.get('average_pronunciation_score', 0.0)}/100"
            )
            sp_color = "#15803D"
        elif last_ra is not None:
            sp_badge = f"✅ Read-Aloud: {getattr(last_ra, 'overall_score', 0)}/100"
            sp_color = "#15803D"
        elif last_topic is not None:
            sp_badge = f"✅ Topic Speech: {getattr(last_topic, 'overall_score', 0)}/100"
            sp_color = "#15803D"
        else:
            sp_badge = "⏳ Chưa luyện tập trong phiên"
            sp_color = "#64748B"

        reading_res = st.session_state.get("reading_test_result") or st.session_state.get("reading_result")
        if reading_res is not None:
            rd_badge = (
                f"✅ Band {getattr(reading_res, 'band_score', 0.0)} "
                f"({getattr(reading_res, 'correct_count', 0)}/{getattr(reading_res, 'total_questions', 0)} câu)"
            )
            rd_color = "#15803D"
        else:
            rd_badge = "⏳ Chưa làm bài đọc trong phiên"
            rd_color = "#64748B"

        listening_res = st.session_state.get("listening_result")
        if listening_res is not None:
            ls_badge = (
                f"✅ Band {getattr(listening_res, 'band_score', 0.0)} "
                f"({getattr(listening_res, 'correct_count', 0)}/{getattr(listening_res, 'total_questions', 0)} câu)"
            )
            ls_color = "#15803D"
        else:
            ls_badge = "⏳ Chưa làm bài nghe trong phiên"
            ls_color = "#64748B"

        col_sp, col_rd, col_ls = st.columns(3)
        cards = [
            (
                col_sp,
                "🎙️ Luyện Nói AI",
                "Đọc câu mẫu chấm IPA hoặc luyện nói tự do sửa lỗi Vinglish.",
                sp_badge,
                sp_color,
                "Mở Speaking Coach",
                "SPEAKING",
                "btn_dash_goto_speaking",
            ),
            (
                col_rd,
                "📖 Đọc hiểu IELTS (40 câu)",
                "Làm Full Test 3 Passages hoặc chọn từng Passage + AI giải thích dẫn chứng.",
                rd_badge,
                rd_color,
                "Mở IELTS Reading",
                "READING",
                "btn_dash_goto_reading",
            ),
            (
                col_ls,
                "🎧 Nghe hiểu IELTS (40 câu)",
                "4 Recordings chuẩn Cambridge + Quy đổi Band Score & AI soi bẫy nghe.",
                ls_badge,
                ls_color,
                "Mở IELTS Listening",
                "LISTENING",
                "btn_dash_goto_listening",
            ),
        ]
        for col, title, desc, badge_text, badge_color, btn_label, page_key, btn_key in cards:
            with col:
                with st.container(border=True):
                    safe_badge = html.escape(str(badge_text))
                    st.markdown(
                        f"<div style='font-size: 1rem; font-weight: 800; color: #1D4ED8; margin-bottom: 4px;'>{title}</div>"
                        f"<div style='font-size: 0.78rem; font-weight: 700; color: {badge_color}; margin-bottom: 6px;'>{safe_badge}</div>"
                        f"<div style='font-size: 0.84rem; color: #475569; min-height: 40px; margin-bottom: 10px;'>{desc}</div>",
                        unsafe_allow_html=True,
                    )
                    if st.button(btn_label, key=btn_key, use_container_width=True):
                        SessionStateManager.navigate_to(page_key)
                        st.rerun()

    def _render_ai_quiz_generator_popover(
        self,
        user: User,
        focus_node_id: str,
        progress_map: Optional[Dict[str, UserProgress]] = None,
    ) -> None:
        """Render popover sinh đề bài tập thích ứng bằng AI (dùng chung cho cả trạng thái mở và khóa)."""
        with st.popover("✨ Sinh thêm câu hỏi bằng AI (GenAI)", use_container_width=True):
            st.markdown("<strong style='font-size: 0.95rem; color: #0F172A;'>🤖 Máy sinh bài tập thích ứng AI</strong>", unsafe_allow_html=True)
            st.caption("AI tự động thiết kế câu hỏi trắc nghiệm dựa theo mức độ điểm yếu hiện tại của bạn.")
            if progress_map:
                unlocked_topics = [
                    nid for nid in self.TOPICS_CATALOG.keys()
                    if nid not in progress_map or progress_map[nid].is_unlocked
                ]
            else:
                unlocked_topics = list(self.TOPICS_CATALOG.keys())
            if not unlocked_topics:
                unlocked_topics = ["N1"]
            default_idx = unlocked_topics.index(focus_node_id) if focus_node_id in unlocked_topics else 0
            sel_topic = st.selectbox(
                "Chọn chuyên đề muốn luyện:",
                options=unlocked_topics,
                index=default_idx,
                format_func=lambda x: f"{x} • {self.TOPICS_CATALOG[x]['name']}",
                key="dashboard_sel_gen_node",
            )
            gen_count = st.slider("Số lượng câu hỏi muốn sinh:", min_value=3, max_value=10, value=5, key="dashboard_slider_gen_count")
            if st.button("⚡ Bắt đầu tạo bộ đề mới với AI", type="primary", use_container_width=True, key="dashboard_btn_gen_now"):
                st.session_state["pending_ai_quiz_request"] = {
                    "node_id": sel_topic,
                    "count": gen_count,
                }
                self.on_start_remedial_practice(user.user_id or 1, sel_topic)

    def _render_hero_recommendation_card(
        self,
        user: User,
        target_node_id: str,
        target_info: Dict[str, Any],
        learning_path: Optional[Any] = None,
        progress_map: Optional[Dict[str, UserProgress]] = None,
    ) -> None:
        """Render thẻ gợi ý thông minh chuyển ngữ tự nhiên theo chuẩn thiết kế Monochrome Blue"""
        path = learning_path or st.session_state.get("current_learning_path")
        focus_node_id = getattr(path, "focus_node_id", None) or user.focus_node_id or "N2"
        focus_info = self.TOPICS_CATALOG.get(focus_node_id, self.TOPICS_CATALOG["N2"])

        is_unlocked = getattr(path, "is_target_unlocked", False)

        if not is_unlocked:
            st.markdown(
                f"""
                <div class="hero-rec-blue">
                    <span style="background: #DBEAFE; color: #1E40AF; font-size: 0.75rem; font-weight: 700; padding: 4px 10px; border-radius: 6px; text-transform: uppercase;">
                        ⚡ GỢI Ý LỘ TRÌNH THÍCH ỨNG TỐI ƯU (A* SEARCH)
                    </span>
                    <h3 style="margin: 10px 0 6px 0; font-size: 1.25rem; font-weight: 800; color: #0F172A;">
                        Chinh phục bước đệm <span style="color: #2563EB;">{focus_node_id} • {focus_info['name']}</span> để mở khóa mục tiêu <span style="color: #0284C7;">{target_node_id} • {target_info['name']}</span>!
                    </h3>
                    <p style="margin: 0; color: #475569; font-size: 0.95rem; max-width: 820px; line-height: 1.6;">
                        Hệ thống phát hiện bạn cần củng cố kiến thức ở chuyên đề <strong>{focus_info['name']}</strong>. 
                        Hoàn thành nhanh <strong>5 câu bài tập ngắn (~3 phút)</strong> để lấp ngay lỗ hổng này.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col_btn, col_ai_gen, _ = st.columns([1.6, 2.2, 1.2])
            with col_btn:
                if st.button(
                    f"🚀 Vào Luyện tập {focus_node_id} Ngay (5 câu)",
                    type="primary",
                    use_container_width=True,
                    key="btn_hero_start_practice",
                ):
                    self.on_start_remedial_practice(user.user_id or 1, focus_node_id)
            with col_ai_gen:
                self._render_ai_quiz_generator_popover(user, focus_node_id, progress_map)
        else:
            st.markdown(
                f"""
                <div class="hero-rec-blue" style="border-color: #86EFAC;">
                    <span style="background: #DCFCE7; color: #15803D; font-size: 0.75rem; font-weight: 700; padding: 4px 10px; border-radius: 6px; text-transform: uppercase;">
                        🎉 ĐÃ ĐẠT ĐIỀU KIỆN TIÊN QUYẾT
                    </span>
                    <h3 style="margin: 10px 0 6px 0; font-size: 1.25rem; font-weight: 800; color: #15803D;">
                        Bạn đã đủ nền tảng để chinh phục <span style="color: #0284C7;">{target_node_id} • {target_info['name']}</span>!
                    </h3>
                    <p style="margin: 0; color: #475569; font-size: 0.95rem; line-height: 1.6;">
                        Tất cả kiến thức tiên quyết đã đạt chuẩn độ vững. Hãy bắt đầu bài học chuyên sâu ngay bây giờ.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col_btn, col_ai_gen, _ = st.columns([1.8, 2.2, 1.0])
            with col_btn:
                if st.button(
                    f"▶️ Vào học ngay: {target_info['name']}",
                    type="primary",
                    use_container_width=True,
                    key="btn_hero_start_target",
                ):
                    self.on_start_remedial_practice(user.user_id or 1, target_node_id)
            with col_ai_gen:
                self._render_ai_quiz_generator_popover(user, target_node_id, progress_map)

    def _render_node_card(self, node_id: str, user_id: int, weakness_score: float, is_unlocked: bool) -> None:
        """Render thẻ chuyên đề đơn lẻ chuẩn thiết kế topic-card-v2-blue với hiệu ứng tương tác"""
        node_info = self.TOPICS_CATALOG.get(node_id, {})
        current_target = st.session_state.get("selected_target_node_id", "N8")
        current_focus = getattr(SessionStateManager.get_current_user(), "focus_node_id", "N2") or "N2"

        learning_path = st.session_state.get("current_learning_path")
        if learning_path and hasattr(learning_path, "focus_node_id"):
            current_focus = learning_path.focus_node_id

        is_focus = (node_id == current_focus)
        is_target = (node_id == current_target)

        mastery_pct = SessionStateManager.weakness_to_mastery_pct(weakness_score)
        focus_class = "topic-card-focus-blue" if is_focus else ""

        badge_bg = "#DCFCE7" if weakness_score <= 3.5 else ("#DBEAFE" if is_focus else ("#EFF6FF" if is_target else "#F1F5F9"))
        badge_fg = "#15803D" if weakness_score <= 3.5 else ("#1D4ED8" if is_focus else ("#1E40AF" if is_target else "#475569"))
        status_text = "Thành thạo" if weakness_score <= 3.5 else ("⚡ Trọng tâm" if is_focus else ("🎯 Mục tiêu" if is_target else ("Đã mở" if is_unlocked else "Khóa")))

        st.markdown(
            f"""
            <div class="topic-card-v2-blue {focus_class}" style="margin-bottom: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <strong style="font-size: 0.95rem; color: #0F172A;">{node_id}. {node_info.get('name', '')}</strong>
                    <span style="font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: {badge_bg}; color: {badge_fg};">
                        {status_text}
                    </span>
                </div>
                <div style="font-size: 0.8rem; color: #64748B; margin: 6px 0 8px 0;">
                    {node_info.get('desc', '')}
                </div>
                <div style="font-size: 0.75rem; color: #334155; display: flex; justify-content: space-between; align-items: center;">
                    <span>Độ vững: <strong class="tabular-nums" style="color: {'#15803D' if mastery_pct >= 65 else '#2563EB'};">{mastery_pct}%</strong></span>
                    <span style="color: #64748B;">Điểm yếu: {weakness_score:.2f}</span>
                </div>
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
                btn_type = "primary" if is_focus else "secondary"
                if st.button("✍️ Ôn tập", key=f"btn_quiz_{node_id}", type=btn_type, use_container_width=True):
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

        # 2. Fallback qua NavigationController mặc định (không gọi trực tiếp Service từ View)
        try:
            from controllers.navigation_controller import NavigationController

            res_fb = NavigationController().select_target_topic(user_id=user_id, target_node_id=target_node_id)
            if res_fb.success and res_fb.data:
                st.session_state["current_learning_path"] = res_fb.data
                if user:
                    user.focus_node_id = res_fb.data.focus_node_id
        except Exception:
            pass

        st.rerun()

    def on_start_remedial_practice(self, user_id: int, focus_node_id: str) -> None:
        """Chuyển sang phòng luyện tập theo chuyên đề được chỉ định"""
        SessionStateManager.reset_quiz_session_state()
        st.session_state["current_quiz_topic"] = focus_node_id
        st.session_state["select_quiz_node"] = focus_node_id
        SessionStateManager.navigate_to("QUIZ")
        st.rerun()
