"""
Quiz View Module (PrepAI English)
Phòng Luyện tập trắc nghiệm & Khung Giải thích lỗi sai từ Gia sư AI chuẩn Commercial EdTech SaaS.
"""

from __future__ import annotations

import html
import re
import time
from typing import Any, Dict, List, Optional

import streamlit as st

from models.dto import ExplanationResult, QuizGradingResult
from models.enums import QuestionSource, QuizType, SessionStatus
from models.quiz_models import Question, QuizSession
from ui.state_manager import SessionStateManager


def _has_streamlit_context() -> bool:
    """Kiểm tra đang chạy trong phiên ScriptRunContext thực của Streamlit hay không."""
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx

        return get_script_run_ctx() is not None
    except Exception:
        return False


def _render_quiz_timer_badge_html(elapsed_sec: int, label: str) -> None:
    """Render badge đồng hồ chuẩn Design System PrepAI."""
    mins, secs = divmod(max(0, int(elapsed_sec)), 60)
    st.markdown(
        f"""
        <div style="display: inline-flex; align-items: center; gap: 8px; background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 20px; padding: 4px 14px; font-size: 0.85rem; font-weight: 700; color: #1D4ED8; margin-bottom: 12px;">
            <span>{html.escape(label)}</span>
            <span style="font-family: monospace; font-size: 0.95rem;">{mins:02d}:{secs:02d}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _quiz_live_timer_impl(start_state_key: str, label: str) -> None:
    start_ts = st.session_state.get(start_state_key)
    if start_ts is None:
        start_ts = time.time()
        st.session_state[start_state_key] = start_ts
    elapsed = max(0, int(time.time() - start_ts))
    _render_quiz_timer_badge_html(elapsed, label)


if hasattr(st, "fragment") and callable(st.fragment):
    _quiz_live_timer_fragment = st.fragment(run_every=1)(_quiz_live_timer_impl)
else:
    _quiz_live_timer_fragment = _quiz_live_timer_impl


class QuizView:
    """
    Giao diện phòng làm bài kiểm tra trắc nghiệm và giải thích ngữ pháp cá nhân hóa.
    Tuân thủ trải nghiệm không xao nhãng (Distraction-free Quiz Flow).
    """

    def __init__(
        self,
        quiz_controller: Optional[Any] = None,
        tutor_controller: Optional[Any] = None,
    ) -> None:
        self.quiz_controller = quiz_controller
        self.tutor_controller = tutor_controller

    def _record_quiz_generation_alert(self, session: Optional[QuizSession]) -> None:
        """Ghi nhận thông báo sinh đề bằng AI thành công hay fallback vào session_state."""
        if not session or not getattr(session, "questions", None):
            st.session_state["quiz_generation_alert"] = (
                "warning",
                "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
            )
            return

        is_ai = any(
            str(getattr(q, "source_type", "")).upper().endswith("AI_GENERATED")
            or getattr(q, "source_type", None) == QuestionSource.AI_GENERATED
            for q in session.questions
        )
        if is_ai:
            q_count = len(session.questions)
            st.session_state["quiz_generation_alert"] = (
                "success",
                f"✨ Đã sinh thành công {q_count} câu hỏi mới bằng AI!",
            )
        else:
            st.session_state["quiz_generation_alert"] = (
                "warning",
                "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
            )

    def render(self, user_id: int) -> None:
        """Render giao diện làm bài tập hoặc xem kết quả chi tiết"""
        # 1. Thu thập thông tin tiến độ và trạng thái mở khóa các chuyên đề
        container = SessionStateManager.get_container()
        progress_map = {}
        if hasattr(self.quiz_controller, "_progress_service") and self.quiz_controller._progress_service:
            try:
                progress_map = self.quiz_controller._progress_service.get_user_progress_map(user_id)
            except Exception:
                pass
        elif container and getattr(container, "progress_service", None):
            try:
                progress_map = container.progress_service.get_user_progress_map(user_id)
            except Exception:
                pass
        elif container and getattr(container, "dashboard_controller", None):
            try:
                dash_res = container.dashboard_controller.get_dashboard_data(user_id)
                if dash_res.success and dash_res.data and dash_res.data.progress_map:
                    progress_map = dash_res.data.progress_map
            except Exception:
                pass

        active_session: Optional[QuizSession] = st.session_state.get("active_quiz_session")

        # Xác định current_topic an toàn, tránh trỏ vào nút đang khóa
        current_user = SessionStateManager.get_current_user()
        current_topic = st.session_state.get("current_quiz_topic")
        if not current_topic:
            focus_node = (getattr(current_user, "focus_node_id", None) if current_user else None) or st.session_state.get("selected_target_node_id")
            if focus_node and (focus_node not in progress_map or progress_map[focus_node].is_unlocked):
                current_topic = focus_node
            else:
                current_topic = "N1"
            st.session_state["current_quiz_topic"] = current_topic

        # Xử lý yêu cầu sinh đề AI từ Dashboard popover nếu có
        pending_ai_req = st.session_state.pop("pending_ai_quiz_request", None)
        if isinstance(pending_ai_req, dict):
            req_node = str(pending_ai_req.get("node_id") or current_topic).strip().upper()
            try:
                req_count = max(3, min(10, int(pending_ai_req.get("count", 5))))
            except (TypeError, ValueError):
                req_count = 5
            if req_node not in progress_map or progress_map[req_node].is_unlocked:
                current_topic = req_node
                st.session_state["current_quiz_topic"] = req_node
                st.session_state["select_quiz_node"] = req_node
                if self.quiz_controller and hasattr(self.quiz_controller, "start_remedial_quiz"):
                    try:
                        with st.spinner(f"✨ Gia sư AI đang thiết kế {req_count} câu hỏi mới cho {req_node}..."):
                            res = self.quiz_controller.start_remedial_quiz(
                                user_id=user_id,
                                node_id=req_node,
                                count=req_count,
                                use_ai_generation=True,
                            )
                        if res.success and res.data:
                            active_session = res.data
                            st.session_state["active_quiz_session"] = active_session
                            self._record_quiz_generation_alert(res.data)
                        else:
                            st.session_state["quiz_generation_alert"] = (
                                "warning",
                                "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
                            )
                    except Exception:
                        st.session_state["quiz_generation_alert"] = (
                            "warning",
                            "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
                        )

        # Hiển thị thông báo trạng thái sinh đề AI nếu có
        quiz_alert = st.session_state.pop("quiz_generation_alert", None)
        if quiz_alert:
            alert_type, alert_msg = quiz_alert
            if alert_type == "success":
                st.success(alert_msg)
            elif alert_type == "warning":
                st.warning(alert_msg)

        # Nếu current_topic hiện tại đang bị khóa, tự động chuyển về focus_node_id hoặc "N1"
        if current_topic in progress_map and not progress_map[current_topic].is_unlocked:
            focus_node = getattr(current_user, "focus_node_id", None) if current_user else None
            if focus_node and (focus_node not in progress_map or progress_map[focus_node].is_unlocked):
                current_topic = focus_node
            else:
                current_topic = "N1"
            st.session_state["current_quiz_topic"] = current_topic
            SessionStateManager.reset_quiz_session_state()
            active_session = None

        # Đảm bảo phiên làm bài khớp với chuyên đề được yêu cầu
        session_node = getattr(active_session, "target_node_id", None) or getattr(active_session, "node_id", None)
        if active_session and session_node and session_node != current_topic:
            SessionStateManager.reset_quiz_session_state()
            active_session = None

        if not active_session:
            if self.quiz_controller and hasattr(self.quiz_controller, "start_remedial_quiz"):
                try:
                    with st.spinner(f"Đang tải câu hỏi luyện tập cho chuyên đề {current_topic}..."):
                        res = self.quiz_controller.start_remedial_quiz(
                            user_id=user_id,
                            node_id=current_topic,
                            count=5,
                            use_ai_generation=False,
                        )
                    if res.success and res.data:
                        active_session = res.data
                        st.session_state["active_quiz_session"] = active_session
                except Exception:
                    pass

            if not active_session:
                active_session = self._initialize_sample_quiz_session(user_id, node_id=current_topic)
                st.session_state["active_quiz_session"] = active_session

        questions = active_session.questions if hasattr(active_session, "questions") else []
        is_submitted = st.session_state.get("quiz_submitted", False)
        draft_answers = st.session_state.get("draft_answers", {})
        answered_quiz_count = sum(1 for q in questions if draft_answers.get(q.question_id))

        if not is_submitted and st.session_state.get("quiz_start_time") is None:
            st.session_state["quiz_start_time"] = time.time()

        # Header phòng luyện tập (loại bỏ nút sinh đề AI trùng lặp ở góc trên)
        st.markdown(
            """
            <div style="margin-bottom: 10px;">
                <h1 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #0F172A;">
                    ✍️ Phòng Luyện tập Ngữ pháp Thích ứng
                </h1>
                <p style="margin: 4px 0 0 0; color: #475569; font-size: 0.95rem;">
                    Chọn một phương án chính xác nhất. Gia sư AI sẽ hướng dẫn và phân tích ngay khi bạn cần.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if not is_submitted:
            col_timer, col_prog = st.columns([2.5, 1.5])
            with col_timer:
                self._render_timer_badge("quiz_start_time", "⏱️ Thời gian làm bài:")
            with col_prog:
                st.markdown(
                    f"<div style='text-align:right; font-size:0.9rem; font-weight:700; color:#334155; padding-top:4px;'>"
                    f"📝 Đã chọn: <span style='color:#1D4ED8;'>{answered_quiz_count} / {len(questions)}</span> câu</div>",
                    unsafe_allow_html=True,
                )

        # Thanh công cụ chọn chuyên đề & Sinh đề mới bằng AI
        topic_options = {
            "N1": "N1 • Động từ To Be (am/is/are)",
            "N2": "N2 • Trợ động từ (Do/Does/Did)",
            "N3": "N3 • Động từ Bất quy tắc & V3",
            "N4": "N4 • Thì Hiện tại đơn",
            "N5": "N5 • Thì Hiện tại tiếp diễn",
            "N6": "N6 • Thì Quá khứ đơn",
            "N7": "N7 • Thì Hiện tại hoàn thành",
            "N8": "N8 • Câu bị động cơ bản",
        }
        topic_keys = list(topic_options.keys())
        selected_idx = topic_keys.index(current_topic) if current_topic in topic_keys else 0

        def _format_topic_label(k: str) -> str:
            label = topic_options.get(k, k)
            if k in progress_map and not progress_map[k].is_unlocked:
                return f"🔒 [Đang khóa] {label}"
            return label

        with st.container(border=True):
            col_sel, col_btn = st.columns([3, 2])
            with col_sel:
                chosen_node = st.selectbox(
                    "Chọn chuyên đề muốn luyện tập:",
                    options=topic_keys,
                    index=selected_idx,
                    format_func=_format_topic_label,
                    key="select_quiz_node",
                )
                is_chosen_locked = bool(chosen_node in progress_map and not progress_map[chosen_node].is_unlocked)
                if is_chosen_locked:
                    st.warning(f"🔒 Chuyên đề {chosen_node} đang bị khóa. Bạn cần hoàn thành các chuyên đề tiên quyết trước!")
                elif chosen_node != current_topic:
                    SessionStateManager.reset_quiz_session_state()
                    st.session_state["current_quiz_topic"] = chosen_node
                    st.rerun()
            with col_btn:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if st.button("✨ Sinh đề mới bằng AI", key="btn_generate_ai_quiz", type="secondary", use_container_width=True, disabled=is_chosen_locked):
                    SessionStateManager.reset_quiz_session_state()
                    st.session_state["current_quiz_topic"] = chosen_node
                    if self.quiz_controller and hasattr(self.quiz_controller, "start_remedial_quiz"):
                        with st.spinner("✨ Gia sư AI đang sinh 5 câu hỏi mới..."):
                            res = self.quiz_controller.start_remedial_quiz(
                                user_id=user_id,
                                node_id=chosen_node,
                                count=5,
                                use_ai_generation=True,
                            )
                            if res.success and res.data:
                                st.session_state["active_quiz_session"] = res.data
                                self._record_quiz_generation_alert(res.data)
                            else:
                                st.session_state["quiz_generation_alert"] = (
                                    "warning",
                                    "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
                                )
                    st.rerun()

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        # Hiển thị tóm tắt kết quả nếu đã nộp bài
        last_result: Optional[QuizGradingResult] = st.session_state.get("last_grading_result")
        if is_submitted and last_result:
            self._render_result_banner(last_result)

        # Render danh sách câu hỏi
        draft_answers = st.session_state.get("draft_answers", {})

        for idx, q in enumerate(questions, start=1):
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-weight: 700; color: #2563EB; font-size: 0.85rem;" class="tabular-nums">
                            CÂU {idx} / {len(questions)}
                        </span>
                        <span style="font-size: 0.75rem; color: #64748B;">
                            Chuyên đề: {html.escape(str(q.node_id))}
                        </span>
                    </div>
                    <div style="font-size: 1.05rem; font-weight: 600; color: #0F172A; line-height: 1.5; margin-bottom: 12px;">
                        {html.escape(str(q.content))}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Danh sách 4 phương án lựa chọn
                options_dict = q.options or {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}
                option_keys = list(options_dict.keys())
                options_labels = [f"{k}. {options_dict[k]}" for k in option_keys]

                current_choice_idx = None
                if q.question_id in draft_answers:
                    try:
                        current_choice_idx = option_keys.index(draft_answers[q.question_id])
                    except ValueError:
                        pass

                session_tag = active_session.session_id or 0
                selected_label = st.radio(
                    label=f"Đáp án câu {idx}",
                    options=options_labels,
                    index=current_choice_idx,
                    disabled=is_submitted,
                    key=f"radio_s{session_tag}_q_{q.question_id}",
                    label_visibility="collapsed",
                )

                if selected_label and not is_submitted:
                    selected_key = selected_label.split(".")[0]
                    draft_answers[q.question_id] = selected_key
                    st.session_state["draft_answers"] = draft_answers

                # Đánh giá câu hỏi sau khi nộp bài
                if is_submitted:
                    user_ans = draft_answers.get(q.question_id, "")
                    is_correct = (user_ans == q.correct_option)

                    if is_correct:
                        st.markdown(
                            f"""
                            <div style="background-color: #DCFCE7; border: 1px solid #86EFAC; border-radius: 8px; padding: 10px 14px; margin-top: 10px; color: #15803D; font-size: 0.9rem; font-weight: 600;">
                                ✅ Chính xác! Bạn đã chọn đúng phương án ({html.escape(str(q.correct_option))}).
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        safe_user_ans = html.escape(str(user_ans or "Chưa chọn"))
                        safe_corr_opt = html.escape(str(q.correct_option))
                        st.markdown(
                            f"""
                            <div style="background-color: #FFE4E6; border: 1px solid #FDA4AF; border-radius: 8px; padding: 10px 14px; margin-top: 10px; color: #BE123C; font-size: 0.9rem;">
                                ❌ Chưa chính xác. Lựa chọn của bạn: <strong>{safe_user_ans}</strong> • Đáp án đúng: <strong>{safe_corr_opt}</strong>.
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    ai_btn_label = (
                        "💡 Xem Gia sư AI giải thích quy tắc"
                        if is_correct
                        else "💡 Giải thích chi tiết từ Gia sư AI"
                    )
                    col_ai_btn, _ = st.columns([1.9, 2.1])
                    with col_ai_btn:
                        if st.button(
                            ai_btn_label,
                            key=f"btn_explain_s{session_tag}_q_{q.question_id}",
                            use_container_width=True,
                        ):
                            self.on_click_explain_error(
                                user_id=user_id,
                                question_id=q.question_id or idx,
                                wrong_option=user_ans or q.correct_option or "A",
                                session_id=active_session.session_id or 1,
                                question=q,
                                node_name=q.node_id,
                            )

                    # Render khung giải thích nếu đã có trong cache
                    ai_cache: Dict[int, ExplanationResult] = st.session_state.get("ai_explanations_cache", {})
                    if q.question_id in ai_cache:
                        self.render_ai_explanation_box(ai_cache[q.question_id])

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        # Nút nộp bài hoặc làm bài mới
        col_submit, col_back = st.columns([2, 2])
        with col_submit:
            if not is_submitted:
                if st.button("📤 Hoàn thành & Nộp bài", type="primary", use_container_width=True):
                    submitted_draft = st.session_state.get("draft_answers", {})
                    missing_nums = [
                        str(i) for i, q in enumerate(questions, start=1) if not submitted_draft.get(q.question_id)
                    ]
                    if missing_nums:
                        st.warning(
                            f"Bạn còn {len(missing_nums)} câu chưa chọn đáp án: Câu {', '.join(missing_nums)}. Hãy hoàn thành hết các câu nhé!"
                        )
                    else:
                        self.handle_submission(
                            user_id=user_id,
                            session_id=active_session.session_id or 1,
                            submitted_answers=submitted_draft,
                        )
            else:
                if st.button("🔄 Làm bài tập ôn luyện mới", type="primary", use_container_width=True):
                    SessionStateManager.reset_quiz_session_state()
                    topic = st.session_state.get("current_quiz_topic", "N1")
                    if self.quiz_controller and hasattr(self.quiz_controller, "start_remedial_quiz"):
                        with st.spinner("✨ Gia sư AI đang sinh bộ câu hỏi mới..."):
                            res = self.quiz_controller.start_remedial_quiz(
                                user_id=user_id,
                                node_id=topic,
                                count=5,
                                use_ai_generation=True,
                            )
                            if res.success and res.data:
                                st.session_state["active_quiz_session"] = res.data
                                self._record_quiz_generation_alert(res.data)
                            else:
                                st.session_state["quiz_generation_alert"] = (
                                    "warning",
                                    "⚠️ Không thể kết nối Gemini AI để sinh đề mới, hệ thống đang tạm dùng ngân hàng câu hỏi dự phòng.",
                                )
                    st.rerun()

        with col_back:
            if st.button("🏠 Quay lại Bản đồ Chuyên đề", use_container_width=True):
                SessionStateManager.navigate_to("DASHBOARD")
                st.rerun()

    def _render_result_banner(self, result: QuizGradingResult) -> None:
        """Render banner tổng kết điểm số chuyên nghiệp"""
        is_passed = result.is_passed
        bg_color = "#DCFCE7" if is_passed else "#FEF3C7"
        border_color = "#86EFAC" if is_passed else "#FCD34D"
        text_color = "#15803D" if is_passed else "#B45309"

        weakness_info = ""
        if result.previous_weakness is not None and result.new_weakness is not None:
            weakness_info = (
                f" &nbsp;|&nbsp; Điểm yếu: <strong>{result.previous_weakness:.2f} → {result.new_weakness:.2f}</strong>"
            )

        unlock_info = ""
        if result.unlocked_nodes:
            safe_unlocked = ", ".join(html.escape(str(n)) for n in result.unlocked_nodes)
            unlock_info = (
                f"<div style='margin-top: 6px; font-weight: 600; color: #15803D;'>"
                f"🔓 Chúc mừng! Bạn vừa mở khóa chuyên đề mới: {safe_unlocked}"
                f"</div>"
            )

        elapsed_info = ""
        quiz_elapsed = st.session_state.get("quiz_elapsed_seconds")
        if quiz_elapsed is not None:
            elapsed_info = (
                f" &nbsp;|&nbsp; ⏱️ Thời gian: <strong>{html.escape(self._format_duration(quiz_elapsed))}</strong>"
            )

        st.markdown(
            f"""
            <div style="background-color: {bg_color}; border: 1px solid {border_color}; border-radius: 12px; padding: 16px 20px; margin-bottom: 20px;">
                <div style="font-size: 1.15rem; font-weight: 700; color: {text_color};">
                    {'🎉 Chúc mừng bạn đã hoàn thành xuất sắc!' if is_passed else '💪 Đã ghi nhận kết quả bài làm!'}
                </div>
                <div style="font-size: 0.95rem; color: #1E293B; margin-top: 6px;">
                    Điểm số: <strong class="tabular-nums" style="font-size: 1.05rem;">{result.score_percentage:.1f}%</strong> 
                    ({result.correct_count}/{result.total_questions} câu đúng).{weakness_info}{elapsed_info}
                </div>
                {unlock_info}
            </div>
            """,
            unsafe_allow_html=True,
        )

    def handle_submission(self, user_id: int, session_id: int, submitted_answers: Dict[int, str]) -> None:
        """Xử lý nộp bài thi, chống bấm đúp và chấm điểm"""
        st.session_state["quiz_submitted"] = True
        st.session_state["current_learning_path"] = None  # Ép Dashboard tính lại lộ trình & nút mở khóa mới
        start_ts = st.session_state.get("quiz_start_time")
        if start_ts is not None:
            st.session_state["quiz_elapsed_seconds"] = max(0, int(time.time() - start_ts))

        if self.quiz_controller and hasattr(self.quiz_controller, "submit_quiz"):
            try:
                res = self.quiz_controller.submit_quiz(
                    user_id=user_id,
                    session_id=session_id,
                    submitted_answers=submitted_answers,
                )
                if res.success and res.data:
                    st.session_state["last_grading_result"] = res.data
                    st.rerun()
                    return
            except Exception as e:
                st.error(f"Lỗi khi nộp bài: {e}")

        # Fallback tính điểm cục bộ
        active_session: Optional[QuizSession] = st.session_state.get("active_quiz_session")
        questions = active_session.questions if active_session else []
        correct_count = sum(
            1 for q in questions if submitted_answers.get(q.question_id) == q.correct_option
        )
        total = len(questions) or 1
        pct = (correct_count / total) * 100.0

        fallback_node = getattr(active_session, "target_node_id", None) or st.session_state.get("current_quiz_topic", "N1")
        grading_result = QuizGradingResult(
            session_id=session_id,
            total_questions=total,
            correct_count=correct_count,
            score_percentage=pct,
            node_id=fallback_node,
            previous_weakness=None,
            new_weakness=None,
            unlocked_nodes=[],
        )
        st.session_state["last_grading_result"] = grading_result
        st.rerun()

    def on_click_explain_error(
        self,
        user_id: int,
        question_id: int,
        wrong_option: str,
        session_id: int,
        question: Optional[Question] = None,
        node_name: str = "",
    ) -> None:
        """Xử lý sự kiện yêu cầu AI giải thích nguyên nhân làm sai (INT-06)"""
        if self.tutor_controller and hasattr(self.tutor_controller, "get_error_explanation"):
            try:
                with st.spinner("🤖 Gia sư AI đang phân tích câu hỏi này..."):
                    res = self.tutor_controller.get_error_explanation(
                        user_id=user_id,
                        question_id=question_id,
                        wrong_option=wrong_option,
                        session_id=session_id,
                        question=question,
                        node_name=node_name,
                    )
                if res.success and res.data:
                    cache = st.session_state.get("ai_explanations_cache", {})
                    cache[question_id] = res.data
                    st.session_state["ai_explanations_cache"] = cache
                    st.rerun()
                    return
            except Exception as e:
                st.error(f"Lỗi kết nối Gia sư AI: {e}")

        # Fallback giải thích tự nhiên theo DESIGN.md:77
        sample_explanation = ExplanationResult(
            question_id=question_id,
            selected_option=wrong_option,
            correct_option=question.correct_option if question else "B",
            explanation_text="""
**1. Vì sao lựa chọn của bạn chưa chính xác:**
Phương án bạn chọn chưa phù hợp với chủ ngữ hoặc thì của câu trong ngữ cảnh này.

**2. Quy tắc ngữ pháp cần nhớ:**
Hãy chú ý xác định chủ ngữ (số ít hay số nhiều) và dấu hiệu nhận biết thời gian trong câu trước khi chọn trợ động từ hoặc dạng phân từ thích hợp.

**3. Mẹo áp dụng nhanh:**
Luôn gạch chân chủ ngữ và trạng từ chỉ thời gian trước khi đưa ra đáp án cuối cùng.
            """.strip(),
            is_ai_generated=True,
        )
        cache = st.session_state.get("ai_explanations_cache", {})
        cache[question_id] = sample_explanation
        st.session_state["ai_explanations_cache"] = cache
        st.rerun()

    def render_ai_explanation_box(self, explanation: ExplanationResult) -> None:
        """
        Render khung giải thích của Gia sư AI (.ai-tutor-card) theo đúng DESIGN.md (Tone Xanh Đơn Sắc).
        Ẩn hoàn toàn các mã kỹ thuật như log_code, latency_ms.
        """
        st.markdown(
            f"""
            <div class="ai-tutor-card" style="background-color: #F0F9FF; border: 1.5px solid #BAE6FD; border-radius: 12px; padding: 16px 20px; margin-top: 14px;">
                <div style="font-size: 0.95rem; font-weight: 700; color: #0369A1; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
                    <span>✨</span> Lời khuyên từ Gia sư AI PrepAI
                </div>
                <div style="font-size: 0.95rem; line-height: 1.65; color: #1E293B;">
                    {self._format_markdown_explanation(explanation.explanation_text)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def render_diagnostic_flow(self, user_id: int) -> None:
        """
        Render giao diện Bài kiểm tra Khảo sát Đầu vào (Diagnostic Test - 16 câu).
        Bắt buộc đối với học viên mới đăng ký tài khoản (Luồng 2 - REQ-02).
        """
        active_diag: Optional[QuizSession] = st.session_state.get("active_diagnostic_session")
        if not active_diag and self.quiz_controller and hasattr(self.quiz_controller, "start_diagnostic_quiz"):
            try:
                res = self.quiz_controller.start_diagnostic_quiz(user_id=user_id)
                if res.success and res.data:
                    active_diag = res.data
                    st.session_state["active_diagnostic_session"] = active_diag
            except Exception as e:
                st.error(f"Lỗi khởi tạo bài kiểm tra đầu vào: {e}")

        if not active_diag:
            active_diag = self._initialize_sample_quiz_session(user_id)
            active_diag.quiz_type = QuizType.DIAGNOSTIC
            st.session_state["active_diagnostic_session"] = active_diag

        questions = active_diag.questions if hasattr(active_diag, "questions") else []
        is_submitted = st.session_state.get("diag_submitted", False)

        if not is_submitted and st.session_state.get("diag_start_time") is None:
            st.session_state["diag_start_time"] = time.time()

        st.markdown(
            """
            <div style="background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%); color: white; padding: 20px 24px; border-radius: 12px; margin-bottom: 16px;">
                <h2 style="margin: 0; color: white !important; font-size: 1.4rem;">
                    📋 Khảo sát Năng lực Ngữ pháp Đầu vào (Diagnostic Test)
                </h2>
                <p style="margin: 6px 0 0 0; color: #DBEAFE; font-size: 0.95rem;">
                    Bài kiểm tra gồm 16 câu hỏi ngắn phân bổ đều qua 8 chuyên đề kiến thức (2 câu/chuyên đề).
                    Kết quả làm bài sẽ giúp Gia sư AI xây dựng Lộ trình học thích ứng chính xác cho bạn.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        diag_answers = st.session_state.get("diag_answers", {})
        answered_diag_count = sum(
            1 for idx, q in enumerate(questions, start=1) if diag_answers.get(q.question_id or idx)
        )

        if not is_submitted:
            col_d_timer, col_d_prog = st.columns([2.5, 1.5])
            with col_d_timer:
                self._render_timer_badge("diag_start_time", "⏱️ Thời gian khảo sát:")
            with col_d_prog:
                st.markdown(
                    f"<div style='text-align:right; font-size:0.9rem; font-weight:700; color:#334155; padding-top:4px;'>"
                    f"📝 Tiến độ khảo sát: <span style='color:#1D4ED8;'>{answered_diag_count} / {len(questions)}</span> câu</div>",
                    unsafe_allow_html=True,
                )

        if is_submitted:
            last_res: Optional[QuizGradingResult] = st.session_state.get("last_diag_result")
            diag_elapsed = st.session_state.get("diag_elapsed_seconds")
            time_suffix = (
                f" | ⏱️ Thời gian hoàn thành: {self._format_duration(diag_elapsed)}"
                if diag_elapsed is not None
                else ""
            )
            if last_res:
                st.success(
                    f"🎉 Hoàn thành bài khảo sát! Bạn đạt {last_res.correct_count}/{last_res.total_questions} "
                    f"câu đúng ({last_res.score_percentage:.1f}%){time_suffix}."
                )
            else:
                st.success(f"🎉 Đã ghi nhận bài khảo sát đầu vào của bạn{time_suffix}!")

            # Bảng tóm tắt năng lực 8 chuyên đề N1..N8 ngay sau khi nộp khảo sát
            node_stats: Dict[str, List[int]] = {}
            for idx, q in enumerate(questions, start=1):
                nid = str(getattr(q, "node_id", "N1") or "N1")
                q_key_stat = q.question_id or idx
                chosen = diag_answers.get(q_key_stat, "")
                bucket = node_stats.setdefault(nid, [0, 0])
                bucket[1] += 1
                if chosen and chosen == getattr(q, "correct_option", ""):
                    bucket[0] += 1

            if node_stats:
                st.markdown("**📊 Kết quả quét kiến thức 8 chuyên đề (N1 – N8):**")
                sorted_nodes = sorted(node_stats.keys())
                for row_start in range(0, len(sorted_nodes), 4):
                    row_cols = st.columns(4)
                    for col_idx, nid in enumerate(sorted_nodes[row_start : row_start + 4]):
                        ok_cnt, tot_cnt = node_stats[nid]
                        is_ok = tot_cnt > 0 and ok_cnt == tot_cnt
                        card_bg = "#F0FDF4" if is_ok else ("#FEF3C7" if ok_cnt > 0 else "#FEF2F2")
                        card_fg = "#15803D" if is_ok else ("#B45309" if ok_cnt > 0 else "#B91C1C")
                        card_lbl = "Vững" if is_ok else ("Cần ôn" if ok_cnt > 0 else "Hổng")
                        with row_cols[col_idx]:
                            st.markdown(
                                f"<div style='background:{card_bg}; border:1px solid {card_fg}33; border-radius:8px; padding:8px 12px; margin-bottom:8px;'>"
                                f"<div style='font-size:0.8rem; font-weight:800; color:{card_fg};'>{html.escape(nid)} • {card_lbl}</div>"
                                f"<div style='font-size:0.86rem; color:#1E293B; font-weight:600;'>Đúng {ok_cnt}/{tot_cnt} câu</div>"
                                f"</div>",
                                unsafe_allow_html=True,
                            )

            st.info("💡 Hệ thống đã thiết lập Lộ trình học cá nhân hóa dựa trên kết quả khảo sát bên trên.")
            if st.button("🚀 Vào Bảng điều khiển & Xem Lộ trình học ngay", type="primary", use_container_width=True):
                user = SessionStateManager.get_current_user()
                if user:
                    user.has_completed_diagnostic = True
                st.session_state["diag_submitted"] = False
                st.session_state["diag_answers"] = {}
                st.session_state["last_diag_result"] = None
                st.session_state["active_diagnostic_session"] = None
                st.session_state["current_learning_path"] = None
                st.session_state["diag_start_time"] = None
                st.session_state["diag_elapsed_seconds"] = None
                SessionStateManager.navigate_to("DASHBOARD")
                st.rerun()
            st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

        for idx, q in enumerate(questions, start=1):
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-weight: 700; color: #2563EB; font-size: 0.85rem;" class="tabular-nums">
                            CÂU {idx} / {len(questions)}
                        </span>
                        <span style="font-size: 0.75rem; color: #64748B; background: #F1F5F9; padding: 2px 8px; border-radius: 4px;">
                            Chuyên đề: {html.escape(str(q.node_id))}
                        </span>
                    </div>
                    <div style="font-size: 1rem; font-weight: 600; color: #0F172A; margin-bottom: 12px;">
                        {html.escape(str(q.content))}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                opts = q.options or {"A": "A", "B": "B", "C": "C", "D": "D"}
                opt_keys = list(opts.keys())
                opt_labels = [f"{k}. {opts[k]}" for k in opt_keys]

                q_key = q.question_id or idx
                cur_idx = None
                if q_key in diag_answers:
                    try:
                        cur_idx = opt_keys.index(diag_answers[q_key])
                    except ValueError:
                        pass

                sel = st.radio(
                    label=f"Đáp án câu {idx}",
                    options=opt_labels,
                    index=cur_idx,
                    disabled=is_submitted,
                    key=f"diag_radio_{q_key}",
                    label_visibility="collapsed",
                )

                if sel and not is_submitted:
                    chosen_key = sel.split(".")[0]
                    diag_answers[q_key] = chosen_key
                    st.session_state["diag_answers"] = diag_answers

                if is_submitted:
                    chosen_ans = diag_answers.get(q_key, "")
                    corr_ans = getattr(q, "correct_option", "")
                    static_expl = getattr(q, "static_explanation", "") or ""
                    if chosen_ans and chosen_ans == corr_ans:
                        st.markdown(
                            f"<div style='background:#DCFCE7; border:1px solid #86EFAC; border-radius:8px; padding:8px 12px; margin-top:8px; color:#15803D; font-size:0.88rem;'>"
                            f"✅ <strong>Chính xác</strong> • Đáp án đúng: <strong>{html.escape(str(corr_ans))}</strong>"
                            f"{'<br/><span style=\"color:#334155;\">' + html.escape(static_expl) + '</span>' if static_expl else ''}"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"<div style='background:#FFE4E6; border:1px solid #FDA4AF; border-radius:8px; padding:8px 12px; margin-top:8px; color:#BE123C; font-size:0.88rem;'>"
                            f"❌ <strong>Chưa chính xác</strong> • Bạn chọn: <strong>{html.escape(str(chosen_ans or 'Chưa chọn'))}</strong> • Đáp án đúng: <strong>{html.escape(str(corr_ans))}</strong>"
                            f"{'<br/><span style=\"color:#334155;\">' + html.escape(static_expl) + '</span>' if static_expl else ''}"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        if not is_submitted:
            if st.button("📤 Hoàn thành & Nộp bài Khảo sát Đầu vào", type="primary", use_container_width=True):
                current_diag_answers = st.session_state.get("diag_answers", {})
                missing_diag_nums = [
                    str(idx) for idx, q in enumerate(questions, start=1) if not current_diag_answers.get(q.question_id or idx)
                ]
                if missing_diag_nums:
                    st.warning(
                        f"Bạn còn {len(missing_diag_nums)} câu chưa chọn đáp án: Câu {', '.join(missing_diag_nums)}. Hãy hoàn thành hết bài khảo sát nhé!"
                    )
                    return

                diag_start = st.session_state.get("diag_start_time")
                if diag_start is not None:
                    st.session_state["diag_elapsed_seconds"] = max(0, int(time.time() - diag_start))
                st.session_state["diag_submitted"] = True
                st.session_state["active_page"] = "DIAGNOSTIC"
                if self.quiz_controller and hasattr(self.quiz_controller, "submit_quiz"):
                    try:
                        res = self.quiz_controller.submit_quiz(
                            user_id=user_id,
                            session_id=active_diag.session_id or 101,
                            submitted_answers=current_diag_answers,
                        )
                        if res.success and res.data:
                            st.session_state["last_diag_result"] = res.data
                    except Exception as exc:
                        st.warning(f"Đã chấm điểm cục bộ: {exc}")
                user = SessionStateManager.get_current_user()
                if user:
                    user.has_completed_diagnostic = True
                st.rerun()

    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Định dạng thời gian làm bài sang tiếng Việt dễ đọc."""
        total_sec = max(0, int(seconds))
        mins, secs = divmod(total_sec, 60)
        if mins == 0:
            return f"{secs} giây"
        return f"{mins} phút {secs:02d} giây"

    @staticmethod
    def _render_timer_badge_html(elapsed_sec: int, label: str) -> None:
        """Render badge đồng hồ chuẩn Design System PrepAI."""
        _render_quiz_timer_badge_html(elapsed_sec, label)

    def _render_timer_badge(self, start_state_key: str, label: str) -> None:
        """Hiển thị đồng hồ đếm thời gian bằng st.fragment (hoặc fallback tĩnh)."""
        if _has_streamlit_context():
            _quiz_live_timer_fragment(start_state_key, label)
        else:
            _quiz_live_timer_impl(start_state_key, label)

    @staticmethod
    def _format_markdown_explanation(text: str) -> str:
        """Escape HTML chống XSS và chuyển đổi xuống dòng, định dạng đậm an toàn cho khung giải thích"""
        safe = html.escape(str(text or ""))
        safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
        return safe.replace("\n", "<br/>")

    @staticmethod
    def _initialize_sample_quiz_session(user_id: int, node_id: str = "N2") -> QuizSession:
        """Tạo phiên câu hỏi mẫu chuẩn kiến trúc phục vụ luyện tập theo đúng chuyên đề"""
        target_node = node_id or "N2"
        questions: List[Question] = []
        try:
            from ai.adapters import MockLLMAdapter
            from services.ai_tutor_service import AITutorService
            service = AITutorService(llm_adapter=MockLLMAdapter())
            questions = service._get_fallback_questions(target_node, 5)
            for idx, q in enumerate(questions, start=1):
                q.question_id = idx
        except Exception:
            questions = []

        if not questions:
            q1 = Question(
                question_id=1,
                node_id=target_node,
                content="She _____ not like spicy food at all.",
                options={"A": "do", "B": "does", "C": "did", "D": "is"},
                correct_option="B",
                difficulty=1,
                source_type=QuestionSource.BANK_STATIC,
                static_explanation="Ở thì Hiện tại đơn, chủ ngữ ngôi thứ ba số ít 'She' đi kèm trợ động từ phủ định 'does not'.",
            )
            q2 = Question(
                question_id=2,
                node_id=target_node,
                content="_____ you finish your English homework yesterday evening?",
                options={"A": "Do", "B": "Does", "C": "Did", "D": "Are"},
                correct_option="C",
                difficulty=1,
                source_type=QuestionSource.BANK_STATIC,
                static_explanation="Dấu hiệu thời gian 'yesterday evening' (quá khứ) trong câu hỏi dùng trợ động từ 'Did'.",
            )
            questions = [q1, q2]

        session = QuizSession(
            user_id=user_id,
            quiz_type=QuizType.REMEDIAL_AI,
            target_node_id=target_node,
            session_id=201,
            status=SessionStatus.IN_PROGRESS,
            total_questions=len(questions),
        )
        session.questions = questions  # type: ignore[attr-defined]
        return session
