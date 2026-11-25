"""
Listening Comprehension View Module (Presentation Layer)
Giao diện phòng luyện thi IELTS Listening chuẩn Cambridge theo HUONG_DAN_UI_LISTENING.md:
1. Chọn Đề & Checkbox chọn từng Recording (kèm Tags dạng bài) hoặc Làm Full Test 40 câu / 30 phút.
2. Phòng Thi & Làm bài: Bộ đếm ngược tự nộp bài khi hết giờ, Trình phát Audio tách biệt
   (kèm upload file tùy chọn & Web Speech Pause/Resume khi thiếu MP3), vùng câu hỏi bọc trong @st.fragment
   hiển thị tiến độ tức thời và cảnh báo giới hạn từ (word_limit).
3. Kết quả tức thì & Quy đổi IELTS Band Score (tổng quan + từng Recording) với Tabs theo từng Recording.
4. Khung Gia sư AI Phân tích bẫy nghe (Trap Analysis), Dẫn chứng Audioscript & Mẹo ngữ âm.
5. Hỏi đáp 1-1 với Gia sư AI về Audioscript.
"""

from __future__ import annotations

import html
import re
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import streamlit as st

from controllers.listening_controller import ListeningController
from models.listening_models import (
    ListeningExam,
    ListeningExplanationResult,
    ListeningGradingResult,
    ListeningQuestion,
    ListeningQuestionResult,
    ListeningQuestionType,
    ListeningSection,
)
from ui.ielts_shared import (
    format_duration,
    format_safe_markdown,
    has_streamlit_context,
    render_countdown_badge,
    render_overall_score_banner,
    render_tag_badges_html,
    render_tts_button,
    trigger_full_rerun,
)
from ui.state_manager import SessionStateManager

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_listening_controller() -> Optional[ListeningController]:
    """Lấy ListeningController đang hoạt động để phục vụ nộp bài từ trong fragment / timer."""
    ctrl = st.session_state.get("_listening_active_controller")
    if ctrl is not None:
        return ctrl
    container = st.session_state.get("app_container")
    return getattr(container, "listening_controller", None) if container else None


def _grade_and_store_listening_result(
    controller: ListeningController,
    exam: ListeningExam,
    selected_sections: List[ListeningSection],
    user_answers: Dict[str, str],
    time_taken_seconds: int,
    auto_submitted: bool = False,
    user_id: Optional[Union[str, int]] = None,
) -> Optional[ListeningGradingResult]:
    """Chấm điểm bài thi nghe và lưu kết quả vào session_state."""
    selected_orders = [s.section_order for s in selected_sections] if selected_sections else None
    resolved_uid = user_id if user_id is not None else st.session_state.get("_listening_active_user_id")
    grade_resp = controller.grade_submission(
        exam=exam,
        user_answers=user_answers,
        time_taken_seconds=time_taken_seconds,
        selected_section_orders=selected_orders,
        user_id=resolved_uid,
    )
    if not grade_resp.success or not grade_resp.data:
        return None

    st.session_state["listening_result"] = grade_resp.data
    st.session_state["listening_auto_submitted"] = auto_submitted
    st.session_state["listening_confirm_early_submit"] = False
    return grade_resp.data


def _listening_countdown_timer_impl() -> None:
    """Bộ đếm ngược thời gian thi IELTS Listening (tự động nộp bài khi hết giờ)."""
    if st.session_state.get("listening_result") is not None:
        return

    limit_sec = int(st.session_state.get("listening_duration_limit_sec") or 1800)
    start_ts = st.session_state.get("listening_start_time")
    if start_ts is None:
        start_ts = time.time()
        st.session_state["listening_start_time"] = start_ts

    elapsed = max(0, int(time.time() - start_ts))
    remaining = max(0, limit_sec - elapsed)
    render_countdown_badge(
        remaining,
        prefix_label="⏳ Thời gian nghe còn lại:",
        warn_threshold_sec=180,
    )

    if remaining <= 0 and st.session_state.get("listening_result") is None:
        controller = _resolve_listening_controller()
        active_exam: Optional[ListeningExam] = st.session_state.get("listening_active_exam")
        selected_sections: List[ListeningSection] = st.session_state.get("listening_selected_sections") or []
        user_answers: Dict[str, str] = st.session_state.get("listening_answers") or {}
        if controller is not None and active_exam is not None:
            stored = _grade_and_store_listening_result(
                controller=controller,
                exam=active_exam,
                selected_sections=selected_sections,
                user_answers=user_answers,
                time_taken_seconds=limit_sec,
                auto_submitted=True,
            )
            if stored is not None:
                trigger_full_rerun()


def _format_missing_listening_questions(
    selected_sections: List[ListeningSection],
    user_answers: Dict[str, str],
    offsets: Dict[int, int],
) -> Tuple[int, str]:
    """Thống kê số câu bỏ trống theo từng Recording và số thứ tự câu hỏi cụ thể."""
    total_missing = 0
    parts: List[str] = []
    for s in selected_sections:
        start_num = offsets.get(s.section_order, 1)
        missing_nums = [
            str(start_num + i)
            for i, q in enumerate(s.questions)
            if not str(user_answers.get(q.id, "")).strip()
        ]
        if missing_nums:
            total_missing += len(missing_nums)
            preview = ", ".join(missing_nums[:6])
            if len(missing_nums) > 6:
                preview += ", ..."
            parts.append(f"Recording {s.section_order} (Câu {preview})")
    return total_missing, " • ".join(parts)


def _listening_questions_fragment_impl() -> None:
    """
    Fragment chứa toàn bộ câu hỏi, tiến độ tức thời & nút Nộp bài.
    Theo HUONG_DAN_UI_LISTENING.md: Bọc trong @st.fragment để người học gõ từ / chọn đáp án
    mà KHÔNG làm rerun toàn trang và KHÔNG làm tua lại trình phát st.audio() phía trên.
    """
    active_exam: Optional[ListeningExam] = st.session_state.get("listening_active_exam")
    selected_sections: List[ListeningSection] = st.session_state.get("listening_selected_sections") or []
    if active_exam is None or not selected_sections:
        return

    active_idx = int(st.session_state.get("listening_active_section_idx", 0) or 0)
    if active_idx < 0 or active_idx >= len(selected_sections):
        active_idx = 0
    active_sec = selected_sections[active_idx]

    user_answers: Dict[str, str] = st.session_state.setdefault("listening_answers", {})

    offsets: Dict[int, int] = {}
    cursor = 1
    for sec in selected_sections:
        offsets[sec.section_order] = cursor
        cursor += len(sec.questions)
    q_start_num = offsets.get(active_sec.section_order, 1)

    has_diagram_q = any(
        q.type in (
            ListeningQuestionType.MAP_PLAN_DIAGRAM_LABELLING.value,
            ListeningQuestionType.MAP_LABELLING.value,
            ListeningQuestionType.DIAGRAM_LABELLING.value,
        )
        for q in active_sec.questions
    )
    if has_diagram_q:
        ListeningView._render_diagram_helper(active_sec)

    for idx, q in enumerate(active_sec.questions):
        global_num = q_start_num + idx
        ListeningView._render_listening_question_input(
            exam_id=active_exam.id,
            question=q,
            question_num=global_num,
            user_answers=user_answers,
        )

    total_qs = sum(len(s.questions) for s in selected_sections)
    answered_total = sum(
        1
        for s in selected_sections
        for q in s.questions
        if str(user_answers.get(q.id, "")).strip()
    )
    sec_progress_parts = [
        f"Recording {s.section_order}: {sum(1 for q in s.questions if str(user_answers.get(q.id, '')).strip())}/{len(s.questions)}"
        for s in selected_sections
    ]
    sec_progress_line = " • ".join(sec_progress_parts)

    st.markdown(
        f"<div style='background:#F8FAFC; border:1px solid #E2E8F0; border-radius:8px; padding:8px 12px; font-size:0.86rem; font-weight:700; color:#334155; margin: 12px 0 10px 0;'>"
        f"📝 Tiến độ toàn bài: <span style='color:#1D4ED8;'>{answered_total} / {total_qs} câu</span>"
        f"{' &nbsp;|&nbsp; <span style=\"font-weight:500; color:#64748B;\">' + html.escape(sec_progress_line) + '</span>' if len(selected_sections) > 1 else ''}"
        f"</div>",
        unsafe_allow_html=True,
    )

    missing_total, missing_summary = _format_missing_listening_questions(
        selected_sections, user_answers, offsets
    )

    submit_clicked = st.button(
        "📤 Nộp bài & Chấm điểm",
        key=f"btn_submit_listening_{active_exam.id}",
        type="primary",
        use_container_width=True,
    )

    controller = _resolve_listening_controller() or ListeningController()
    if submit_clicked:
        if missing_total > 0:
            st.session_state["listening_confirm_early_submit"] = True
        else:
            _submit_listening_and_rerun(controller, active_exam, selected_sections, user_answers)
            return

    if missing_total == 0 and st.session_state.get("listening_confirm_early_submit"):
        st.session_state["listening_confirm_early_submit"] = False

    if st.session_state.get("listening_confirm_early_submit") and missing_total > 0:
        st.warning(f"Bạn còn {missing_total} câu chưa trả lời: {missing_summary}!")
        if st.button(
            "⚠️ Vẫn nộp bài ngay",
            key=f"btn_force_submit_listening_{active_exam.id}",
            use_container_width=True,
        ):
            _submit_listening_and_rerun(controller, active_exam, selected_sections, user_answers)


def _submit_listening_and_rerun(
    controller: ListeningController,
    exam: ListeningExam,
    selected_sections: List[ListeningSection],
    user_answers: Dict[str, str],
) -> None:
    """Tính thời gian làm bài, gọi Controller chấm điểm và rerun toàn trang sang màn hình kết quả."""
    start_ts = st.session_state.get("listening_start_time")
    time_taken = max(0, int(time.time() - start_ts)) if start_ts is not None else 0
    stored = _grade_and_store_listening_result(
        controller=controller,
        exam=exam,
        selected_sections=selected_sections,
        user_answers=user_answers,
        time_taken_seconds=time_taken,
        auto_submitted=False,
    )
    if stored is None:
        st.error("Không thể chấm điểm bài thi nghe lúc này.")
        return
    trigger_full_rerun()


if hasattr(st, "fragment") and callable(st.fragment):
    _listening_countdown_timer_fragment = st.fragment(run_every=1)(_listening_countdown_timer_impl)
    _listening_questions_fragment = st.fragment(_listening_questions_fragment_impl)
else:
    _listening_countdown_timer_fragment = _listening_countdown_timer_impl
    _listening_questions_fragment = _listening_questions_fragment_impl


class ListeningView:
    """Giao diện phòng luyện thi IELTS Listening theo chuẩn HUONG_DAN_UI_LISTENING.md."""

    def __init__(self, listening_controller: Optional[ListeningController] = None) -> None:
        self._controller: ListeningController = listening_controller or ListeningController()

    @staticmethod
    def _format_duration(seconds: Optional[int]) -> str:
        """Định dạng thời gian làm bài sang tiếng Việt dễ đọc."""
        return format_duration(seconds)

    @staticmethod
    def _format_safe_markdown(text: str) -> str:
        """Escape HTML chống XSS trước khi chuyển Markdown sang HTML an toàn."""
        return format_safe_markdown(text)

    @staticmethod
    def _format_audioscript_html(script_text: str) -> str:
        """Escape HTML chống XSS cho toàn văn Audioscript và làm nổi bật mốc [timestamp]."""
        safe = html.escape(str(script_text or "").strip())
        if not safe:
            return "<em>Chưa có lời thoại Audioscript.</em>"
        safe = re.sub(
            r"\[(\d{1,2}:\d{2})\]",
            r"<span style='display:inline-block; background:#E0F2FE; color:#0369A1; font-family:monospace; font-weight:700; padding:1px 6px; border-radius:4px; margin-right:4px;'>[\1]</span>",
            safe,
        )
        return safe.replace("\n", "<br/>")

    def render(self, user_id: Union[str, int] = 1) -> None:
        """Render toàn bộ luồng IELTS Listening (Chọn đề -> Làm bài -> Kết quả & AI Coach -> Chat 1-1)."""
        st.session_state["_listening_active_controller"] = self._controller
        st.session_state["_listening_active_user_id"] = user_id
        self._render_header()

        if not st.session_state.get("listening_in_progress", False):
            self._render_selection_screen()
            return

        active_exam: Optional[ListeningExam] = st.session_state.get("listening_active_exam")
        selected_sections: List[ListeningSection] = st.session_state.get("listening_selected_sections") or []
        if active_exam is None or not selected_sections:
            st.session_state["listening_in_progress"] = False
            trigger_full_rerun()
            return

        grading_result: Optional[ListeningGradingResult] = st.session_state.get("listening_result")
        if grading_result is None:
            self._render_test_room_screen(active_exam, selected_sections)
        else:
            self._render_result_and_ai_screen(active_exam, selected_sections, grading_result, user_id=user_id)

    def _render_header(self) -> None:
        """Hiển thị tiêu đề phân hệ IELTS Listening."""
        st.markdown(
            """
            <div style="margin-bottom: 14px;">
                <h2 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #0F172A;">
                    🎧 Luyện Nghe hiểu IELTS (Listening Lab)
                </h2>
                <div style="font-size: 0.9rem; color: #64748B; margin-top: 4px;">
                    Hỗ trợ làm Full Test 4 Recordings (40 câu - 30 phút) hoặc tích chọn từng Recording ➔ Chấm Band Score tức thì ➔ AI phân tích bẫy nghe &amp; Audioscript.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_selection_screen(self) -> None:
        """Màn hình 1: Tìm kiếm, chọn đề và tích chọn Checkbox Recording kèm Tags."""
        keyword = st.text_input(
            "🔎 Tìm kiếm đề thi Listening theo từ khóa:",
            placeholder="Ví dụ: Cambridge, Biodiversity, Bicycle, Accommodation...",
            key="listening_search_input",
        )
        exams_resp = (
            self._controller.search_exams(keyword)
            if str(keyword or "").strip()
            else self._controller.get_all_exams()
        )
        if not exams_resp.success:
            st.error(exams_resp.message or "Không thể tải danh sách đề thi Listening.")
            return

        exams: List[ListeningExam] = list(exams_resp.data or [])
        if not exams:
            st.info("Không tìm thấy đề thi Listening phù hợp với từ khóa vừa nhập.")
            return

        exam_map = {e.id: e for e in exams}
        exam_ids = [e.id for e in exams]
        selected_id = st.selectbox(
            "📚 Chọn bộ đề thi IELTS Listening:",
            options=exam_ids,
            index=0,
            format_func=lambda eid: f"{exam_map[eid].title} ({exam_map[eid].total_questions_count} câu • {exam_map[eid].time_limit_minutes} phút)",
            key="listening_exam_selectbox",
        )
        exam = exam_map[selected_id]

        safe_title = html.escape(exam.title)
        safe_category = html.escape(exam.category or "IELTS Academic / General")
        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px 20px; margin: 10px 0 14px 0;">
                <div style="font-size: 1.12rem; font-weight: 800; color: #1D4ED8; margin-bottom: 6px;">
                    {safe_title}
                </div>
                <div style="display: flex; flex-wrap: wrap; gap: 20px; font-size: 0.88rem; color: #334155;">
                    <div><strong>Phân loại:</strong> {safe_category}</div>
                    <div><strong>Số phần:</strong> {len(exam.sections)} Recordings</div>
                    <div><strong>Tổng số câu hỏi:</strong> {exam.total_questions_count} câu</div>
                    <div><strong>Thời gian chuẩn:</strong> {exam.time_limit_minutes} phút</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            f"🚀 Làm toàn bộ bài thi (Full Test - {exam.total_questions_count} câu, {exam.time_limit_minutes} phút)",
            key=f"btn_lis_full_{exam.id}",
            type="primary",
            use_container_width=True,
        ):
            self._start_listening_session(
                exam=exam,
                chosen_sections=list(exam.sections),
                duration_seconds=exam.time_limit_minutes * 60,
            )
            trigger_full_rerun()
            return

        col_title, col_all, col_none = st.columns([3.0, 1.0, 1.0])
        with col_title:
            st.markdown(
                "<div style='font-size: 0.95rem; font-weight: 700; color: #0F172A; margin: 14px 0 6px 0;'>Hoặc tích chọn các Recording muốn luyện tập:</div>",
                unsafe_allow_html=True,
            )
        with col_all:
            if st.button("☑️ Chọn tất cả", key=f"btn_lis_select_all_{exam.id}", use_container_width=True):
                for s in exam.sections:
                    st.session_state[f"sec_cb_{exam.id}_{s.section_order}"] = True
                trigger_full_rerun()
                return
        with col_none:
            if st.button("⬜ Bỏ chọn", key=f"btn_lis_clear_all_{exam.id}", use_container_width=True):
                for s in exam.sections:
                    st.session_state[f"sec_cb_{exam.id}_{s.section_order}"] = False
                trigger_full_rerun()
                return

        checked_sections: List[ListeningSection] = []
        for sec in exam.sections:
            with st.container(border=True):
                col_cb, col_tags = st.columns([1.7, 3.3])
                with col_cb:
                    is_checked = st.checkbox(
                        f"Recording {sec.section_order} ({sec.question_count} câu hỏi) — {sec.title}",
                        value=True,
                        key=f"sec_cb_{exam.id}_{sec.section_order}",
                    )
                    if is_checked:
                        checked_sections.append(sec)
                with col_tags:
                    tags_html = render_tag_badges_html(sec.tags)
                    st.markdown(
                        f"<div>{tags_html}</div>"
                        f"<div style='font-size: 0.82rem; color: #64748B; margin-top: 6px;'>"
                        f"{html.escape(sec.title)}</div>",
                        unsafe_allow_html=True,
                    )

        chosen_q_count = sum(len(s.questions) for s in checked_sections)
        if len(checked_sections) == len(exam.sections):
            dur_sec = exam.time_limit_minutes * 60
        elif checked_sections:
            ratio = len(checked_sections) / max(1, len(exam.sections))
            dur_sec = max(180, round(exam.time_limit_minutes * 60 * ratio))
        else:
            dur_sec = 0

        start_label = (
            f"🎧 Bắt đầu luyện tập ({len(checked_sections)} Recording • {chosen_q_count} câu • {round(dur_sec / 60)} phút)"
            if checked_sections
            else "🎧 Bắt đầu luyện tập các Recording đã chọn"
        )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        if st.button(
            start_label,
            key=f"btn_lis_start_selected_{exam.id}",
            use_container_width=True,
        ):
            if not checked_sections:
                st.warning("Vui lòng tích chọn ít nhất 1 Recording để bắt đầu nghe!")
                return

            self._start_listening_session(
                exam=exam,
                chosen_sections=checked_sections,
                duration_seconds=dur_sec,
            )
            trigger_full_rerun()

    @staticmethod
    def _clear_listening_widget_keys(exam: ListeningExam) -> None:
        """Xóa các input/radio keys cũ của đề nghe để làm lại sạch sẽ."""
        prefixes = (f"listening_input_{exam.id}_", f"listening_radio_{exam.id}_")
        for key in list(st.session_state.keys()):
            if str(key).startswith(prefixes):
                del st.session_state[key]

    def _start_listening_session(
        self,
        exam: ListeningExam,
        chosen_sections: List[ListeningSection],
        duration_seconds: int,
    ) -> None:
        """Khởi tạo phiên làm bài nghe mới cho Full Test hoặc các Recording đã chọn."""
        self._clear_listening_widget_keys(exam)
        ordered = sorted(chosen_sections, key=lambda s: s.section_order)
        st.session_state["listening_active_exam"] = exam
        st.session_state["listening_selected_sections"] = ordered
        st.session_state["listening_active_section_idx"] = 0
        st.session_state["listening_in_progress"] = True
        st.session_state["listening_answers"] = {}
        st.session_state["listening_result"] = None
        st.session_state["listening_ai_explanations"] = {}
        st.session_state["listening_qa_history"] = []
        st.session_state["listening_duration_limit_sec"] = max(60, int(duration_seconds))
        st.session_state["listening_start_time"] = time.time()
        st.session_state["listening_auto_submitted"] = False
        st.session_state["listening_confirm_early_submit"] = False

    def _render_test_room_screen(
        self,
        exam: ListeningExam,
        selected_sections: List[ListeningSection],
    ) -> None:
        """Màn hình 2: Phòng thi & Làm bài với Timer, Audio ngoài fragment & Câu hỏi trong @st.fragment."""
        col_back, col_timer = st.columns([1.4, 3.6])
        with col_back:
            if st.button("⬅️ Chọn đề / Recording khác", key="btn_lis_back_top", use_container_width=True):
                SessionStateManager.reset_listening_session_state(clear_exam=True)
                trigger_full_rerun()
                return
        with col_timer:
            if has_streamlit_context():
                _listening_countdown_timer_fragment()
            else:
                _listening_countdown_timer_impl()

        active_idx = int(st.session_state.get("listening_active_section_idx", 0) or 0)
        if active_idx < 0 or active_idx >= len(selected_sections):
            active_idx = 0
        st.session_state["listening_active_section_idx"] = active_idx

        if len(selected_sections) > 1:
            user_answers = st.session_state.get("listening_answers") or {}
            sec_cols = st.columns(len(selected_sections))
            for idx, sec in enumerate(selected_sections):
                ans_in_sec = sum(1 for q in sec.questions if str(user_answers.get(q.id, "")).strip())
                btn_type = "primary" if idx == active_idx else "secondary"
                with sec_cols[idx]:
                    if st.button(
                        f"Recording {sec.section_order} ({ans_in_sec}/{len(sec.questions)})",
                        key=f"btn_switch_lis_sec_{sec.section_order}",
                        type=btn_type,
                        use_container_width=True,
                    ):
                        st.session_state["listening_active_section_idx"] = idx
                        trigger_full_rerun()
                        return

        active_sec = selected_sections[active_idx]
        self._render_audio_player_section(active_sec)

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        if has_streamlit_context():
            _listening_questions_fragment()
        else:
            _listening_questions_fragment_impl()

    def _render_audio_player_section(self, section: ListeningSection) -> None:
        """Trình phát Audio nằm NGOÀI @st.fragment để không bị tua lại khi học viên nhập đáp án."""
        safe_title = html.escape(section.title)
        tags_html = render_tag_badges_html(section.tags)

        with st.container(border=True):
            st.markdown(
                f"""
                <div style="font-size: 1.08rem; font-weight: 800; color: #1D4ED8; margin-bottom: 6px;">
                    🔊 Recording {section.section_order}: {safe_title}
                </div>
                <div style="margin-bottom: 10px;">{tags_html}</div>
                """,
                unsafe_allow_html=True,
            )

            raw_url = str(section.audio_url or "").strip()
            if raw_url.startswith(("http://", "https://")):
                st.audio(raw_url)
                return

            resolved_path = self._resolve_local_audio_path(raw_url)
            if resolved_path is not None:
                st.audio(str(resolved_path))
                return

            # Cho phép người dùng tự nạp tệp âm thanh nếu có sẵn trên máy
            uploaded_audio = None
            if hasattr(st, "file_uploader") and callable(st.file_uploader):
                uploaded_audio = st.file_uploader(
                    f"📂 Tải tệp âm thanh MP3/WAV cho Recording {section.section_order} (tùy chọn):",
                    type=["mp3", "wav", "m4a", "ogg"],
                    key=f"lis_upload_{section.section_id}",
                )
            if uploaded_audio is not None:
                st.audio(uploaded_audio)
                return

            # Graceful fallback khi repository chưa đóng gói sẵn file .mp3 cục bộ
            st.info(
                f"Chưa tìm thấy tệp âm thanh `{raw_url}` trong thư mục dự án. "
                "Bạn có thể nghe giọng đọc giả lập bằng trình duyệt (có Tạm dừng/Tiếp tục) hoặc mở Audioscript hỗ trợ bên dưới."
            )
            self._render_browser_tts_player(section)

            with st.expander("📄 Xem Audioscript hỗ trợ (khi chưa có file MP3)", expanded=False):
                st.markdown(
                    f"<div style='font-size:0.9rem; line-height:1.7; color:#1E293B;'>"
                    f"{self._format_audioscript_html(section.audioscript_text)}</div>",
                    unsafe_allow_html=True,
                )

    @staticmethod
    def _resolve_local_audio_path(audio_url: str) -> Optional[Path]:
        """Kiểm tra an toàn xem tệp audio cục bộ có tồn tại hay không."""
        if not audio_url:
            return None
        candidate = Path(audio_url)
        for base_path in (candidate, _PROJECT_ROOT / candidate):
            try:
                if base_path.exists() and base_path.is_file():
                    return base_path
            except OSError:
                continue
        return None

    @staticmethod
    def _render_browser_tts_player(section: ListeningSection) -> None:
        """Render trình phát Web Speech API kèm nút Phát / Tạm dừng / Tiếp tục / Dừng."""
        spoken_lines = re.sub(r"\[\d{1,2}:\d{2}\]\s*", "", section.audioscript_text or "")
        render_tts_button(
            text=spoken_lines,
            widget_id=f"lis_{section.section_order}",
            play_label="▶️ Phát giả lập (Web Speech)",
            lang="en-GB",
            include_pause=True,
        )

    @staticmethod
    def _render_diagram_helper(section: ListeningSection) -> None:
        """Render sơ đồ phù hợp ngữ cảnh Recording cho câu Map / Plan / Diagram Labelling."""
        combined_text = f"{section.title} {section.audioscript_text}".lower()
        is_wind_turbine = any(kw in combined_text for kw in ("wind turbine", "nacelle", "rotor", "monopile", "substation"))

        if is_wind_turbine:
            st.markdown(
                """
                <div style="background:#F8FAFC; border:1px solid #CBD5E1; border-radius:10px; padding:14px 18px; margin-bottom:14px;">
                    <div style="font-size:0.9rem; font-weight:800; color:#1D4ED8; margin-bottom:8px;">
                        🗺️ Sơ đồ Tuabin Gió Ngoài Khơi (Diagram Labelling A – E)
                    </div>
                    <svg viewBox="0 0 640 220" width="100%" style="max-width:640px; height:auto; display:block; margin:auto; background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px;">
                        <line x1="60" y1="135" x2="580" y2="135" stroke="#0284C7" stroke-width="2" stroke-dasharray="6,4"/>
                        <text x="515" y="128" font-size="11" fill="#0284C7" font-weight="600">Sea Level</text>
                        <rect x="60" y="185" width="520" height="25" fill="#E2E8F0"/>
                        <text x="275" y="202" font-size="11" fill="#475569" font-weight="700">Seabed</text>
                        <rect x="292" y="65" width="16" height="122" fill="#94A3B8" stroke="#334155"/>
                        <rect x="275" y="45" width="52" height="22" rx="4" fill="#2563EB"/>
                        <text x="301" y="60" font-size="12" fill="#FFFFFF" font-weight="800" text-anchor="middle">[A]</text>
                        <line x1="275" y1="56" x2="215" y2="20" stroke="#1E293B" stroke-width="4"/>
                        <line x1="275" y1="56" x2="225" y2="98" stroke="#1E293B" stroke-width="4"/>
                        <circle cx="205" cy="24" r="12" fill="#F59E0B"/>
                        <text x="205" y="28" font-size="12" fill="#FFFFFF" font-weight="800" text-anchor="middle">B</text>
                        <circle cx="332" cy="162" r="12" fill="#16A34A"/>
                        <text x="332" y="166" font-size="12" fill="#FFFFFF" font-weight="800" text-anchor="middle">C</text>
                        <path d="M 308 175 Q 380 185 450 180" fill="none" stroke="#DC2626" stroke-width="3"/>
                        <circle cx="400" cy="176" r="12" fill="#DC2626"/>
                        <text x="400" y="180" font-size="12" fill="#FFFFFF" font-weight="800" text-anchor="middle">D</text>
                        <rect x="465" y="140" width="44" height="32" rx="4" fill="#7C3AED"/>
                        <text x="487" y="161" font-size="12" fill="#FFFFFF" font-weight="800" text-anchor="middle">[E]</text>
                    </svg>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        # Fallback tổng quát cho các bài Map/Plan/Diagram Labelling khác để không hiển thị sai hình
        diagram_items = [
            f"<li><strong>{html.escape(q.stem)}</strong></li>"
            for q in section.questions
            if q.type in (
                ListeningQuestionType.MAP_PLAN_DIAGRAM_LABELLING.value,
                ListeningQuestionType.MAP_LABELLING.value,
                ListeningQuestionType.DIAGRAM_LABELLING.value,
            )
        ]
        items_html = "".join(diagram_items)
        st.markdown(
            f"""
            <div style="background:#F8FAFC; border:1px solid #CBD5E1; border-radius:10px; padding:14px 18px; margin-bottom:14px;">
                <div style="font-size:0.9rem; font-weight:800; color:#1D4ED8; margin-bottom:6px;">
                    🗺️ Hướng dẫn Gán nhãn Bản đồ / Sơ đồ ({html.escape(section.title)})
                </div>
                <div style="font-size:0.84rem; color:#475569; margin-bottom:6px;">
                    Lắng nghe vị trí tương đối (trên/dưới, trái/phải, cạnh, đối diện) để điền nhãn chính xác cho từng mốc dưới đây:
                </div>
                <ul style="margin:0; padding-left:18px; font-size:0.84rem; color:#1E293B;">
                    {items_html}
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    @staticmethod
    def _render_listening_question_input(
        exam_id: str,
        question: ListeningQuestion,
        question_num: int,
        user_answers: Dict[str, str],
    ) -> None:
        """Render câu hỏi Listening phù hợp từng dạng kèm cảnh báo vượt quá giới hạn từ."""
        q_type_name = html.escape(ListeningQuestionType.get_display_name(question.type))
        word_hint = (
            f" <span style='background:#FEF3C7; color:#92400E; padding:1px 8px; border-radius:999px; font-size:0.75rem; font-weight:700;'>"
            f"Tối đa {question.word_limit} từ</span>"
            if question.word_limit and not question.options
            else ""
        )
        st.markdown(
            f"**Câu {question_num}** <span style='font-size:0.78rem; color:#64748B;'>({q_type_name})</span>{word_hint}: {html.escape(question.stem)}",
            unsafe_allow_html=True,
        )

        option_keys = list(question.options.keys())
        if option_keys:
            radio_key = f"listening_radio_{exam_id}_{question.id}"
            prev = user_answers.get(question.id)
            default_idx = option_keys.index(prev) if prev in option_keys else None
            selected = st.radio(
                label=f"Lựa chọn câu {question_num}",
                options=option_keys,
                index=default_idx,
                format_func=lambda k, opts=question.options: f"{k}. {opts.get(k, '')}",
                key=radio_key,
                label_visibility="collapsed",
            )
            if selected is not None:
                user_answers[question.id] = selected
        else:
            input_key = f"listening_input_{exam_id}_{question.id}"
            prev_text = str(user_answers.get(question.id, ""))
            placeholder = (
                f"Điền đáp án ngắn (tối đa {question.word_limit} từ)..."
                if question.word_limit
                else "Nhập đáp án bạn nghe được..."
            )
            typed = st.text_input(
                label=f"Đáp án câu {question_num}",
                value=prev_text,
                placeholder=placeholder,
                key=input_key,
                label_visibility="collapsed",
            )
            clean_typed = str(typed or "").strip()
            user_answers[question.id] = clean_typed

            if question.word_limit and clean_typed:
                word_cnt = len([w for w in clean_typed.split() if w])
                if word_cnt > int(question.word_limit):
                    st.warning(
                        f"⚠️ Câu {question_num}: Bạn đang nhập {word_cnt} từ (giới hạn tối đa {question.word_limit} từ)."
                    )

    def _render_result_and_ai_screen(
        self,
        exam: ListeningExam,
        selected_sections: List[ListeningSection],
        result: ListeningGradingResult,
        user_id: Union[str, int],
    ) -> None:
        """Màn hình 3, 4, 5: Tổng kết Band Score, Chi tiết từng Recording theo Tabs, AI Trap Analysis & Chat 1-1."""
        render_overall_score_banner(
            title=f"KẾT QUẢ BÀI THI LISTENING: {result.exam_title}",
            band_score=result.band_score,
            score_10=result.score_10,
            correct_count=result.correct_count,
            total_questions=result.total_questions,
            percentage=result.percentage,
            time_taken_seconds=result.time_taken_seconds,
            summary_feedback=result.summary_feedback or "",
            auto_submitted=bool(st.session_state.get("listening_auto_submitted", False)),
        )

        if result.section_results:
            st.markdown("### 📊 Phân tích điểm chi tiết theo từng Recording")
            sec_cols = st.columns(len(result.section_results))
            for idx, sec_res in enumerate(result.section_results):
                with sec_cols[idx]:
                    st.markdown(
                        f"""
                        <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 12px 14px; margin-bottom: 12px;">
                            <div style="font-size: 0.78rem; font-weight: 700; color: #64748B;">RECORDING {sec_res.section_order or (idx + 1)}</div>
                            <div style="font-size: 1.1rem; font-weight: 800; color: #1D4ED8; margin: 3px 0;">Band {sec_res.band_score:.1f}</div>
                            <div style="font-size: 0.85rem; color: #334155;">Đúng <b>{sec_res.correct_count}/{sec_res.total_questions}</b> câu ({sec_res.percentage}%)</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

        col_retry, col_choose = st.columns(2)
        with col_retry:
            if st.button("🔄 Làm lại phần này", key=f"btn_lis_retry_{exam.id}", type="primary", use_container_width=True):
                self._clear_listening_widget_keys(exam)
                SessionStateManager.reset_listening_session_state(clear_exam=False)
                st.session_state["listening_start_time"] = time.time()
                trigger_full_rerun()
                return
        with col_choose:
            if st.button("📋 Chọn đề / Recording khác", key=f"btn_lis_reselect_{exam.id}", use_container_width=True):
                SessionStateManager.reset_listening_session_state(clear_exam=True)
                trigger_full_rerun()
                return

        st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
        st.markdown("### 🔍 Chi tiết từng câu & Khung Gia sư AI Phân tích Bẫy Nghe")

        ai_cache: Dict[str, ListeningExplanationResult] = st.session_state.setdefault(
            "listening_ai_explanations", {}
        )
        details_by_sec: Dict[int, List[ListeningQuestionResult]] = {}
        for d in result.details:
            details_by_sec.setdefault(d.section_order, []).append(d)

        sec_res_map = {
            sr.section_order: sr for sr in (result.section_results or []) if sr.section_order is not None
        }
        offsets: Dict[int, int] = {}
        cursor = 1
        for sec in selected_sections:
            offsets[sec.section_order] = cursor
            cursor += len(details_by_sec.get(sec.section_order, sec.questions))

        if len(selected_sections) > 1 and hasattr(st, "tabs") and callable(st.tabs):
            tab_labels = []
            for sec in selected_sections:
                sr = sec_res_map.get(sec.section_order)
                if sr is not None:
                    tab_labels.append(f"Recording {sec.section_order} ({sr.correct_count}/{sr.total_questions})")
                else:
                    tab_labels.append(f"Recording {sec.section_order}")

            tabs = st.tabs(tab_labels)
            for tab, sec in zip(tabs, selected_sections):
                with tab:
                    self._render_single_section_review(
                        exam=exam,
                        sec=sec,
                        sec_details=details_by_sec.get(sec.section_order, []),
                        q_start_num=offsets.get(sec.section_order, 1),
                        ai_cache=ai_cache,
                        user_id=user_id,
                    )
        else:
            for sec in selected_sections:
                self._render_single_section_review(
                    exam=exam,
                    sec=sec,
                    sec_details=details_by_sec.get(sec.section_order, []),
                    q_start_num=offsets.get(sec.section_order, 1),
                    ai_cache=ai_cache,
                    user_id=user_id,
                )

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        self._render_audioscript_qa_expander(exam, selected_sections, user_id=user_id)

    def _render_single_section_review(
        self,
        exam: ListeningExam,
        sec: ListeningSection,
        sec_details: List[ListeningQuestionResult],
        q_start_num: int,
        ai_cache: Dict[str, ListeningExplanationResult],
        user_id: Union[str, int],
    ) -> None:
        """Render Audioscript, các câu hỏi Đúng/Sai & nút AI phân tích bẫy cho một Recording."""
        with st.expander(f"📜 Xem Audioscript Recording {sec.section_order}: {sec.title}", expanded=False):
            st.markdown(
                f"<div style='font-size:0.9rem; line-height:1.7; color:#1E293B;'>"
                f"{self._format_audioscript_html(sec.audioscript_text)}</div>",
                unsafe_allow_html=True,
            )

        for idx, d in enumerate(sec_details):
            q_num = q_start_num + idx
            self._render_question_result_card(d, q_num)
            has_cached = d.question_id in ai_cache
            if has_cached:
                self._render_listening_ai_card(ai_cache[d.question_id])

            btn_label = (
                f"🔄 Phân tích lại bẫy nghe (Câu {q_num})"
                if has_cached
                else f"🔍 Hỏi Gia sư AI về bẫy trong câu này (Câu {q_num})"
            )
            if st.button(
                btn_label,
                key=f"btn_lis_ai_{exam.id}_{d.question_id}",
                use_container_width=True,
            ):
                with st.spinner(f"🤖 Gia sư AI đang soi Audioscript và phân tích bẫy Câu {q_num}..."):
                    expl_resp = self._controller.explain_question(
                        exam=exam,
                        question_id=d.question_id,
                        user_answer=d.user_answer,
                        user_id=user_id,
                    )
                if expl_resp.success and expl_resp.data:
                    ai_cache[d.question_id] = expl_resp.data
                    st.session_state["listening_ai_explanations"] = ai_cache
                    trigger_full_rerun()
                    return
                else:
                    st.warning(expl_resp.message or "Không thể kết nối Gia sư AI lúc này.")

    @staticmethod
    def _render_question_result_card(detail: ListeningQuestionResult, q_num: int) -> None:
        """Render thẻ ĐÚNG/SAI kèm mốc [timestamp] và dẫn chứng Audioscript chuẩn."""
        safe_stem = html.escape(detail.stem)
        safe_user = html.escape(detail.user_answer)
        safe_accepted = html.escape(", ".join(detail.correct_answers))
        safe_expl = html.escape(detail.explanation)
        ts_badge = (
            f"<span style='background:#0F172A; color:#38BDF8; font-family:monospace; padding:2px 8px; border-radius:6px; font-size:0.75rem; margin-left:8px;'>"
            f"[{html.escape(detail.timestamp)}]</span>"
            if detail.timestamp
            else ""
        )

        if detail.is_correct:
            bg = "#F0FDF4"
            border = "#16A34A"
            text_color = "#15803D"
            status = f"✅ Câu {q_num} — ĐÚNG • Đáp án của bạn: {safe_user}"
        else:
            bg = "#FEF2F2"
            border = "#DC2626"
            text_color = "#B91C1C"
            status = f"❌ Câu {q_num} — SAI • Bạn điền: {safe_user} | Đáp án chấp nhận: {safe_accepted}"

        st.markdown(
            f"""
            <div style="background: {bg}; border-left: 4px solid {border}; border-radius: 8px; padding: 12px 16px; margin: 10px 0 6px 0; font-size: 0.88rem;">
                <div style="font-weight: 800; color: {text_color}; margin-bottom: 4px;">
                    {status}{ts_badge}
                </div>
                <div style="color: #0F172A; font-weight: 600; margin-bottom: 4px;">{safe_stem}</div>
                <div style="color: #334155; line-height: 1.55;">
                    <strong>📌 Giải thích chuẩn:</strong> {safe_expl}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_listening_ai_card(self, expl: ListeningExplanationResult) -> None:
        """Render 3 phần phân tích từ Gia sư AI: Trap Analysis, Audioscript Evidence & Knowledge Notes."""
        sections: List[Tuple[str, str]] = [
            ("🔍 Phân tích bẫy nghe (Trap Analysis)", expl.trap_analysis),
            ("📌 Lời thoại dẫn chứng (Audioscript Evidence)", expl.audioscript_evidence),
            ("💡 Mẹo Ngữ âm & Từ vựng", expl.knowledge_notes),
        ]
        blocks_html = "".join(
            f"<div style='margin-bottom: 8px;'><strong>{html.escape(title)}:</strong><br/>{self._format_safe_markdown(body)}</div>"
            for title, body in sections
            if str(body or "").strip()
        )
        if not blocks_html:
            blocks_html = self._format_safe_markdown(expl.full_explanation)

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1.5px solid #93C5FD; border-radius: 10px; padding: 14px 16px; margin: 6px 0 10px 0;">
                <div style="font-size: 0.92rem; font-weight: 800; color: #1D4ED8; margin-bottom: 8px;">
                    ✨ Gia sư AI Phân tích Bẫy Nghe &amp; Ngữ âm
                </div>
                <div style="font-size: 0.88rem; color: #334155; line-height: 1.65;">
                    {blocks_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_audioscript_qa_expander(
        self,
        exam: ListeningExam,
        selected_sections: List[ListeningSection],
        user_id: Union[str, int],
    ) -> None:
        """Màn hình 5: Khung Hỏi đáp 1-1 với Gia sư AI về lời thoại Audioscript."""
        qa_history: List[Dict[str, str]] = st.session_state.setdefault("listening_qa_history", [])
        with st.expander("💬 Trao đổi 1-1 với Gia sư AI về Audioscript", expanded=bool(qa_history)):
            section_options: List[Optional[int]] = [None] + [s.section_order for s in selected_sections]
            sec_title_map = {s.section_order: f"Recording {s.section_order}: {s.title}" for s in selected_sections}

            target_section_order = st.selectbox(
                "Chọn Recording muốn hỏi (hoặc để Tất cả):",
                options=section_options,
                index=0,
                format_func=lambda o: "Tất cả Recording đã chọn" if o is None else sec_title_map.get(o, f"Recording {o}"),
                key=f"listening_qa_sec_select_{exam.id}",
            )

            for msg in qa_history:
                role = msg.get("role", "assistant")
                avatar = "👤" if role == "user" else "🤖"
                with st.chat_message(role, avatar=avatar):
                    st.markdown(msg.get("content", ""))

            with st.form(key=f"listening_qa_form_{exam.id}", clear_on_submit=True):
                user_query = st.text_input(
                    "Đặt câu hỏi về cách nối âm, nuốt âm, từ vựng hoặc bẫy nghe trong Audioscript...",
                    placeholder="Ví dụ: Giải thích bẫy tự sửa lời hoặc cách nối âm ở mốc 00:30...",
                    key=f"listening_qa_input_{exam.id}",
                )
                submitted = st.form_submit_button(
                    "📩 Gửi câu hỏi cho Gia sư AI",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                clean_q = (user_query or "").strip()
                if not clean_q:
                    st.warning("Vui lòng nhập câu hỏi trước khi gửi cho Gia sư AI.")
                    return

                with st.spinner("🤖 Gia sư AI đang phân tích Audioscript..."):
                    reply_resp = self._controller.ask_ai_about_audioscript(
                        exam=exam,
                        user_query=clean_q,
                        section_order=target_section_order,
                        user_id=user_id,
                    )

                if reply_resp.success and reply_resp.data:
                    qa_history.append({"role": "user", "content": clean_q})
                    qa_history.append({"role": "assistant", "content": reply_resp.data})
                    st.session_state["listening_qa_history"] = qa_history
                    trigger_full_rerun()
                else:
                    st.warning(reply_resp.message or "Gia sư AI hiện chưa thể phản hồi, vui lòng thử lại.")
