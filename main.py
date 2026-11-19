"""
Main Application Entry Point (PrepAI English)
Commercial EdTech SaaS Platform for Personalized English Grammar Tutoring.
Follows PRODUCT.md and DESIGN.md (Operate Mode).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Đảm bảo đường dẫn thư mục gốc dự án luôn nằm trong sys.path
_current_dir = Path(__file__).resolve().parent
if str(_current_dir) not in sys.path:
    sys.path.insert(0, str(_current_dir))

# Nạp file .env ngay từ đầu khi Streamlit khởi động
try:
    from dotenv import load_dotenv
    _env_path = _current_dir / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=True)
except Exception:
    pass

import streamlit as st
try:
    import streamlit_antd_components as sac
except ImportError:
    sac = None

from ui.auth_view import AuthView
from ui.chatbot_widget import FloatingChatbotWidget
from ui.dashboard_view import DashboardView
from ui.chat_view import ChatTutorView
from ui.quiz_view import QuizView
from ui.speaking_view import SpeakingView
from ui.state_manager import SessionStateManager


def main() -> None:
    """Điểm khởi chạy ứng dụng chính"""
    # 1. Cấu hình trang Streamlit chuẩn thương mại
    st.set_page_config(
        page_title="PrepAI English – Gia sư Ngữ pháp Cá nhân hóa",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # 2. Khởi tạo trạng thái an toàn & Tiêm CSS theo Token DESIGN.md
    SessionStateManager.initialize_state()
    SessionStateManager.inject_custom_css()

    container = SessionStateManager.get_container()
    current_user = SessionStateManager.get_current_user()

    # 3. Kiểm tra xác thực người dùng
    if current_user is None:
        auth_view = AuthView(auth_controller=container.auth_controller)
        auth_view.render()
        return

    # 4. Giao diện Thanh điều hướng bên trái (Commercial EdTech Left Sidebar)
    with st.sidebar:
        # A. Brand Header
        st.markdown(
            """
            <div style="padding: 10px 0 14px 0; border-bottom: 1px solid #E2E8F0; margin-bottom: 14px;">
                <div style="font-size: 1.3rem; font-weight: 800; color: #1D4ED8; display: flex; align-items: center; gap: 8px;">
                    <span>🎓</span> PrepAI English
                </div>
                <div style="font-size: 0.8rem; color: #64748B; margin-top: 2px;">
                    Nền tảng Gia sư Ngữ pháp Thích ứng
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # B. Learner Profile Card
        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 12px; margin-bottom: 16px;">
                <div style="font-size: 0.75rem; color: #64748B; font-weight: 600;">HỌC VIÊN HIỆN TẠI</div>
                <div style="font-size: 0.95rem; font-weight: 700; color: #0F172A;">👤 {current_user.full_name}</div>
                <div style="font-size: 0.75rem; color: #16A34A; font-weight: 600; margin-top: 2px;">● Đang trực tuyến</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # C. Navigation Menu
        active_page = st.session_state.get("active_page", "DASHBOARD")

        st.markdown(
            "<div style='font-size: 0.75rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 6px;'>Phân hệ học tập</div>",
            unsafe_allow_html=True,
        )

        if sac:
            menu_idx_map = {"DASHBOARD": 0, "QUIZ": 1, "SPEAKING": 2, "KNOWLEDGE_GRAPH": 3, "CHAT": 4}
            cur_idx = menu_idx_map.get(active_page, 0)
            selected_menu = sac.menu(
                items=[
                    sac.MenuItem("Tổng quan & Lộ trình", icon="compass", tag="Live"),
                    sac.MenuItem("Phòng Luyện tập Thích ứng", icon="pencil-square", tag="5 câu"),
                    sac.MenuItem("Luyện Nói Cùng AI", icon="mic", tag="AI"),
                    sac.MenuItem("Đồ thị Tri thức DAG", icon="diagram-3"),
                    sac.MenuItem("Nhắn tin với Gia sư AI", icon="chat-dots"),
                ],
                index=cur_idx,
                color="#2563EB",
            )
            menu_page_map = {
                "Tổng quan & Lộ trình": "DASHBOARD",
                "Phòng Luyện tập Thích ứng": "QUIZ",
                "Luyện Nói Cùng AI": "SPEAKING",
                "Đồ thị Tri thức DAG": "KNOWLEDGE_GRAPH",
                "Nhắn tin với Gia sư AI": "CHAT",
            }
            target_page = menu_page_map.get(selected_menu, "DASHBOARD")
            if target_page != active_page:
                SessionStateManager.navigate_to(target_page)
                st.rerun()
        else:
            nav_options = [
                ("DASHBOARD", "🏠 Tổng quan & Lộ trình"),
                ("QUIZ", "✍️ Phòng Luyện tập Thích ứng"),
                ("SPEAKING", "🎙️ Luyện Nói Cùng AI"),
                ("KNOWLEDGE_GRAPH", "🗺️ Đồ thị Tri thức DAG"),
                ("CHAT", "💬 Nhắn tin với Gia sư AI"),
            ]
            for page_key, label in nav_options:
                is_active = (active_page == page_key)
                button_type = "primary" if is_active else "secondary"
                if st.button(label, key=f"nav_{page_key}", type=button_type, use_container_width=True):
                    if active_page != page_key:
                        SessionStateManager.navigate_to(page_key)
                        st.rerun()

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # D. Current Goal
        target_id = st.session_state.get("selected_target_node_id", "N8")
        target_name_map = {
            "N1": "N1 • Động từ To Be (am/is/are)",
            "N2": "N2 • Trợ động từ (Do/Does/Did)",
            "N3": "N3 • Động từ Bất quy tắc & V3",
            "N4": "N4 • Thì Hiện tại đơn",
            "N5": "N5 • Thì Hiện tại tiếp diễn",
            "N6": "N6 • Thì Quá khứ đơn",
            "N7": "N7 • Thì Hiện tại hoàn thành",
            "N8": "N8 • Câu bị động cơ bản",
        }
        target_display = target_name_map.get(target_id, f"{target_id} • Chuyên đề mục tiêu")

        if sac:
            sac.alert(
                label="Mục tiêu chinh phục:",
                description=target_display,
                color="info",
                icon="bullseye",
            )
        else:
            st.info(f"🎯 Mục tiêu: {target_display}")

        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

        # E. Logout Button
        if st.button("🚪 Đăng xuất", key="btn_logout", use_container_width=True):
            SessionStateManager.set_current_user(None)
            SessionStateManager.navigate_to("DASHBOARD")
            st.rerun()

    # 5. Định tuyến màn hình nội dung chính (Main Content Routing)
    user_id = current_user.user_id or 1

    # Luồng Khảo sát Năng lực Đầu vào (Luồng 2 - REQ-02):
    # Nếu học viên mới chưa hoàn thành Diagnostic Test, bắt buộc hoàn thành bài 16 câu
    has_done_diagnostic = getattr(current_user, "has_completed_diagnostic", False)
    if not has_done_diagnostic or active_page == "DIAGNOSTIC":
        quiz_view = QuizView(
            quiz_controller=container.quiz_controller,
            tutor_controller=container.tutor_controller,
        )
        quiz_view.render_diagnostic_flow(user_id=user_id)
        return

    if active_page == "QUIZ":
        quiz_view = QuizView(
            quiz_controller=container.quiz_controller,
            tutor_controller=container.tutor_controller,
        )
        quiz_view.render(user_id=user_id)
    elif active_page == "SPEAKING":
        speaking_view = SpeakingView(speaking_service=container.speaking_service)
        speaking_view.render(user_id=user_id)
    elif active_page == "CHAT":
        chat_view = ChatTutorView(tutor_controller=container.tutor_controller)
        chat_view.render(user_id=user_id, user_full_name=current_user.full_name)
    elif active_page == "KNOWLEDGE_GRAPH":
        _render_knowledge_graph_page(container, user_id)
    else:
        dashboard_view = DashboardView(
            dashboard_controller=container.dashboard_controller,
            navigation_controller=container.navigation_controller,
        )
        dashboard_view.render(user_id=user_id)

    # 6. Hiển thị Cửa sổ AI Chatbot Hỏi đáp nổi toàn cục trên các màn hình khác (ẩn khi đang ở trang CHAT)
    if active_page != "CHAT":
        chatbot_widget = FloatingChatbotWidget(tutor_controller=container.tutor_controller)
        chatbot_widget.render(user_id=user_id, user_full_name=current_user.full_name)


def _render_knowledge_graph_page(container: Any, user_id: int) -> None:
    """Render trang Đồ thị Tri thức DAG Tương tác cao kèm Node Inspector"""
    from ui.dashboard_view import DashboardView
    topics_catalog = DashboardView.TOPICS_CATALOG

    st.markdown(
        """
        <div style="margin-bottom: 16px;">
            <h2 style="margin: 0; font-size: 1.45rem; font-weight: 800; color: #0F172A;">
                🗺️ Đồ thị Tri thức Đa tầng (Interactive Knowledge Graph DAG)
            </h2>
            <div style="font-size: 0.88rem; color: #64748B; margin-top: 4px;">
                Nhấp chọn từng chuyên đề để xem quan hệ phụ thuộc, tiến độ và làm nổi bật đường đi A*.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "graph_view_filter" not in st.session_state or not st.session_state["graph_view_filter"]:
        st.session_state["graph_view_filter"] = "Lộ trình A* tối ưu"
    if "selected_inspector_node" not in st.session_state or not st.session_state["selected_inspector_node"]:
        st.session_state["selected_inspector_node"] = "N2"

    col_filter, col_select_node = st.columns([2, 2])
    with col_filter:
        st.markdown("<strong style='font-size: 0.85rem; color: #475569;'>Chế độ hiển thị đồ thị:</strong>", unsafe_allow_html=True)
        cur_filter = st.session_state.get("graph_view_filter", "Lộ trình A* tối ưu") or "Lộ trình A* tối ưu"
        if sac:
            filter_items = ["Lộ trình A* tối ưu", "Toàn bộ 8 Chuyên đề", "Chỉ các nút hổng kiến thức"]
            f_idx = filter_items.index(cur_filter) if cur_filter in filter_items else 0
            sel_filter = sac.segmented(
                items=[
                    sac.SegmentedItem(label="Lộ trình A* tối ưu", icon="arrow-right-circle"),
                    sac.SegmentedItem(label="Toàn bộ 8 Chuyên đề", icon="diagram-3"),
                    sac.SegmentedItem(label="Chỉ các nút hổng kiến thức", icon="exclamation-triangle"),
                ],
                index=f_idx,
                align="start",
                size="sm",
                color="#2563EB",
                key="seg_graph_view_filter",
            )
            if sel_filter:
                st.session_state["graph_view_filter"] = sel_filter
        else:
            st.session_state["graph_view_filter"] = st.radio(
                "Chế độ lọc:",
                ["Lộ trình A* tối ưu", "Toàn bộ 8 Chuyên đề", "Chỉ các nút hổng kiến thức"],
                horizontal=True,
                label_visibility="collapsed",
            )

    with col_select_node:
        st.markdown("<strong style='font-size: 0.85rem; color: #475569;'>Khám phá chi tiết chuyên đề:</strong>", unsafe_allow_html=True)
        node_keys = list(topics_catalog.keys())
        cur_idx = node_keys.index(st.session_state["selected_inspector_node"]) if st.session_state["selected_inspector_node"] in node_keys else 1
        st.session_state["selected_inspector_node"] = st.selectbox(
            "Chọn nút để tương tác:",
            options=node_keys,
            index=cur_idx,
            format_func=lambda x: f"{x} • {topics_catalog[x]['name']}",
            label_visibility="collapsed",
        )

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    active_filter = st.session_state.get("graph_view_filter", "Lộ trình A* tối ưu") or "Lộ trình A* tối ưu"

    col_graph, col_inspector = st.columns([3.2, 2])
    with col_graph:
        with st.container(border=True):
            if "Lộ trình A*" in active_filter:
                dot_code = """
                digraph G {
                    rankdir=LR;
                    bgcolor="transparent";
                    node [shape=box, style="rounded,filled", fontname="Plus Jakarta Sans", fontsize=11, margin="0.2,0.1"];
                    edge [color="#94A3B8", penwidth=1.2, arrowsize=0.8];

                    N1 [label="N1. To Be\\n(1.20 - VỮNG)", fillcolor="#DCFCE7", color="#16A34A", penwidth=2];
                    N2 [label="N2. Trợ động từ\\n(6.50 - FOCUS)", fillcolor="#DBEAFE", color="#2563EB", penwidth=3];
                    N3 [label="N3. Bất quy tắc\\n(4.80)", fillcolor="#F8FAFC", color="#CBD5E1"];
                    N4 [label="N4. HT đơn\\n(3.20)", fillcolor="#DCFCE7", color="#16A34A"];
                    N5 [label="N5. HT tiếp diễn\\n(Khóa)", fillcolor="#F1F5F9", color="#CBD5E1"];
                    N6 [label="N6. QK đơn\\n(Khóa)", fillcolor="#F1F5F9", color="#CBD5E1"];
                    N7 [label="N7. HT hoàn thành\\n(Khóa)", fillcolor="#F1F5F9", color="#CBD5E1"];
                    N8 [label="N8. Bị động\\n(MỤC TIÊU)", fillcolor="#EFF6FF", color="#1E40AF", penwidth=3];

                    N1 -> N2 [color="#2563EB", penwidth=2.5, style=dashed];
                    N2 -> N8 [color="#2563EB", penwidth=2.5, label="Đường A*"];
                    N1 -> N4; N1 -> N5; N1 -> N8;
                    N2 -> N4; N2 -> N6;
                    N3 -> N6; N3 -> N7; N3 -> N8;
                    N4 -> N7;
                }
                """
            elif "hổng kiến thức" in active_filter:
                dot_code = """
                digraph G {
                    rankdir=LR;
                    bgcolor="transparent";
                    node [shape=box, style="rounded,filled", fontname="Plus Jakarta Sans", fontsize=11];
                    edge [color="#CBD5E1", penwidth=1.0];

                    N1 [label="N1. To Be (1.20)", fillcolor="#F8FAFC", color="#E2E8F0"];
                    N2 [label="N2. Trợ động từ (6.50)", fillcolor="#FEE2E2", color="#EF4444", penwidth=2.5];
                    N3 [label="N3. Bất quy tắc (4.80)", fillcolor="#F8FAFC", color="#E2E8F0"];
                    N4 [label="N4. HT đơn (3.20)", fillcolor="#F8FAFC", color="#E2E8F0"];
                    N5 [label="N5. HT tiếp diễn (5.80)", fillcolor="#FEE2E2", color="#F87171"];
                    N6 [label="N6. QK đơn (6.20)", fillcolor="#FEE2E2", color="#F87171"];
                    N7 [label="N7. HT hoàn thành (7.50)", fillcolor="#FEE2E2", color="#EF4444"];
                    N8 [label="N8. Bị động (8.00)", fillcolor="#FEE2E2", color="#DC2626", penwidth=2.5];

                    N1 -> N4; N1 -> N5; N1 -> N8;
                    N2 -> N4; N2 -> N6;
                    N3 -> N6; N3 -> N7; N3 -> N8;
                    N4 -> N7;
                }
                """
            else:
                dot_code = """
                digraph G {
                    rankdir=LR;
                    bgcolor="transparent";
                    node [shape=box, style="rounded,filled", fontname="Plus Jakarta Sans", fontsize=11];
                    edge [color="#64748B", penwidth=1.2];

                    N1 [label="N1. To Be", fillcolor="#DCFCE7", color="#16A34A"];
                    N2 [label="N2. Trợ động từ", fillcolor="#DBEAFE", color="#2563EB", penwidth=2.5];
                    N3 [label="N3. Bất quy tắc", fillcolor="#FEF3C7", color="#D97706"];
                    N4 [label="N4. HT đơn", fillcolor="#DCFCE7", color="#16A34A"];
                    N5 [label="N5. HT tiếp diễn", fillcolor="#F1F5F9", color="#94A3B8"];
                    N6 [label="N6. QK đơn", fillcolor="#F1F5F9", color="#94A3B8"];
                    N7 [label="N7. HT hoàn thành", fillcolor="#F1F5F9", color="#94A3B8"];
                    N8 [label="N8. Bị động", fillcolor="#EFF6FF", color="#1E40AF", penwidth=2];

                    N1 -> N4; N1 -> N5; N1 -> N8;
                    N2 -> N4; N2 -> N6;
                    N3 -> N6; N3 -> N7; N3 -> N8;
                    N4 -> N7;
                }
                """
            st.graphviz_chart(dot_code, use_container_width=True)

    with col_inspector:
        sel_node = st.session_state["selected_inspector_node"]
        node_info = topics_catalog.get(sel_node, {})
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="font-size: 1.1rem; font-weight: 800; color: #1E3A8A; margin-bottom: 4px;">
                    {sel_node} • {node_info.get('name', '')}
                </div>
                <div style="font-size: 0.82rem; color: #64748B; margin-bottom: 12px;">
                    Cấp độ {node_info.get('tier', 1)} • {node_info.get('desc', '')}
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Đọc weakness và trạng thái khóa nếu có
            weakness_val = 5.0
            is_unlocked = True
            if container.dashboard_controller:
                try:
                    res_dash = container.dashboard_controller.get_dashboard_data(user_id)
                    if res_dash.success and res_dash.data and res_dash.data.progress_map:
                        p = res_dash.data.progress_map.get(sel_node)
                        if p:
                            weakness_val = p.weakness_score
                            is_unlocked = getattr(p, "is_unlocked", True)
                except Exception:
                    pass
            elif getattr(container, "progress_service", None):
                try:
                    pmap = container.progress_service.get_user_progress_map(user_id)
                    if sel_node in pmap:
                        weakness_val = pmap[sel_node].weakness_score
                        is_unlocked = getattr(pmap[sel_node], "is_unlocked", True)
                except Exception:
                    pass

            m_pct = int(round((10.0 - weakness_val) * 10))
            c_m1, c_m2 = st.columns(2)
            with c_m1:
                st.metric("Điểm yếu (1.0 - 10.0)", f"{weakness_val:.2f}")
            with c_m2:
                st.metric("Độ vững kiến thức", f"{m_pct}%")

            st.progress(m_pct / 100.0)

            # Quan hệ phụ thuộc DAG (Prerequisites & Unlocks) giống ui_preview_demo
            prereqs_map = {
                "N1": ([], ["N4", "N5", "N8"]),
                "N2": ([], ["N4", "N6"]),
                "N3": ([], ["N6", "N7", "N8"]),
                "N4": (["N1", "N2"], ["N7"]),
                "N5": (["N1"], []),
                "N6": (["N2", "N3"], []),
                "N7": (["N3", "N4"], []),
                "N8": (["N1", "N3"], []),
            }
            prereqs_list, unlocks_list = prereqs_map.get(sel_node, ([], []))
            prereqs_str = ", ".join(prereqs_list) if prereqs_list else "Không (Nút gốc nền tảng)"
            unlocks_str = ", ".join(unlocks_list) if unlocks_list else "Chuyên đề tổng hợp cuối"

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.markdown("<strong>Quan hệ phụ thuộc (DAG Edges):</strong>", unsafe_allow_html=True)
            st.markdown(f"• **Cần học trước (Prerequisites):** `{prereqs_str}`")
            st.markdown(f"• **Mở khóa tiếp theo (Unlocks):** `{unlocks_str}`")

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            if st.button(f"🎯 Đặt {sel_node} làm Chuyên đề Mục tiêu", key=f"btn_set_target_{sel_node}", use_container_width=True):
                st.session_state["selected_target_node_id"] = sel_node
                if container.navigation_controller:
                    container.navigation_controller.select_target_topic(user_id=user_id, target_node_id=sel_node)
                st.success(f"Đã đặt {sel_node} làm mục tiêu!")
                st.rerun()

            if not is_unlocked:
                st.button(f"🔒 {sel_node} đang khóa (Cần học tiên quyết trước)", key=f"btn_quiz_locked_{sel_node}", disabled=True, use_container_width=True)
            else:
                if st.button(f"✍️ Luyện tập {sel_node} ngay", key=f"btn_quiz_now_{sel_node}", type="primary", use_container_width=True):
                    SessionStateManager.reset_quiz_session_state()
                    st.session_state["current_quiz_topic"] = sel_node
                    st.session_state["select_quiz_node"] = sel_node
                    SessionStateManager.navigate_to("QUIZ")
                    st.rerun()


if __name__ == "__main__":
    main()
