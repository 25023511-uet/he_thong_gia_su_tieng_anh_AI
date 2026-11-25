"""
Main Application Entry Point (PrepAI English)
Commercial EdTech SaaS Platform for Personalized English Grammar Tutoring.
Follows PRODUCT.md and DESIGN.md (Operate Mode).
"""

from __future__ import annotations

import html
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
from ui.graph_visualizer import GraphVisualizer
from ui.chat_view import ChatTutorView
from ui.listening_view import ListeningView
from ui.quiz_view import QuizView
from ui.reading_view import ReadingView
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

    # Hiển thị thông báo flash sau rerun (ví dụ vừa đăng nhập / đăng ký)
    flash_notice = st.session_state.pop("flash_notice", None)
    if isinstance(flash_notice, (tuple, list)) and len(flash_notice) >= 2:
        notice_kind, notice_msg = flash_notice[0], flash_notice[1]
        if hasattr(st, "toast") and callable(st.toast):
            st.toast(notice_msg, icon="✅" if notice_kind == "success" else "ℹ️")
        elif notice_kind == "success":
            st.success(notice_msg)
        else:
            st.info(notice_msg)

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
                    Gia sư Ngữ pháp &amp; Luyện thi IELTS AI
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # B. Learner Profile Card
        safe_full_name = html.escape(str(current_user.full_name))
        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 12px; margin-bottom: 16px;">
                <div style="font-size: 0.75rem; color: #64748B; font-weight: 600;">HỌC VIÊN HIỆN TẠI</div>
                <div style="font-size: 0.95rem; font-weight: 700; color: #0F172A;">👤 {safe_full_name}</div>
                <div style="font-size: 0.75rem; color: #16A34A; font-weight: 600; margin-top: 2px;">● Đang trực tuyến</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # C. Navigation Menu
        active_page = st.session_state.get("active_page", "DASHBOARD")
        has_done_diagnostic = getattr(current_user, "has_completed_diagnostic", False)
        is_nav_locked = (not has_done_diagnostic) or (active_page == "DIAGNOSTIC")

        st.markdown(
            "<div style='font-size: 0.75rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 6px;'>Phân hệ học tập</div>",
            unsafe_allow_html=True,
        )
        if is_nav_locked:
            st.caption("🔒 Hoàn thành Khảo sát Đầu vào (16 câu) để mở khóa thanh điều hướng.")

        if sac:
            menu_idx_map = {
                "DASHBOARD": 1,
                "QUIZ": 2,
                "KNOWLEDGE_GRAPH": 3,
                "SPEAKING": 5,
                "READING": 6,
                "LISTENING": 7,
                "CHAT": 9,
            }
            cur_idx = menu_idx_map.get(active_page, 1)
            nav_epoch = int(st.session_state.get("nav_menu_epoch", 0))
            selected_menu = sac.menu(
                items=[
                    sac.MenuItem(
                        "NGỮ PHÁP THÍCH ỨNG",
                        type="group",
                        children=[
                            sac.MenuItem("Tổng quan & Lộ trình", icon="compass", tag="Live", disabled=is_nav_locked),
                            sac.MenuItem("Phòng Luyện tập Thích ứng", icon="pencil-square", disabled=is_nav_locked),
                            sac.MenuItem("Đồ thị Tri thức DAG", icon="diagram-3", disabled=is_nav_locked),
                        ],
                    ),
                    sac.MenuItem(
                        "LUYỆN KỸ NĂNG IELTS",
                        type="group",
                        children=[
                            sac.MenuItem("Luyện Nói Cùng AI", icon="mic", tag="AI", disabled=is_nav_locked),
                            sac.MenuItem("Luyện Đọc hiểu (Reading)", icon="book", tag="40 câu", disabled=is_nav_locked),
                            sac.MenuItem("Luyện Nghe hiểu (Listening)", icon="headphones", tag="40 câu", disabled=is_nav_locked),
                        ],
                    ),
                    sac.MenuItem(
                        "HỖ TRỢ AI",
                        type="group",
                        children=[
                            sac.MenuItem("Nhắn tin với Gia sư AI", icon="chat-dots", disabled=is_nav_locked),
                        ],
                    ),
                ],
                index=cur_idx,
                open_all=True,
                color="#2563EB",
                key=f"sidebar_sac_nav_menu_{nav_epoch}",
            )
            menu_page_map = {
                "Tổng quan & Lộ trình": "DASHBOARD",
                "Phòng Luyện tập Thích ứng": "QUIZ",
                "Đồ thị Tri thức DAG": "KNOWLEDGE_GRAPH",
                "Luyện Nói Cùng AI": "SPEAKING",
                "Luyện Đọc hiểu (Reading)": "READING",
                "Luyện Nghe hiểu (Listening)": "LISTENING",
                "Nhắn tin với Gia sư AI": "CHAT",
            }
            if not is_nav_locked and selected_menu in menu_page_map:
                target_page = menu_page_map[selected_menu]
                if target_page != active_page:
                    st.session_state["active_page"] = target_page
                    st.rerun()
        else:
            nav_groups = [
                (
                    "NGỮ PHÁP THÍCH ỨNG",
                    [
                        ("DASHBOARD", "🏠 Tổng quan & Lộ trình"),
                        ("QUIZ", "✍️ Phòng Luyện tập Thích ứng"),
                        ("KNOWLEDGE_GRAPH", "🗺️ Đồ thị Tri thức DAG"),
                    ],
                ),
                (
                    "LUYỆN KỸ NĂNG IELTS",
                    [
                        ("SPEAKING", "🎙️ Luyện Nói Cùng AI"),
                        ("READING", "📖 Luyện Đọc hiểu (Reading)"),
                        ("LISTENING", "🎧 Luyện Nghe hiểu (Listening)"),
                    ],
                ),
                (
                    "HỖ TRỢ AI",
                    [
                        ("CHAT", "💬 Nhắn tin với Gia sư AI"),
                    ],
                ),
            ]
            for group_title, group_items in nav_groups:
                st.markdown(
                    f"<div style='font-size:0.7rem; font-weight:700; color:#94A3B8; margin:8px 0 4px 0;'>{group_title}</div>",
                    unsafe_allow_html=True,
                )
                for page_key, label in group_items:
                    is_active = (active_page == page_key)
                    button_type = "primary" if is_active else "secondary"
                    if st.button(
                        label,
                        key=f"nav_{page_key}",
                        type=button_type,
                        use_container_width=True,
                        disabled=is_nav_locked,
                    ):
                        if active_page != page_key:
                            SessionStateManager.navigate_to(page_key)
                            st.rerun()

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # D. Current Goal / Contextual Mode Card
        if active_page in ("SPEAKING", "READING", "LISTENING"):
            mode_labels = {
                "SPEAKING": ("Luyện Nói AI", "Chấm phát âm IPA, độ trôi chảy & gợi ý diễn đạt bản xứ."),
                "READING": ("IELTS Reading", "Hỗ trợ Full Test 40 câu / 60 phút & AI phân tích bẫy đề."),
                "LISTENING": ("IELTS Listening", "4 Recordings chuẩn Cambridge & AI giải thích Audioscript."),
            }
            mode_title, mode_desc = mode_labels[active_page]
            if sac:
                sac.alert(label=f"Chế độ {mode_title}:", description=mode_desc, color="info", icon="award")
            else:
                st.info(f"🏅 {mode_title}: {mode_desc}")
        else:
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
                    label="Mục tiêu ngữ pháp:",
                    description=target_display,
                    color="info",
                    icon="bullseye",
                )
            else:
                st.info(f"🎯 Mục tiêu: {target_display}")

        st.markdown("<div style='height: 20px;'></div>", unsafe_allow_html=True)

        # E. Logout Button
        if st.button("🚪 Đăng xuất", key="btn_logout", use_container_width=True):
            SessionStateManager.reset_all_user_session_state()
            st.rerun()

    # 5. Định tuyến màn hình nội dung chính (Main Content Routing)
    user_id = current_user.user_id or 1

    # Luồng Khảo sát Năng lực Đầu vào (Luồng 2 - REQ-02):
    # Nếu học viên mới chưa hoàn thành Diagnostic Test, bắt buộc hoàn thành bài 16 câu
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
        speaking_view = SpeakingView(
            speaking_controller=container.speaking_controller,
            speaking_service=container.speaking_service,
        )
        speaking_view.render(user_id=user_id)
    elif active_page == "READING":
        reading_view = ReadingView(reading_controller=container.reading_controller)
        reading_view.render(user_id=user_id)
    elif active_page == "LISTENING":
        listening_view = ListeningView(listening_controller=container.listening_controller)
        listening_view.render(user_id=user_id)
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

    # 6. Hiển thị Cửa sổ AI Chatbot Hỏi đáp nổi toàn cục trên các màn hình (ẩn ở CHAT và lúc đang làm bài thi Reading/Listening)
    hide_floating_chatbot = (
        active_page == "CHAT"
        or (active_page == "READING" and bool(st.session_state.get("reading_in_progress")))
        or (active_page == "LISTENING" and bool(st.session_state.get("listening_in_progress")))
    )
    if not hide_floating_chatbot:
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

    # Nạp dữ liệu đồ thị, điểm yếu và lộ trình thực tế của học viên
    from models.graph_models import KnowledgeGraph
    graph = KnowledgeGraph.create_default_8_node_graph()
    progress_map = {}
    learning_path = st.session_state.get("current_learning_path")
    target_node_id = st.session_state.get("selected_target_node_id", "N8")

    if getattr(container, "dashboard_controller", None):
        try:
            res_dash = container.dashboard_controller.get_dashboard_data(user_id)
            if res_dash.success and res_dash.data:
                if res_dash.data.knowledge_graph:
                    graph = res_dash.data.knowledge_graph
                progress_map = res_dash.data.progress_map or {}
                if res_dash.data.learning_path:
                    learning_path = res_dash.data.learning_path
                if res_dash.data.target_node_id:
                    target_node_id = res_dash.data.target_node_id
        except Exception:
            pass
    elif getattr(container, "progress_service", None):
        try:
            progress_map = container.progress_service.get_user_progress_map(user_id)
        except Exception:
            pass

    focus_node_id = getattr(learning_path, "focus_node_id", None)

    col_graph, col_inspector = st.columns([3.2, 2])
    with col_graph:
        with st.container(border=True):
            if "Lộ trình A*" in active_filter:
                dot_code = GraphVisualizer.build_graphviz_dot(
                    graph=graph,
                    progress_map=progress_map,
                    learning_path=learning_path,
                    target_node_id=target_node_id,
                    focus_node_id=focus_node_id,
                )
            elif "hổng kiến thức" in active_filter:
                weak_gaps = [
                    nid
                    for nid, prog in progress_map.items()
                    if getattr(prog, "is_unlocked", True) and prog.weakness_score > 3.5
                ]
                if progress_map and not weak_gaps:
                    st.success("🎉 Hiện tại bạn chưa có lỗ hổng kiến thức nào ở các chuyên đề đã mở khóa!")
                dot_code = GraphVisualizer.build_graphviz_dot(
                    graph=graph,
                    progress_map=progress_map,
                    learning_path=None,
                    target_node_id=target_node_id,
                    focus_node_id=focus_node_id,
                    only_weak_nodes=True,
                )
            else:
                dot_code = GraphVisualizer.build_graphviz_dot(
                    graph=graph,
                    progress_map=progress_map,
                    learning_path=None,
                    target_node_id=target_node_id,
                    focus_node_id=focus_node_id,
                )
            st.graphviz_chart(dot_code, use_container_width=True)
            GraphVisualizer.render_legend()
            st.caption("💡 Chọn một chuyên đề ở thanh bên phải để xem chi tiết điểm yếu, đặt làm mục tiêu hoặc vào luyện tập ngay.")

    with col_inspector:
        sel_node = st.session_state["selected_inspector_node"]
        node_info = topics_catalog.get(sel_node, {})
        with st.container(border=True):
            safe_node_name = html.escape(str(node_info.get("name", "")))
            safe_node_desc = html.escape(str(node_info.get("desc", "")))
            st.markdown(
                f"""
                <div style="font-size: 1.1rem; font-weight: 800; color: #1E3A8A; margin-bottom: 4px;">
                    {html.escape(str(sel_node))} • {safe_node_name}
                </div>
                <div style="font-size: 0.82rem; color: #64748B; margin-bottom: 12px;">
                    Cấp độ {node_info.get('tier', 1)} • {safe_node_desc}
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Đọc weakness và trạng thái khóa từ progress_map thực tế
            weakness_val = 5.0
            is_unlocked = True
            if sel_node in progress_map:
                p = progress_map[sel_node]
                weakness_val = p.weakness_score
                is_unlocked = getattr(p, "is_unlocked", True)

            m_pct = int(round((10.0 - weakness_val) * 10))
            c_m1, c_m2 = st.columns(2)
            with c_m1:
                st.metric("Điểm yếu (1.0 - 10.0)", f"{weakness_val:.2f}")
            with c_m2:
                st.metric("Độ vững kiến thức", f"{m_pct}%")

            st.progress(m_pct / 100.0)

            # Đọc quan hệ phụ thuộc DAG trực tiếp từ mô hình KnowledgeGraph
            all_graph_nodes = graph.get_all_nodes() if hasattr(graph, "get_all_nodes") else {}
            sel_graph_node = all_graph_nodes.get(sel_node)
            prereqs_list = list(sel_graph_node.prerequisite_ids) if sel_graph_node else []
            unlocks_list = sorted(
                nid
                for nid, node_obj in all_graph_nodes.items()
                if sel_node in (getattr(node_obj, "prerequisite_ids", None) or [])
            )
            prereqs_str = ", ".join(prereqs_list) if prereqs_list else "Không (Nút gốc nền tảng)"
            unlocks_str = ", ".join(unlocks_list) if unlocks_list else "Chuyên đề tổng hợp cuối"

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.markdown("<strong>Quan hệ phụ thuộc (DAG Edges):</strong>", unsafe_allow_html=True)
            st.markdown(f"• **Cần học trước (Prerequisites):** `{prereqs_str}`")
            st.markdown(f"• **Mở khóa tiếp theo (Unlocks):** `{unlocks_str}`")

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            if st.button(f"🎯 Đặt {sel_node} làm Chuyên đề Mục tiêu", key=f"btn_set_target_{sel_node}", use_container_width=True):
                st.session_state["selected_target_node_id"] = sel_node
                st.session_state["current_learning_path"] = None
                if container.navigation_controller:
                    res_nav = container.navigation_controller.select_target_topic(user_id=user_id, target_node_id=sel_node)
                    if res_nav.success and res_nav.data:
                        st.session_state["current_learning_path"] = res_nav.data
                st.session_state["flash_notice"] = ("success", f"Đã đặt {sel_node} làm mục tiêu chinh phục mới!")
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
