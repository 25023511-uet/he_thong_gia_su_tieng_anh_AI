"""
Auth View Module (PrepAI English)
Màn hình Đăng nhập / Đăng ký tài khoản học viên
"""

from __future__ import annotations

from typing import Any, Optional

import streamlit as st

from models.enums import UserRole
from models.user import User
from ui.state_manager import SessionStateManager


class AuthView:
    """
    Giao diện Xác thực người dùng (Đăng nhập / Đăng ký).
    Tuân thủ phân tầng nghiêm ngặt: chỉ gọi AuthController và cập nhật SessionStateManager.
    """

    def __init__(self, auth_controller: Optional[Any] = None) -> None:
        self.auth_controller = auth_controller

    def render(self) -> None:
        """Render giao diện đăng nhập / đăng ký chính giữa màn hình"""
        _, col_center, _ = st.columns([1, 1.4, 1])

        with col_center:
            st.markdown(
                """
                <div style="text-align: center; margin-bottom: 24px; padding-top: 20px;">
                    <div style="font-size: 2.2rem; font-weight: 800; color: #1D4ED8; letter-spacing: -0.03em;">
                        🎓 PrepAI English
                    </div>
                    <div style="font-size: 0.95rem; color: #475569; margin-top: 6px;">
                        Nền tảng Gia sư Ngữ pháp Tiếng Anh Cá nhân hóa
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.container(border=True):
                tab_login, tab_register = st.tabs(["🔑 Đăng nhập", "📝 Tạo tài khoản mới"])

                with tab_login:
                    self._render_login_tab()

                with tab_register:
                    self._render_register_tab()

    def _render_login_tab(self) -> None:
        """Render form đăng nhập"""
        with st.form("form_login", clear_on_submit=False):
            username = st.text_input("Tên đăng nhập", placeholder="Nhập tên đăng nhập của bạn")
            password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu")
            submitted = st.form_submit_button("Đăng nhập vào hệ thống", type="primary", use_container_width=True)

            if submitted:
                if not username.strip() or not password.strip():
                    st.error("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
                    return

                if self.auth_controller and hasattr(self.auth_controller, "login"):
                    try:
                        response = self.auth_controller.login(username=username, password=password)
                        if response.success and response.data:
                            SessionStateManager.set_current_user(response.data)
                            if not getattr(response.data, "has_completed_diagnostic", False):
                                SessionStateManager.navigate_to("DIAGNOSTIC")
                                st.session_state["flash_notice"] = (
                                    "info",
                                    "Bạn chưa hoàn thành Khảo sát Đầu vào (16 câu). Hãy hoàn thành để hệ thống xây dựng lộ trình cá nhân hóa!",
                                )
                            else:
                                SessionStateManager.navigate_to("DASHBOARD")
                                st.session_state["flash_notice"] = (
                                    "success",
                                    f"Chào mừng {response.data.full_name} quay trở lại!",
                                )
                            st.rerun()
                        else:
                            st.error(response.message or "Đăng nhập không thành công.")
                            return
                    except Exception as e:
                        st.error(f"Lỗi xác thực: {e}")
                        return
                else:
                    # Chế độ trải nghiệm trực tiếp (Commercial Demo Fallback khi Controller chưa kết nối DB)
                    user = User(
                        username=username.strip(),
                        full_name=f"Học viên {username.strip()}",
                        user_id=1,
                        role=UserRole.STUDENT,
                        target_node_id="N8",
                        focus_node_id="N1",
                        has_completed_diagnostic=True,
                    )
                    SessionStateManager.set_current_user(user)
                    SessionStateManager.navigate_to("DASHBOARD")
                    st.session_state["flash_notice"] = (
                        "success",
                        f"Chào mừng {user.full_name} đã đăng nhập!",
                    )
                    st.rerun()

        # Nút hỗ trợ đăng nhập nhanh cho giảng viên / ban giám khảo chấm thi
        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        if st.button("🚀 Trải nghiệm nhanh (Tài khoản Học viên Demo)", use_container_width=True):
            demo_user: Optional[User] = None
            if self.auth_controller and hasattr(self.auth_controller, "login"):
                try:
                    res = self.auth_controller.login(username="student_demo", password="DemoPass123!")
                    if res.success and res.data:
                        demo_user = res.data
                    elif hasattr(self.auth_controller, "register"):
                        reg_res = self.auth_controller.register(
                            username="student_demo",
                            password="DemoPass123!",
                            full_name="Nguyễn Văn An",
                        )
                        if reg_res.success and reg_res.data:
                            demo_user = reg_res.data
                except Exception:
                    demo_user = None

            if demo_user is not None:
                user_svc = getattr(self.auth_controller, "_user_service", None)
                if user_svc and hasattr(user_svc, "mark_diagnostic_completed") and demo_user.user_id:
                    try:
                        demo_user = user_svc.mark_diagnostic_completed(demo_user.user_id)
                    except Exception:
                        pass
                demo_user.has_completed_diagnostic = True
            else:
                demo_user = User(
                    username="student_demo",
                    full_name="Nguyễn Văn An",
                    user_id=101,
                    role=UserRole.STUDENT,
                    target_node_id="N8",
                    focus_node_id="N1",
                    has_completed_diagnostic=True,
                )

            SessionStateManager.set_current_user(demo_user)
            SessionStateManager.navigate_to("DASHBOARD")
            st.session_state["flash_notice"] = (
                "success",
                f"Đã đăng nhập tài khoản Demo: {demo_user.full_name}!",
            )
            st.rerun()

    def _render_register_tab(self) -> None:
        """Render form đăng ký tài khoản mới"""
        with st.form("form_register", clear_on_submit=False):
            full_name = st.text_input("Họ và tên học sinh", placeholder="Ví dụ: Nguyễn Văn An")
            username = st.text_input("Tên đăng nhập mong muốn", placeholder="Từ 3-50 ký tự, không chứa dấu cách")
            password = st.text_input("Mật khẩu bảo mật", type="password", placeholder="Tối thiểu 6 ký tự")
            confirm_pwd = st.text_input("Xác nhận lại mật khẩu", type="password", placeholder="Nhập lại mật khẩu")
            st.caption("Tên đăng nhập 3–50 ký tự không dấu cách • Mật khẩu tối thiểu 6 ký tự.")
            submitted = st.form_submit_button("Hoàn tất đăng ký", type="primary", use_container_width=True)

            if submitted:
                if not full_name.strip() or not username.strip() or not password.strip():
                    st.error("Vui lòng điền đầy đủ các trường thông tin.")
                    return
                if password != confirm_pwd:
                    st.error("Mật khẩu xác nhận không khớp. Vui lòng kiểm tra lại.")
                    return

                if self.auth_controller and hasattr(self.auth_controller, "register"):
                    try:
                        response = self.auth_controller.register(
                            username=username,
                            password=password,
                            full_name=full_name,
                        )
                        if response.success and response.data:
                            SessionStateManager.set_current_user(response.data)
                            if not response.data.has_completed_diagnostic:
                                SessionStateManager.navigate_to("DIAGNOSTIC")
                                st.session_state["flash_notice"] = (
                                    "info",
                                    "Đăng ký thành công! Vui lòng hoàn thành Khảo sát Đầu vào (16 câu) để tạo lộ trình.",
                                )
                            else:
                                SessionStateManager.navigate_to("DASHBOARD")
                                st.session_state["flash_notice"] = (
                                    "success",
                                    f"Chào mừng {response.data.full_name} gia nhập PrepAI!",
                                )
                            st.rerun()
                        else:
                            err_msg = response.message or "Đăng ký không thành công."
                            if "tồn tại" in err_msg.lower() or "đã" in err_msg.lower():
                                st.error(f"{err_msg} Nếu đã có tài khoản, hãy chuyển sang tab 🔑 Đăng nhập.")
                            else:
                                st.error(err_msg)
                    except Exception as e:
                        st.error(f"Lỗi đăng ký: {e}")
                else:
                    new_user = User(
                        username=username.strip(),
                        full_name=full_name.strip(),
                        user_id=102,
                        role=UserRole.STUDENT,
                        target_node_id="N8",
                        focus_node_id="N1",
                        has_completed_diagnostic=False,
                    )
                    SessionStateManager.set_current_user(new_user)
                    SessionStateManager.navigate_to("DIAGNOSTIC")
                    st.session_state["flash_notice"] = (
                        "info",
                        "Tạo tài khoản thành công! Vui lòng làm Bài kiểm tra khảo sát đầu vào.",
                    )
                    st.rerun()
