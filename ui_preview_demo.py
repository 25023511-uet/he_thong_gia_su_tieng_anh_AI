"""
PrepAI English - UI Redesign Interactive Preview (Demo Độc Lập)
Bản xem trước giao diện được thiết kế lại sử dụng kết hợp Streamlit + streamlit-antd-components (sac).
Đã cập nhật theo yêu cầu:
1. Chuyển toàn bộ màu tím sang bảng màu XANH ĐƠN SẮC (Monochrome Blue & Slate) chuẩn EdTech SaaS.
2. Bổ sung nút bấm & Modal tạo thêm câu hỏi thích ứng dựa theo AI (GenAI Exercise Generator).
3. Bổ sung Floating Chatbot Widget (Cửa sổ nổi tách liền với trang, giữ nguyên lịch sử khi chuyển trang).
4. Nâng cấp Đồ thị Tri thức DAG tương tác cao: chọn node xem chi tiết, lọc lộ trình A*, hiệu ứng trực quan.
Chạy lệnh: streamlit run ui_preview_demo.py
"""

from __future__ import annotations

import time
from typing import Any, Dict, List
import streamlit as st
try:
    import streamlit_antd_components as sac
except ImportError:
    sac = None

# 1. Cấu hình trang Streamlit
st.set_page_config(
    page_title="[PREVIEW] PrepAI English – Giao diện Xanh Đơn sắc & Chatbot Nổi",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Khởi tạo trạng thái phiên (Session State) để giữ nguyên dữ liệu khi chuyển trang
if "demo_view" not in st.session_state:
    st.session_state["demo_view"] = "DASHBOARD"
if "demo_target" not in st.session_state:
    st.session_state["demo_target"] = "N8"
if "demo_focus" not in st.session_state:
    st.session_state["demo_focus"] = "N2"
if "demo_quiz_submitted" not in st.session_state:
    st.session_state["demo_quiz_submitted"] = False
if "demo_show_ai_tutor" not in st.session_state:
    st.session_state["demo_show_ai_tutor"] = False
if "selected_inspector_node" not in st.session_state:
    st.session_state["selected_inspector_node"] = "N2"
if "graph_view_filter" not in st.session_state:
    st.session_state["graph_view_filter"] = "Lộ trình A* tối ưu"
if "ai_generated_batch_count" not in st.session_state:
    st.session_state["ai_generated_batch_count"] = 0

# Lịch sử Chatbot nổi (Persist across page navigation)
if "chatbot_messages" not in st.session_state:
    st.session_state["chatbot_messages"] = [
        {
            "role": "assistant",
            "content": "👋 Xin chào **Nguyễn Văn An**! Tôi là **Gia sư Ngữ pháp AI của PrepAI**.\n\nBạn có thắc mắc gì về cấu trúc câu, các thì, trợ động từ hay câu bị động, hãy gửi câu hỏi cho tôi ở đây nhé!",
            "time": "Vừa xong",
        }
    ]

# Danh mục 8 Chuyên đề kiến thức chuẩn hóa
TOPICS_DATA: Dict[str, Dict[str, Any]] = {
    "N1": {
        "name": "Động từ 'To Be' (am/is/are)",
        "tier": 1,
        "weakness": 1.20,
        "status": "MASTERED",
        "desc": "Cấu trúc to be cơ bản ở hiện tại và quá khứ đơn.",
        "prereqs": [],
        "unlocks": ["N4", "N5", "N8"],
    },
    "N2": {
        "name": "Trợ động từ (Do/Does/Did)",
        "tier": 1,
        "weakness": 6.50,
        "status": "FOCUS",
        "desc": "Cách dùng trợ động từ trong câu hỏi và thể phủ định.",
        "prereqs": [],
        "unlocks": ["N4", "N6"],
    },
    "N3": {
        "name": "Động từ Bất quy tắc & V3/V-ed",
        "tier": 1,
        "weakness": 4.80,
        "status": "IN_PROGRESS",
        "desc": "Bảng động từ bất quy tắc và dạng quá khứ phân từ.",
        "prereqs": [],
        "unlocks": ["N6", "N7", "N8"],
    },
    "N4": {
        "name": "Thì Hiện tại đơn (Present Simple)",
        "tier": 2,
        "weakness": 3.20,
        "status": "MASTERED",
        "desc": "Hòa hợp chủ ngữ - động từ, thói quen và chân lý.",
        "prereqs": ["N1", "N2"],
        "unlocks": ["N7"],
    },
    "N5": {
        "name": "Thì Hiện tại tiếp diễn (Present Continuous)",
        "tier": 2,
        "weakness": 5.80,
        "status": "LOCKED",
        "desc": "Cấu trúc S + be + V-ing diễn tả hành động đang diễn ra.",
        "prereqs": ["N1"],
        "unlocks": [],
    },
    "N6": {
        "name": "Thì Quá khứ đơn (Past Simple)",
        "tier": 2,
        "weakness": 6.20,
        "status": "LOCKED",
        "desc": "Cấu trúc S + V2/V-ed với trợ động từ Did trong quá khứ.",
        "prereqs": ["N2", "N3"],
        "unlocks": [],
    },
    "N7": {
        "name": "Thì Hiện tại hoàn thành (Present Perfect)",
        "tier": 3,
        "weakness": 7.50,
        "status": "LOCKED",
        "desc": "Cấu trúc S + have/has + V3 diễn tả trải nghiệm kéo dài.",
        "prereqs": ["N3", "N4"],
        "unlocks": [],
    },
    "N8": {
        "name": "Câu bị động cơ bản (Passive Voice)",
        "tier": 3,
        "weakness": 8.00,
        "status": "TARGET",
        "desc": "Cấu trúc S + be + V3 chuyển đổi chủ động sang bị động.",
        "prereqs": ["N1", "N3"],
        "unlocks": [],
    },
}

# 3. Tiêm CSS Tùy biến XANH ĐƠN SẮC & CỬA SỔ CHATBOT NỔI (MONOCHROME BLUE & SLATE)
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0F172A;
    }

    /* Primary Buttons - Chuẩn Xanh Đơn sắc (Monochrome Blue) */
    button[kind="primary"], .stButton > button[type="primary"] {
        background-color: #2563EB !important;
        border-color: #1D4ED8 !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border-radius: 8px !important;
        transition: all 0.2s ease !important;
    }
    button[kind="primary"]:hover, .stButton > button[type="primary"]:hover {
        background-color: #1D4ED8 !important;
        border-color: #1E40AF !important;
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25) !important;
    }

    /* Top Preview Notification Banner - Xanh Đơn sắc */
    .preview-header-bar-blue {
        background: linear-gradient(135deg, #1E3A8A 0%, #1D4ED8 50%, #2563EB 100%);
        color: #FFFFFF;
        padding: 12px 20px;
        border-radius: 12px;
        margin-bottom: 20px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 4px 14px rgba(30, 58, 138, 0.2);
    }
    .preview-badge-blue {
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.3);
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    /* KPI Metric Cards */
    .metric-box-blue {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px 18px;
        transition: all 0.2s ease;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .metric-box-blue:hover {
        border-color: #93C5FD;
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(37, 99, 235, 0.08);
    }
    .metric-label-blue {
        font-size: 0.75rem;
        color: #64748B;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .metric-value-blue {
        font-size: 1.75rem;
        font-weight: 800;
        color: #0F172A;
        margin-top: 4px;
        font-feature-settings: "tnum";
    }

    /* Hero Recommendation Card - Xanh Đơn sắc */
    .hero-rec-blue {
        background: linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 100%);
        border: 1.5px solid #BFDBFE;
        border-radius: 14px;
        padding: 22px 24px;
        margin-bottom: 20px;
        position: relative;
        overflow: hidden;
    }
    .hero-rec-blue::before {
        content: "";
        position: absolute;
        top: 0; left: 0; width: 6px; height: 100%;
        background: #2563EB;
    }

    /* Topic Card v2 - Xanh Đơn sắc */
    .topic-card-v2-blue {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px;
        height: 100%;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
        cursor: pointer;
    }
    .topic-card-v2-blue:hover {
        border-color: #2563EB;
        box-shadow: 0 8px 20px rgba(37, 99, 235, 0.1);
        transform: translateY(-3px);
    }
    .topic-card-focus-blue {
        border: 2px solid #2563EB !important;
        background: #F8FAFC;
        box-shadow: 0 0 0 4px rgba(37, 99, 235, 0.12) !important;
    }

    /* AI Tutor Card - Xanh Đơn sắc (Tránh hoàn toàn màu tím) */
    .ai-tutor-box-blue {
        background: #F0F9FF;
        border: 1.5px solid #BAE6FD;
        border-radius: 14px;
        padding: 20px;
        margin-top: 16px;
    }
    .ai-tutor-badge-blue {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #E0F2FE;
        color: #0369A1;
        font-weight: 700;
        font-size: 0.8rem;
        padding: 4px 12px;
        border-radius: 9999px;
        margin-bottom: 12px;
    }

    /* FLOATING CHATBOT BUTTON VÀ KHUNG CỬA SỔ NỔI */
    div[data-testid="stPopover"] {
        position: fixed !important;
        bottom: 24px !important;
        right: 28px !important;
        z-index: 999999 !important;
    }
    div[data-testid="stPopover"] > button {
        background: #2563EB !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 9999px !important;
        padding: 14px 22px !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        box-shadow: 0 8px 24px rgba(37, 99, 235, 0.35) !important;
        transition: all 0.2s ease !important;
    }
    div[data-testid="stPopover"] > button:hover {
        background: #1D4ED8 !important;
        transform: scale(1.05) !important;
        box-shadow: 0 12px 28px rgba(37, 99, 235, 0.45) !important;
    }

    /* Chat bubble style inside floating window */
    .chat-bubble-user {
        background: #2563EB;
        color: white;
        padding: 10px 14px;
        border-radius: 14px 14px 2px 14px;
        margin: 6px 0;
        font-size: 0.88rem;
        max-width: 85%;
        margin-left: auto;
    }
    .chat-bubble-ai {
        background: #F1F5F9;
        color: #0F172A;
        padding: 12px 16px;
        border-radius: 14px 14px 14px 2px;
        margin: 6px 0;
        font-size: 0.88rem;
        max-width: 90%;
        line-height: 1.5;
        border: 1px solid #E2E8F0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 4. Top Banner Chế độ Xem trước (Xanh đơn sắc)
st.markdown(
    """
    <div class="preview-header-bar-blue">
        <div style="font-weight: 800; font-size: 1.05rem; display: flex; align-items: center; gap: 10px;">
            <span>🎓</span>
            <span>PrepAI Preview • Tone Xanh Đơn Sắc • Đồ thị Tương tác • AI Chatbot Nổi</span>
        </div>
        <div class="preview-badge-blue">Prototype Demo • ui_preview_demo.py</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# 5. SIDEBAR NAVIGATION với Ant Design Menu
with st.sidebar:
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

    # Hồ sơ học viên
    st.markdown(
        """
        <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 12px; margin-bottom: 16px;">
            <div style="font-size: 0.75rem; color: #64748B; font-weight: 600;">HỌC VIÊN HIỆN TẠI</div>
            <div style="font-size: 0.95rem; font-weight: 700; color: #0F172A;">👤 Nguyễn Văn An</div>
            <div style="font-size: 0.75rem; color: #16A34A; font-weight: 600; margin-top: 2px;">● Đang trực tuyến</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Menu điều hướng chính sử dụng màu Xanh #2563EB
    st.markdown("<div style='font-size: 0.75rem; font-weight: 700; color: #64748B; text-transform: uppercase; margin-bottom: 6px;'>Phân hệ học tập</div>", unsafe_allow_html=True)
    
    if sac:
        selected_menu = sac.menu(
            items=[
                sac.MenuItem("Tổng quan & Lộ trình", icon="compass", tag="Live"),
                sac.MenuItem("Phòng Luyện tập Thích ứng", icon="pencil-square", tag="5 câu"),
                sac.MenuItem("Đồ thị Tri thức DAG (Tương tác)", icon="diagram-3"),
            ],
            index=0 if st.session_state["demo_view"] == "DASHBOARD" else (1 if st.session_state["demo_view"] == "QUIZ" else 2),
            color="#2563EB",
        )
        if selected_menu == "Tổng quan & Lộ trình":
            st.session_state["demo_view"] = "DASHBOARD"
        elif selected_menu == "Phòng Luyện tập Thích ứng":
            st.session_state["demo_view"] = "QUIZ"
        elif selected_menu == "Đồ thị Tri thức DAG (Tương tác)":
            st.session_state["demo_view"] = "KNOWLEDGE_GRAPH"
    else:
        m = st.radio("Menu:", ["Tổng quan & Lộ trình", "Phòng Luyện tập Thích ứng", "Đồ thị Tri thức DAG (Tương tác)"])
        if m == "Tổng quan & Lộ trình":
            st.session_state["demo_view"] = "DASHBOARD"
        elif m == "Phòng Luyện tập Thích ứng":
            st.session_state["demo_view"] = "QUIZ"
        else:
            st.session_state["demo_view"] = "KNOWLEDGE_GRAPH"

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    if sac:
        sac.alert(
            label="Mục tiêu chinh phục:",
            description="N8 • Câu bị động cơ bản (Passive Voice)",
            color="info",
            icon="bullseye",
        )
    else:
        st.info("Mục tiêu: N8 • Câu bị động")


# -------------------------------------------------------------------------------------------------
# 6. MÀN HÌNH 1: DASHBOARD & LỘ TRÌNH (TONE XANH ĐƠN SẮC & NÚT TẠO CÂU HỎI AI)
# -------------------------------------------------------------------------------------------------
if st.session_state["demo_view"] == "DASHBOARD":
    # A. 4 Thẻ KPI thống kê
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(
            """
            <div class="metric-box-blue">
                <div class="metric-label-blue">Độ thành thạo trung bình</div>
                <div class="metric-value-blue" style="color: #2563EB;">68%</div>
                <div style="font-size: 0.75rem; color: #16A34A; margin-top: 4px; font-weight: 600;">↑ Tăng 12% so với đầu vào</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="metric-box-blue">
                <div class="metric-label-blue">Chuyên đề thành thạo</div>
                <div class="metric-value-blue" style="color: #16A34A;">3 / 8</div>
                <div style="font-size: 0.75rem; color: #64748B; margin-top: 4px;">Điểm yếu ≤ 3.50 (Vững)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="metric-box-blue">
                <div class="metric-label-blue">Trọng tâm cần bù đắp (Focus)</div>
                <div class="metric-value-blue" style="color: #D97706;">N2</div>
                <div style="font-size: 0.75rem; color: #D97706; margin-top: 4px; font-weight: 600;">Điểm yếu: 6.50 (Cần ôn)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            """
            <div class="metric-box-blue">
                <div class="metric-label-blue">Mục tiêu đích đến (Target)</div>
                <div class="metric-value-blue" style="color: #0284C7;">N8</div>
                <div style="font-size: 0.75rem; color: #64748B; margin-top: 4px;">Khoảng cách A*: 2 chặng</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    # B. Hero Recommendation Card
    st.markdown(
        """
        <div class="hero-rec-blue">
            <span style="background: #DBEAFE; color: #1E40AF; font-size: 0.75rem; font-weight: 700; padding: 4px 10px; border-radius: 6px; text-transform: uppercase;">
                ⚡ GỢI Ý LỘ TRÌNH THÍCH ỨNG TỐI ƯU (A* SEARCH)
            </span>
            <h3 style="margin: 10px 0 6px 0; font-size: 1.3rem; font-weight: 800; color: #0F172A;">
                Chinh phục bước đệm <span style="color: #2563EB;">N2 • Trợ động từ</span> để mở khóa mục tiêu <span style="color: #0284C7;">N8 • Câu bị động</span>!
            </h3>
            <p style="margin: 0; color: #475569; font-size: 0.95rem; max-width: 820px; line-height: 1.6;">
                Hệ thống phát hiện bạn còn nhầm lẫn cách chia trợ động từ <em>(Do / Does / Did)</em>. 
                Hoàn thành nhanh <strong>5 câu bài tập ngắn (~3 phút)</strong> để lấp ngay lỗ hổng này.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # C. Cụm nút hành động & TÍNH NĂNG SINH CÂU HỎI BẰNG AI (GenAI Exercise Generator)
    col_act1, col_act2, _ = st.columns([1.6, 2.2, 2.2])
    with col_act1:
        if st.button("🚀 Vào Luyện tập N2 Ngay (5 câu)", type="primary", use_container_width=True):
            st.session_state["demo_view"] = "QUIZ"
            st.rerun()

    with col_act2:
        # Nút sinh câu hỏi AI theo REQ.md
        with st.popover("✨ Sinh thêm câu hỏi bằng AI (GenAI)", use_container_width=True):
            st.markdown("<strong style='font-size: 0.95rem; color: #0F172A;'>🤖 Máy sinh bài tập thích ứng AI</strong>", unsafe_allow_html=True)
            st.caption("AI tự động thiết kế câu hỏi trắc nghiệm dựa theo mức độ điểm yếu hiện tại của bạn.")

            sel_node = st.selectbox(
                "Chọn chuyên đề cần luyện:",
                options=list(TOPICS_DATA.keys()),
                index=1,
                format_func=lambda x: f"{x} • {TOPICS_DATA[x]['name']}",
            )
            q_count = st.slider("Số lượng câu hỏi muốn sinh:", min_value=3, max_value=10, value=5)
            difficulty_note = "Tự động phân hóa theo điểm yếu hiện tại (6.50 - Mức trung bình)"

            st.info(f"💡 Cấu hình: {sel_node} | {q_count} câu hỏi | {difficulty_note}")

            if st.button("⚡ Bắt đầu tạo bộ đề mới với AI", type="primary", use_container_width=True):
                with st.spinner("Đang kết nối LLM Adapter và phân tích lỗ hổng kiến thức..."):
                    time.sleep(1.0)
                st.session_state["ai_generated_batch_count"] += 1
                st.session_state["demo_view"] = "QUIZ"
                st.session_state["demo_quiz_submitted"] = False
                st.session_state["demo_show_ai_tutor"] = False
                st.success(f"Đã sinh thành công {q_count} câu hỏi mới cho {sel_node}! Đang chuyển hướng...")
                time.sleep(0.5)
                st.rerun()

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    # D. Segmented View Switcher với Ant Design
    st.markdown("<div style='font-size: 1.05rem; font-weight: 700; margin-bottom: 8px;'>Tiến trình & Danh mục 8 Chuyên đề</div>", unsafe_allow_html=True)
    if sac:
        view_submode = sac.segmented(
            items=[
                sac.SegmentedItem(label="Lộ trình thích ứng (Steps Timeline)", icon="signpost-2"),
                sac.SegmentedItem(label="Bản đồ 8 Chuyên đề Phân cấp (Grid Cards)", icon="grid-3x3-gap"),
            ],
            align="start",
            size="md",
            color="#2563EB",
        )
    else:
        view_submode = st.radio("Chế độ:", ["Lộ trình thích ứng (Steps Timeline)", "Bản đồ 8 Chuyên đề Phân cấp (Grid Cards)"], horizontal=True)

    if view_submode == "Lộ trình thích ứng (Steps Timeline)":
        with st.container(border=True):
            st.markdown(
                """
                <div style="margin-bottom: 14px;">
                    <strong style="color: #0F172A; font-size: 0.95rem;">Các chặng dẫn đến N8 (Câu bị động):</strong>
                    <span style="font-size: 0.85rem; color: #64748B;"> — Sắp xếp theo thuật toán A* và cây phụ thuộc DAG</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if sac:
                sac.steps(
                    items=[
                        sac.StepsItem(title="N1 • Động từ To Be", subtitle="Điểm yếu: 1.20", description="Đã thành thạo (Mở khóa)", icon="check-circle-fill"),
                        sac.StepsItem(title="N2 • Trợ động từ", subtitle="Điểm yếu: 6.50", description="⚡ Trọng tâm đang học (Focus)", icon="lightning-charge-fill"),
                        sac.StepsItem(title="N3 • Động từ Bất quy tắc", subtitle="Điểm yếu: 4.80", description="Chặng kế tiếp cần đạt", icon="clock"),
                        sac.StepsItem(title="N8 • Câu bị động cơ bản", subtitle="Mục tiêu đích", description="Khóa (Cần vượt qua N2 & N3)", icon="lock-fill"),
                    ],
                    index=1,
                    color="#2563EB",
                    direction="horizontal",
                )
            else:
                st.info("N1 (Thành thạo) ➔ N2 (Trọng tâm Focus) ➔ N3 (Kế tiếp) ➔ N8 (Mục tiêu)")

    else:
        col_t1, col_t2, col_t3 = st.columns(3)
        with col_t1:
            st.markdown("<div style='font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase;'>Cấp 1 • Nền tảng gốc</div>", unsafe_allow_html=True)
            for nid in ["N1", "N2", "N3"]:
                info = TOPICS_DATA[nid]
                is_focus = (nid == "N2")
                focus_class = "topic-card-focus-blue" if is_focus else ""
                mastery = int((10.0 - info["weakness"]) * 10)
                st.markdown(
                    f"""
                    <div class="topic-card-v2-blue {focus_class}" style="margin-top: 10px;">
                        <div>
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <strong style="font-size: 0.95rem; color: #0F172A;">{nid}. {info['name']}</strong>
                                <span style="font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: {'#DCFCE7' if info['weakness']<=3.5 else '#EFF6FF'}; color: {'#15803D' if info['weakness']<=3.5 else '#1D4ED8'};">
                                    {'Thành thạo' if info['weakness']<=3.5 else ('Trọng tâm' if is_focus else 'Đang học')}
                                </span>
                            </div>
                            <div style="font-size: 0.75rem; color: #64748B; margin-top: 6px;">Độ vững: <strong>{mastery}%</strong> (Điểm yếu: {info['weakness']:.2f})</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if is_focus:
                    if st.button("✍️ Ôn tập N2 ngay", key=f"btn_card_{nid}", type="primary", use_container_width=True):
                        st.session_state["demo_view"] = "QUIZ"
                        st.rerun()

        with col_t2:
            st.markdown("<div style='font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase;'>Cấp 2 • Ứng dụng</div>", unsafe_allow_html=True)
            for nid in ["N4", "N5", "N6"]:
                info = TOPICS_DATA[nid]
                mastery = int((10.0 - info["weakness"]) * 10)
                st.markdown(
                    f"""
                    <div class="topic-card-v2-blue" style="margin-top: 10px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <strong style="font-size: 0.95rem; color: #0F172A;">{nid}. {info['name']}</strong>
                            <span style="font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: #F1F5F9; color: #475569;">
                                {'Đã mở khóa' if info['weakness']<=3.5 else 'Khóa'}
                            </span>
                        </div>
                        <div style="font-size: 0.75rem; color: #64748B; margin-top: 6px;">Độ vững: <strong>{mastery}%</strong></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        with col_t3:
            st.markdown("<div style='font-size: 0.85rem; font-weight: 700; color: #64748B; text-transform: uppercase;'>Cấp 3 • Phức hợp</div>", unsafe_allow_html=True)
            for nid in ["N7", "N8"]:
                info = TOPICS_DATA[nid]
                mastery = int((10.0 - info["weakness"]) * 10)
                is_target = (nid == "N8")
                st.markdown(
                    f"""
                    <div class="topic-card-v2-blue" style="margin-top: 10px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <strong style="font-size: 0.95rem; color: #0F172A;">{nid}. {info['name']}</strong>
                            <span style="font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: {'#DBEAFE' if is_target else '#F1F5F9'}; color: {'#1E40AF' if is_target else '#475569'};">
                                {'🎯 Mục tiêu đích' if is_target else 'Khóa'}
                            </span>
                        </div>
                        <div style="font-size: 0.75rem; color: #64748B; margin-top: 6px;">Độ vững: <strong>{mastery}%</strong></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# -------------------------------------------------------------------------------------------------
# 7. MÀN HÌNH 2: PHÒNG LUYỆN TẬP & GIA SƯ AI
# -------------------------------------------------------------------------------------------------
elif st.session_state["demo_view"] == "QUIZ":
    col_q_title, col_q_btn = st.columns([3, 1.5])
    with col_q_title:
        st.markdown(
            """
            <div>
                <h2 style="margin: 0; font-size: 1.45rem; font-weight: 800; color: #0F172A;">
                    ✍️ Bài Luyện tập Củng cố: N2 • Trợ động từ (Do / Does / Did)
                </h2>
                <div style="font-size: 0.88rem; color: #64748B; margin-top: 4px;">
                    5 câu trắc nghiệm thích ứng • Nhận diện lỗi sai và hướng dẫn qua Gia sư AI.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_q_btn:
        if st.button("✨ AI Sinh thêm đề mới", type="secondary", use_container_width=True):
            with st.spinner("🤖 Gia sư AI đang sinh 5 câu hỏi mới..."):
                time.sleep(1.0)
            st.session_state["demo_quiz_submitted"] = False
            st.session_state["demo_show_ai_tutor"] = False
            st.success("Đã nạp 5 câu hỏi mới được cá nhân hóa thành công!")
            st.rerun()

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(
            """
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <span style="font-weight: 700; color: #2563EB; font-size: 0.85rem;">CÂU HỎI 1 / 5</span>
                <span style="font-size: 0.75rem; background: #F1F5F9; color: #475569; padding: 2px 8px; border-radius: 4px; font-weight: 600;">Cơ bản • N2</span>
            </div>
            <div style="font-size: 1.15rem; font-weight: 700; color: #0F172A; margin-bottom: 16px;">
                Where _____ your brother usually go on Sunday mornings?
            </div>
            """,
            unsafe_allow_html=True,
        )

        user_choice = st.radio(
            "Chọn đáp án đúng nhất:",
            options=["A. do", "B. does", "C. is", "D. are"],
            index=0 if not st.session_state["demo_quiz_submitted"] else 0,
            key="demo_radio_q1_blue",
        )

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        if not st.session_state["demo_quiz_submitted"]:
            if st.button("📤 Nộp bài kiểm tra", type="primary", use_container_width=False):
                st.session_state["demo_quiz_submitted"] = True
                st.rerun()
        else:
            if sac:
                sac.alert(
                    label="Kết quả: Câu trả lời chưa chính xác!",
                    description="Bạn đã chọn: A (do) • Đáp án chính xác là: B (does)",
                    color="warning",
                    icon="exclamation-circle-fill",
                )
            else:
                st.warning("Bạn đã chọn: A (do) • Đáp án đúng là: B (does)")

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            col_tutor_btn, _ = st.columns([2.2, 3])
            with col_tutor_btn:
                if st.button("💡 Hỏi Gia sư AI vì sao tôi sai?", type="primary", use_container_width=True):
                    st.session_state["demo_show_ai_tutor"] = True
                    st.rerun()

            if st.session_state["demo_show_ai_tutor"]:
                st.markdown(
                    """
                    <div class="ai-tutor-box-blue">
                        <div class="ai-tutor-badge-blue">
                            ✨ Gia sư AI PrepAI • Phân tích Cá nhân hóa
                        </div>
                        <div style="font-size: 1.05rem; font-weight: 700; color: #0369A1; margin-bottom: 8px;">
                            Giải thích chi tiết vì sao chọn "A. do" là chưa đúng:
                        </div>
                        <div style="color: #1E293B; font-size: 0.95rem; line-height: 1.65;">
                            <strong>1. Vì sao lựa chọn của bạn chưa chính xác:</strong><br>
                            Chủ ngữ trong câu là <em>'your brother'</em> (anh/em trai của bạn) - danh từ số ít, tương đương ngôi thứ ba <em>(He)</em>. Trong thì Hiện tại đơn với câu hỏi cho ngôi thứ ba số ít, trợ động từ bắt buộc là <strong>Does</strong>.<br><br>
                            <strong>2. Quy tắc ngữ pháp chuẩn:</strong><br>
                            • Chủ ngữ số ít <em>(He, She, It, Danh từ số ít)</em> ➜ Dùng <strong>Does / Doesn't</strong><br>
                            • Chủ ngữ số nhiều <em>(I, You, We, They, Danh từ số nhiều)</em> ➜ Dùng <strong>Do / Don't</strong><br><br>
                            <strong>3. Mẹo làm bài nhanh (Rule of Thumb):</strong><br>
                            Nhìn ngay danh từ sau <em>'your'</em>: từ <em>'brother'</em> không có đuôi -s (số ít) ➜ chọn ngay <strong>Does</strong>!
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
            col_reset, col_back = st.columns([2, 3])
            with col_reset:
                if st.button("🔄 Làm bài tập khác", use_container_width=True):
                    st.session_state["demo_quiz_submitted"] = False
                    st.session_state["demo_show_ai_tutor"] = False
                    st.rerun()
            with col_back:
                if st.button("🏠 Quay lại Dashboard Lộ trình", use_container_width=True):
                    st.session_state["demo_view"] = "DASHBOARD"
                    st.rerun()


# -------------------------------------------------------------------------------------------------
# 8. MÀN HÌNH 3: ĐỒ THỊ TRI THỨC DAG TƯƠNG TÁC
# -------------------------------------------------------------------------------------------------
elif st.session_state["demo_view"] == "KNOWLEDGE_GRAPH":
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

    col_filter, col_select_node = st.columns([2, 2])
    with col_filter:
        st.markdown("<strong style='font-size: 0.85rem; color: #475569;'>Chế độ hiển thị đồ thị:</strong>", unsafe_allow_html=True)
        if sac:
            graph_mode = sac.segmented(
                items=[
                    sac.SegmentedItem(label="Lộ trình A* tối ưu (Active Path)", icon="arrow-right-circle"),
                    sac.SegmentedItem(label="Toàn bộ 8 Chuyên đề (Full DAG)", icon="diagram-3"),
                    sac.SegmentedItem(label="Chỉ các nút hổng kiến thức", icon="exclamation-triangle"),
                ],
                align="start",
                size="sm",
                color="#2563EB",
            )
            st.session_state["graph_view_filter"] = graph_mode
        else:
            st.session_state["graph_view_filter"] = st.radio("Chế độ lọc:", ["Lộ trình A* tối ưu", "Toàn bộ 8 Chuyên đề", "Chỉ các nút hổng kiến thức"])

    with col_select_node:
        st.markdown("<strong style='font-size: 0.85rem; color: #475569;'>Khám phá chi tiết chuyên đề:</strong>", unsafe_allow_html=True)
        node_keys = list(TOPICS_DATA.keys())
        inspector_node = st.selectbox(
            "Chọn nút để tương tác:",
            options=node_keys,
            index=node_keys.index(st.session_state["selected_inspector_node"]),
            format_func=lambda x: f"{x} • {TOPICS_DATA[x]['name']} ({TOPICS_DATA[x]['weakness']:.2f})",
            label_visibility="collapsed",
        )
        st.session_state["selected_inspector_node"] = inspector_node

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    col_graph, col_inspector = st.columns([3.2, 2])

    with col_graph:
        with st.container(border=True):
            if "Lộ trình A*" in st.session_state["graph_view_filter"]:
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
            elif "hổng kiến thức" in st.session_state["graph_view_filter"]:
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
        node_info = TOPICS_DATA[st.session_state["selected_inspector_node"]]
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="font-size: 1.1rem; font-weight: 800; color: #1E3A8A; margin-bottom: 4px;">
                    {st.session_state['selected_inspector_node']} • {node_info['name']}
                </div>
                <div style="font-size: 0.82rem; color: #64748B; margin-bottom: 12px;">
                    Cấp độ {node_info['tier']} • {node_info['desc']}
                </div>
                """,
                unsafe_allow_html=True,
            )

            m_pct = int((10.0 - node_info["weakness"]) * 10)
            col_m1, col_m2 = st.columns(2)
            with col_m1:
                st.metric("Điểm yếu (1.0 - 10.0)", f"{node_info['weakness']:.2f}")
            with col_m2:
                st.metric("Độ vững kiến thức", f"{m_pct}%")

            st.progress(m_pct / 100.0)

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            st.markdown("<strong>Quan hệ phụ thuộc (DAG Edges):</strong>", unsafe_allow_html=True)

            prereqs_str = ", ".join(node_info["prereqs"]) if node_info["prereqs"] else "Không (Nút gốc nền tảng)"
            unlocks_str = ", ".join(node_info["unlocks"]) if node_info["unlocks"] else "Chuyên đề tổng hợp cuối"

            st.markdown(f"• **Cần học trước (Prerequisites):** `{prereqs_str}`")
            st.markdown(f"• **Mở khóa tiếp theo (Unlocks):** `{unlocks_str}`")

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            if st.button(f"🎯 Đặt {st.session_state['selected_inspector_node']} làm Chuyên đề Mục tiêu", use_container_width=True):
                st.session_state["demo_target"] = st.session_state["selected_inspector_node"]
                st.success(f"Đã cập nhật mục tiêu sang {st.session_state['selected_inspector_node']}!")
                st.rerun()

            if st.button(f"✍️ Ôn tập {st.session_state['selected_inspector_node']} ngay", type="primary", use_container_width=True):
                st.session_state["demo_view"] = "QUIZ"
                st.rerun()


# -------------------------------------------------------------------------------------------------
# 9. GIAO DIỆN CHATBOT VỚI CỬA SỔ NỔI TÁCH LIỀN VỚI TRANG (FLOATING Q&A CHATBOT WIDGET)
# -------------------------------------------------------------------------------------------------
with st.popover("💬 Hỏi đáp Gia sư AI (Q&A)", use_container_width=False):
    st.markdown(
        """
        <div style="border-bottom: 1px solid #E2E8F0; padding-bottom: 8px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center;">
            <div>
                <strong style="color: #1E3A8A; font-size: 1rem;">🤖 Gia sư AI – Hỏi đáp Ngữ pháp 24/7</strong>
                <div style="font-size: 0.75rem; color: #16A34A; font-weight: 600;">● Đang trực tuyến • Sẵn sàng giải đáp</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    chat_container = st.container(height=320)
    with chat_container:
        for msg in st.session_state["chatbot_messages"]:
            if msg["role"] == "user":
                st.markdown(f"<div class='chat-bubble-user'>👤 {msg['content']}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='chat-bubble-ai'>🤖 {msg['content']}</div>", unsafe_allow_html=True)

    st.markdown("<div style='font-size: 0.75rem; font-weight: 700; color: #64748B; margin-top: 8px;'>Gợi ý câu hỏi nhanh:</div>", unsafe_allow_html=True)
    c_q1, c_q2 = st.columns(2)
    with c_q1:
        if st.button("💡 Mẹo nhớ Do vs Does?", key="btn_chip_1", use_container_width=True):
            user_msg = "Chỉ cho mình mẹo nhớ nhanh khi nào dùng Do và Does với?"
            st.session_state["chatbot_messages"].append({"role": "user", "content": user_msg})
            ai_reply = (
                "**Mẹo siêu dễ nhớ nhé:**\n\n"
                "• **Does** có chữ cái kết thúc là **-es** ➜ Luôn đi với các chủ ngữ số ít: *He, She, It, một người/một vật*.\n"
                "• **Do** không có đuôi -es ➜ Đi với chủ ngữ số nhiều: *I, You, We, They, từ 2 người trở lên*.\n\n"
                "👉 *Ví dụ:* 'My dog **does**' (1 con chó) nhưng 'My dogs **do**' (nhiều con chó)!"
            )
            st.session_state["chatbot_messages"].append({"role": "assistant", "content": ai_reply})
            st.rerun()

    with c_q2:
        if st.button("❓ Cấu trúc Bị động N8?", key="btn_chip_2", use_container_width=True):
            user_msg = "Cấu trúc cơ bản của câu Bị động (Passive Voice) là gì?"
            st.session_state["chatbot_messages"].append({"role": "user", "content": user_msg})
            ai_reply = (
                "**Công thức cốt lõi của Câu Bị động:**\n\n"
                "$$\\text{S} + \\text{be (chia theo thì)} + \\text{V3/V-ed} + (\\text{by O})$$\n\n"
                "• *Hiện tại đơn:* S + am/is/are + V3\n"
                "• *Quá khứ đơn:* S + was/were + V3\n"
                "• *Hiện tại hoàn thành:* S + have/has been + V3"
            )
            st.session_state["chatbot_messages"].append({"role": "assistant", "content": ai_reply})
            st.rerun()

    user_input = st.chat_input("Nhập câu hỏi ngữ pháp của bạn...", key="floating_chat_input")
    if user_input and user_input.strip():
        st.session_state["chatbot_messages"].append({"role": "user", "content": user_input.strip()})
        ai_response = (
            f"Cảm ơn bạn đã hỏi về *'{user_input.strip()}'*!\n\n"
            "Trong ngữ pháp tiếng Anh, điều quan trọng nhất là bạn cần xác định:\n"
            "1. **Chủ ngữ là số ít hay số nhiều?**\n"
            "2. **Hành động diễn ra ở mốc thời gian nào** (hiện tại, quá khứ, hay trải nghiệm hoàn thành)?\n\n"
            "Nếu bạn đang luyện tập chuyên đề **N2 (Trợ động từ)** hoặc **N8 (Câu bị động)**, hãy lưu ý sự hòa hợp giữa động từ To Be và chủ ngữ nhé!"
        )
        st.session_state["chatbot_messages"].append({"role": "assistant", "content": ai_response})
        st.rerun()
