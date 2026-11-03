"""
Dashboard View Module (PrepAI English)
Bảng điều khiển Tiến độ & Bản đồ Chuyên đề Ngữ pháp chuẩn Commercial EdTech SaaS.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import streamlit as st

from models.learning_path import LearningPath
from models.user import User
from ui.state_manager import SessionStateManager


class DashboardView:
    """
    Giao diện Bảng điều khiển học tập cá nhân hóa.
    Hiển thị Thẻ Gợi ý Lộ trình Thông minh và Bản đồ Chuyên đề Ngữ pháp 3 cấp độ.
    """

    # Danh mục 8 Chuyên đề chuẩn hóa theo Knowledge Graph
    TOPICS_CATALOG: Dict[str, Dict[str, Any]] = {
        "N1": {"name": "Động từ To Be", "tier": 1, "desc": "Cấu trúc am/is/are ở hiện tại và quá khứ"},
        "N2": {"name": "Danh từ số ít & số nhiều", "tier": 1, "desc": "Quy tắc thêm -s/-es và danh từ bất quy tắc"},
        "N3": {"name": "Thì Hiện tại đơn", "tier": 1, "desc": "Thói quen, sự thật hiển nhiên và quy tắc chia động từ"},
        "N4": {"name": "Sự hòa hợp Chủ ngữ & Động từ", "tier": 2, "desc": "Nguyên tắc chia động từ theo chủ ngữ phức"},
        "N5": {"name": "Thì Quá khứ đơn", "tier": 2, "desc": "Động từ có quy tắc -ed và 360 động từ bất quy tắc"},
        "N6": {"name": "Thì Hiện tại hoàn thành", "tier": 2, "desc": "Trải nghiệm và hành động kéo dài từ quá khứ"},
        "N7": {"name": "Động từ khuyết thiếu (Modal Verbs)", "tier": 2, "desc": "Can, could, must, should và thể phủ định"},
        "N8": {"name": "Câu bị động cơ bản (Passive Voice)", "tier": 3, "desc": "Cấu trúc Be + V3/ed trong các thì ngữ pháp"},
    }

    def __init__(
        self,
        dashboard_controller: Optional[Any] = None,
        navigation_controller: Optional[Any] = None,
    ) -> None:
        self.dashboard_controller = dashboard_controller
        self.navigation_controller = navigation_controller

    def render(self, user_id: int) -> None:
        """Render toàn bộ màn hình Dashboard học tập"""
        user: Optional[User] = SessionStateManager.get_current_user()
        if not user:
            st.warning("Vui lòng đăng nhập để xem lộ trình học tập.")
            return

        target_node_id = st.session_state.get("selected_target_node_id", "N8")
        target_info = self.TOPICS_CATALOG.get(target_node_id, self.TOPICS_CATALOG["N8"])

        # 1. Header khu vực làm việc
        st.markdown(
            f"""
            <div style="margin-bottom: 20px;">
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

        # 2. Thẻ Gợi ý Lộ trình Thông minh (Hero Recommendation Card theo DESIGN.md)
        self._render_hero_recommendation_card(user, target_node_id, target_info)

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # 3. Bản đồ Chuyên đề Ngữ pháp (Visual Skill Map)
        st.markdown(
            """
            <h3 style="margin-bottom: 12px; font-size: 1.15rem; font-weight: 700; color: #0F172A;">
                🗺️ Bản đồ Chuyên đề Ngữ pháp
            </h3>
            """,
            unsafe_allow_html=True,
        )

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
            self._render_node_card("N1", user_id, weakness_score=2.0, is_unlocked=True)
            self._render_node_card("N2", user_id, weakness_score=6.5, is_unlocked=True)
            self._render_node_card("N3", user_id, weakness_score=3.0, is_unlocked=True)

        with col_tier2:
            st.markdown(
                """
                <div style="font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                    Cấp độ 2 • Ứng dụng & Phát triển
                </div>
                """,
                unsafe_allow_html=True,
            )
            self._render_node_card("N4", user_id, weakness_score=7.0, is_unlocked=False)
            self._render_node_card("N5", user_id, weakness_score=4.0, is_unlocked=True)
            self._render_node_card("N6", user_id, weakness_score=8.0, is_unlocked=False)
            self._render_node_card("N7", user_id, weakness_score=3.2, is_unlocked=True)

        with col_tier3:
            st.markdown(
                """
                <div style="font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 8px;">
                    Cấp độ 3 • Tổng hợp Chuyên sâu
                </div>
                """,
                unsafe_allow_html=True,
            )
            self._render_node_card("N8", user_id, weakness_score=8.5, is_unlocked=False)

    def _render_hero_recommendation_card(self, user: User, target_node_id: str, target_info: Dict[str, Any]) -> None:
        """Render thẻ gợi ý thông minh chuyển ngữ tự nhiên, không lộ thuật toán kỹ thuật"""
        learning_path: Optional[LearningPath] = st.session_state.get("current_learning_path")
        focus_node_id = getattr(learning_path, "focus_node_id", None) or user.focus_node_id or "N2"
        focus_info = self.TOPICS_CATALOG.get(focus_node_id, self.TOPICS_CATALOG["N2"])

        is_unlocked = getattr(learning_path, "is_target_unlocked", False)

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

        if self.navigation_controller and hasattr(self.navigation_controller, "select_target_topic"):
            try:
                res = self.navigation_controller.select_target_topic(user_id=user_id, target_node_id=target_node_id)
                if res.success and res.data:
                    st.session_state["current_learning_path"] = res.data
                    if user:
                        user.focus_node_id = res.data.focus_node_id
            except Exception as e:
                st.error(f"Lỗi cập nhật lộ trình: {e}")

        st.rerun()

    def on_start_remedial_practice(self, user_id: int, focus_node_id: str) -> None:
        """Chuyển sang phòng luyện tập theo chuyên đề được chỉ định"""
        SessionStateManager.reset_quiz_session_state()
        SessionStateManager.navigate_to("QUIZ")
        st.rerun()
