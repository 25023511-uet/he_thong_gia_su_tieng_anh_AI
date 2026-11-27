"""
Reading Comprehension View Module (Presentation Layer)
Giao diện Luyện Đọc hiểu chuẩn Cambridge IELTS (IELTS Reading Coach) theo HUONG_DAN_UI_READING.md:
1. Danh mục bài đọc: Làm Full Test 40 câu (3 Passages, 60 phút) hoặc tích chọn Checkbox từng Passage (kèm Badge Tags).
2. Không gian làm bài chia đôi (Split Layout): hai cột cuộn độc lập song song 620px, chuyển Passage mượt mà.
3. Bộ đếm giờ (Countdown Timer 60 phút / 20 phút mỗi Passage) với tự động nộp bài khi hết giờ.
4. Chấm điểm tức thì & quy đổi IELTS Band Score (1.0 - 9.0) + chi tiết từng Passage.
5. Nhờ Gia sư AI phân tích chuyên sâu lỗi sai, trích dẫn dẫn chứng và từ vựng mở rộng + Chat 1-1 về bài đọc.
"""

from __future__ import annotations

import html
import inspect
import re
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import streamlit as st

from controllers.reading_controller import ReadingController
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestion,
    ReadingQuestionResult,
    ReadingQuestionType,
    ReadingTest,
    ReadingTestGradingResult,
)
from ui.ielts_shared import (
    format_duration,
    format_safe_markdown,
    has_streamlit_context,
    render_countdown_badge,
    render_elapsed_badge,
    render_overall_score_banner,
    render_tag_badges_html,
    trigger_full_rerun,
)
from ui.state_manager import SessionStateManager


def _resolve_reading_controller() -> Optional[ReadingController]:
    """Lấy ReadingController đang hoạt động để phục vụ tự động nộp bài khi hết giờ."""
    ctrl = st.session_state.get("_reading_active_controller")
    if ctrl is not None:
        return ctrl
    container = st.session_state.get("app_container")
    return getattr(container, "reading_controller", None) if container else None


def _grade_and_store_reading_test(
    controller: ReadingController,
    active_test: ReadingTest,
    selected_passages: List[ReadingPassage],
    user_answers: Dict[str, str],
    time_taken_seconds: int,
    auto_submitted: bool = False,
    user_id: Optional[Union[str, int]] = None,
) -> Optional[ReadingTestGradingResult]:
    """Chấm điểm toàn bộ các Passage đã chọn và đồng bộ vào session_state."""
    selected_numbers = [p.passage_number for p in selected_passages] if selected_passages else None
    resolved_uid = user_id if user_id is not None else st.session_state.get("_reading_active_user_id")
    grade_resp = controller.grade_full_test(
        test=active_test,
        user_answers=user_answers,
        selected_passage_numbers=selected_numbers,
        time_taken_seconds=time_taken_seconds,
        user_id=resolved_uid,
    )
    if not grade_resp.success or not grade_resp.data:
        return None

    test_res = grade_resp.data
    st.session_state["reading_test_result"] = test_res
    st.session_state["reading_auto_submitted"] = auto_submitted
    st.session_state["reading_confirm_early_submit"] = False

    active_p: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
    if active_p is not None and test_res.passage_results:
        matched = next(
            (pr for pr in test_res.passage_results if pr.passage_id == active_p.id),
            test_res.passage_results[0],
        )
        st.session_state["reading_result"] = matched
    elif test_res.passage_results:
        st.session_state["reading_result"] = test_res.passage_results[0]
    return test_res


def _reading_countdown_timer_impl() -> None:
    """Bộ đếm ngược thời gian làm bài IELTS Reading và tự động nộp khi hết giờ."""
    if st.session_state.get("reading_test_result") is not None:
        return

    limit_sec = int(st.session_state.get("reading_duration_limit_sec") or 3600)
    start_ts = st.session_state.get("reading_start_time")
    if start_ts is None:
        start_ts = time.time()
        st.session_state["reading_start_time"] = start_ts

    elapsed = max(0, int(time.time() - start_ts))
    remaining = max(0, limit_sec - elapsed)
    render_countdown_badge(
        remaining,
        prefix_label="⏳ Thời gian làm bài còn lại:",
        warn_threshold_sec=300,
    )

    if remaining <= 0 and st.session_state.get("reading_test_result") is None:
        controller = _resolve_reading_controller()
        active_test: Optional[ReadingTest] = st.session_state.get("reading_active_test")
        selected_passages: List[ReadingPassage] = st.session_state.get("reading_selected_passages") or []
        user_answers: Dict[str, str] = st.session_state.get("reading_answers") or {}
        if controller is not None and active_test is not None:
            stored = _grade_and_store_reading_test(
                controller=controller,
                active_test=active_test,
                selected_passages=selected_passages,
                user_answers=user_answers,
                time_taken_seconds=limit_sec,
                auto_submitted=True,
            )
            if stored is not None:
                trigger_full_rerun()


if hasattr(st, "fragment") and callable(st.fragment):
    _reading_countdown_timer_fragment = st.fragment(run_every=1)(_reading_countdown_timer_impl)
else:
    _reading_countdown_timer_fragment = _reading_countdown_timer_impl


class ReadingView:
    """Giao diện Luyện Đọc hiểu IELTS theo chuẩn Design System PrepAI & HUONG_DAN_UI_READING.md."""

    def __init__(self, reading_controller: Optional[ReadingController] = None) -> None:
        self._controller: ReadingController = reading_controller or ReadingController()

    @staticmethod
    def _format_duration(seconds: Optional[int]) -> str:
        """Định dạng thời gian làm bài sang tiếng Việt dễ đọc."""
        return format_duration(seconds)

    @staticmethod
    def _format_safe_markdown(text: str) -> str:
        """Escape HTML chống XSS trước khi chuyển đổi Markdown cơ bản sang HTML an toàn."""
        return format_safe_markdown(text)

    @staticmethod
    def _format_passage_html(raw_text: str) -> str:
        """Escape HTML chống XSS và ghép các dòng bị ngắt cứng để hiển thị đoạn văn mạch lạc."""
        normalized = str(raw_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
        if not normalized:
            return ""
        escaped = html.escape(normalized)
        blocks = [b.strip() for b in re.split(r"\n\s*\n", escaped) if b.strip()]
        paragraphs: List[str] = []

        for block in blocks:
            lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
            current_lines: List[str] = []
            for idx, line in enumerate(lines):
                is_short_title = (
                    idx == 0
                    and len(line) < 80
                    and not line.endswith((".", "!", "?", ":", ";"))
                )
                is_para_label = bool(re.match(r"^[A-Z]\.\s", line))
                if is_short_title:
                    paragraphs.append(line)
                    continue
                if is_para_label and current_lines:
                    paragraphs.append(" ".join(current_lines))
                    current_lines = [line]
                else:
                    current_lines.append(line)
            if current_lines:
                paragraphs.append(" ".join(current_lines))

        return "<br/><br/>".join(paragraphs)

    def render(self, user_id: Union[str, int] = 1) -> None:
        """Render toàn bộ màn hình Luyện Đọc hiểu IELTS (Chọn đề/Passage hoặc Phòng làm bài)."""
        st.session_state["_reading_active_controller"] = self._controller
        st.session_state["_reading_active_user_id"] = user_id
        self._render_header()

        if not st.session_state.get("reading_in_progress", False):
            tests = self._load_tests()
            if not tests:
                st.error("Không thể tải ngân hàng đề thi Reading. Vui lòng kiểm tra data/reading_bank.json.")
                return
            self._render_selection_screen(tests)
            return

        active_test: Optional[ReadingTest] = st.session_state.get("reading_active_test")
        selected_passages: List[ReadingPassage] = st.session_state.get("reading_selected_passages") or []
        if active_test is None or not selected_passages:
            st.session_state["reading_in_progress"] = False
            trigger_full_rerun()
            return

        self._render_practice_workspace(active_test, selected_passages, user_id=user_id)

    def _load_tests(self) -> List[ReadingTest]:
        """Nạp danh sách đề thi IELTS Reading Full Test từ controller (fallback sang passages nếu cần)."""
        if hasattr(self._controller, "get_all_tests"):
            resp = self._controller.get_all_tests()
            if resp.success and resp.data:
                return list(resp.data)

        p_resp = (
            self._controller.get_all_passages()
            if hasattr(self._controller, "get_all_passages")
            else self._controller.get_fallback_passages()
        )
        if p_resp.success and p_resp.data:
            passages = list(p_resp.data)
            return [
                ReadingTest(
                    id="ielts_actual_test_01",
                    title="IELTS Academic Reading Practice Test",
                    duration_minutes=60,
                    total_questions=sum(len(p.questions) for p in passages),
                    passages=passages,
                )
            ]
        return []

    @staticmethod
    def _get_passage_tags(passage: ReadingPassage) -> List[str]:
        """Lấy danh sách huy hiệu tags của Passage (ưu tiên trường tags, fallback supported_types)."""
        if passage.tags:
            return list(passage.tags)
        return [
            f"#[Reading] {ReadingQuestionType.get_display_name(qt)}"
            for qt in passage.supported_types
        ]

    @staticmethod
    def _clear_passage_widget_keys(passages: List[ReadingPassage]) -> None:
        """Xóa toàn bộ radio/text widget keys của danh sách Passages khi làm lại hoặc đổi đề."""
        target_ids = {p.id for p in passages}
        prefixes = tuple(f"reading_radio_{pid}_" for pid in target_ids) + tuple(
            f"reading_text_{pid}_" for pid in target_ids
        )
        for key in list(st.session_state.keys()):
            if str(key).startswith(prefixes):
                del st.session_state[key]

    def _start_reading_session(
        self,
        test: ReadingTest,
        chosen_passages: List[ReadingPassage],
        duration_seconds: int,
    ) -> None:
        """Khởi tạo phiên làm bài mới cho Full Test hoặc tập hợp Passage đã tích chọn."""
        self._clear_passage_widget_keys(test.passages)
        ordered = sorted(chosen_passages, key=lambda p: p.passage_number)
        st.session_state["reading_active_test"] = test
        st.session_state["reading_selected_passages"] = ordered
        st.session_state["reading_active_passage_idx"] = 0
        st.session_state["reading_active_passage"] = ordered[0]
        st.session_state["reading_in_progress"] = True
        st.session_state["reading_answers"] = {}
        st.session_state["reading_result"] = None
        st.session_state["reading_test_result"] = None
        st.session_state["reading_ai_explanations"] = {}
        st.session_state["reading_qa_history"] = []
        st.session_state["reading_duration_limit_sec"] = max(60, int(duration_seconds))
        st.session_state["reading_start_time"] = time.time()
        st.session_state["reading_auto_submitted"] = False
        st.session_state["reading_confirm_early_submit"] = False

    @staticmethod
    def _switch_to_passage(
        target_idx: int,
        selected_passages: List[ReadingPassage],
        test_result: Optional[ReadingTestGradingResult],
    ) -> None:
        """Chuyển sang Passage theo index mà vẫn giữ nguyên toàn bộ câu trả lời đã điền."""
        if not selected_passages:
            return
        clamped = max(0, min(len(selected_passages) - 1, int(target_idx)))
        target_p = selected_passages[clamped]
        st.session_state["reading_active_passage_idx"] = clamped
        st.session_state["reading_active_passage"] = target_p
        if test_result and test_result.passage_results:
            st.session_state["reading_result"] = next(
                (pr for pr in test_result.passage_results if pr.passage_id == target_p.id),
                None,
            )

    def _render_header(self) -> None:
        """Hiển thị tiêu đề phân hệ IELTS Reading Coach."""
        st.markdown(
            """
            <div style="margin-bottom: 14px;">
                <h2 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #0F172A;">
                    📖 Luyện Đọc hiểu IELTS (Reading Coach)
                </h2>
                <div style="font-size: 0.9rem; color: #64748B; margin-top: 4px;">
                    Hỗ trợ làm Full Test 40 câu (3 Passages - 60 phút) hoặc tích chọn từng Passage ➔ Chấm Band Score tức thì ➔ AI phân tích bẫy &amp; dẫn chứng.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_selection_screen(self, tests: List[ReadingTest]) -> None:
        """Màn hình 1: Chọn Đề thi Full Test hoặc tích chọn Checkbox từng Passage kèm Tags."""
        test_map = {t.id: t for t in tests}
        test_ids = [t.id for t in tests]

        if len(tests) > 1:
            selected_test_id = st.selectbox(
                "📚 Chọn bộ đề IELTS Reading:",
                options=test_ids,
                index=0,
                format_func=lambda tid: f"{test_map[tid].title} ({test_map[tid].total_questions} câu • {test_map[tid].duration_minutes} phút)",
                key="reading_test_selectbox",
            )
            test = test_map[selected_test_id]
        else:
            test = tests[0]

        safe_title = html.escape(test.title)
        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 16px 20px; margin-bottom: 16px;">
                <div style="font-size: 1.12rem; font-weight: 800; color: #1D4ED8; margin-bottom: 6px;">
                    {safe_title}
                </div>
                <div style="display: flex; flex-wrap: wrap; gap: 20px; font-size: 0.88rem; color: #334155;">
                    <div><strong>Số phần:</strong> {len(test.passages)} Passages</div>
                    <div><strong>Tổng số câu hỏi:</strong> {test.total_questions} câu chuẩn Cambridge</div>
                    <div><strong>Thời gian chuẩn:</strong> {test.duration_minutes} phút</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button(
            f"🚀 Làm toàn bộ bài thi (Full Test - {test.total_questions} câu, {test.duration_minutes} phút)",
            key=f"btn_reading_full_{test.id}",
            type="primary",
            use_container_width=True,
        ):
            self._start_reading_session(
                test=test,
                chosen_passages=list(test.passages),
                duration_seconds=test.duration_minutes * 60,
            )
            trigger_full_rerun()
            return

        col_title, col_all, col_none = st.columns([3.0, 1.0, 1.0])
        with col_title:
            st.markdown(
                "<div style='font-size: 0.95rem; font-weight: 700; color: #0F172A; margin: 14px 0 6px 0;'>Hoặc tích chọn Checkbox từng Passage muốn luyện tập:</div>",
                unsafe_allow_html=True,
            )
        with col_all:
            if st.button("☑️ Chọn tất cả", key=f"btn_reading_select_all_{test.id}", use_container_width=True):
                for p in test.passages:
                    st.session_state[f"cb_reading_{test.id}_{p.id}"] = True
                trigger_full_rerun()
                return
        with col_none:
            if st.button("⬜ Bỏ chọn", key=f"btn_reading_clear_all_{test.id}", use_container_width=True):
                for p in test.passages:
                    st.session_state[f"cb_reading_{test.id}_{p.id}"] = False
                trigger_full_rerun()
                return

        checked_passages: List[ReadingPassage] = []
        for p in test.passages:
            with st.container(border=True):
                col_cb, col_info = st.columns([1.6, 3.4])
                with col_cb:
                    is_selected = st.checkbox(
                        f"{p.title} ({len(p.questions)} câu hỏi)",
                        value=True,
                        key=f"cb_reading_{test.id}_{p.id}",
                    )
                    if is_selected:
                        checked_passages.append(p)
                with col_info:
                    tags_html = render_tag_badges_html(self._get_passage_tags(p))
                    safe_topic = html.escape(p.topic or "Academic Reading")
                    safe_level = html.escape(p.level or "IELTS Academic")
                    st.markdown(
                        f"<div>{tags_html}</div>"
                        f"<div style='font-size: 0.82rem; color: #64748B; margin-top: 6px;'>"
                        f"Chủ đề: {safe_topic} • Trình độ: {safe_level}</div>",
                        unsafe_allow_html=True,
                    )

        chosen_q_count = sum(len(p.questions) for p in checked_passages)
        dur_sec = (
            test.duration_minutes * 60
            if len(checked_passages) == len(test.passages)
            else len(checked_passages) * 20 * 60
        )
        start_label = (
            f"📖 Bắt đầu luyện tập ({len(checked_passages)} Passage • {chosen_q_count} câu • {dur_sec // 60} phút)"
            if checked_passages
            else "📖 Bắt đầu luyện tập các Passage đã chọn"
        )

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        if st.button(
            start_label,
            key=f"btn_reading_start_selected_{test.id}",
            use_container_width=True,
        ):
            if not checked_passages:
                st.warning("Vui lòng tích chọn ít nhất 1 Passage để bắt đầu làm bài!")
                return

            self._start_reading_session(
                test=test,
                chosen_passages=checked_passages,
                duration_seconds=dur_sec,
            )
            trigger_full_rerun()

    def _render_practice_workspace(
        self,
        active_test: ReadingTest,
        selected_passages: List[ReadingPassage],
        user_id: Union[str, int],
    ) -> None:
        """Màn hình 2+: Không gian làm bài chia đôi, chuyển Passage, chấm điểm Band Score & AI Coach."""
        active_idx = int(st.session_state.get("reading_active_passage_idx", 0) or 0)
        if active_idx < 0 or active_idx >= len(selected_passages):
            active_idx = 0
        active_passage = selected_passages[active_idx]
        st.session_state["reading_active_passage_idx"] = active_idx
        st.session_state["reading_active_passage"] = active_passage

        test_result: Optional[ReadingTestGradingResult] = st.session_state.get("reading_test_result")
        is_submitted = test_result is not None
        user_answers: Dict[str, str] = st.session_state.setdefault("reading_answers", {})

        total_qs_selected = sum(len(p.questions) for p in selected_passages)
        answered_total = sum(
            1
            for p in selected_passages
            for q in p.questions
            if str(user_answers.get(q.id, "")).strip()
        )

        col_back, col_timer, col_progress = st.columns([1.4, 2.2, 1.4])
        with col_back:
            if st.button("⬅️ Chọn lại đề / Passage", key="btn_reading_back_top", use_container_width=True):
                SessionStateManager.reset_reading_session_state(clear_passage=True)
                trigger_full_rerun()
                return
        with col_timer:
            if is_submitted and test_result is not None:
                if test_result.time_taken_seconds is not None:
                    render_elapsed_badge(test_result.time_taken_seconds, prefix_label="⏱️ Thời gian hoàn thành:")
            else:
                if has_streamlit_context():
                    _reading_countdown_timer_fragment()
                else:
                    _reading_countdown_timer_impl()
        with col_progress:
            st.markdown(
                f"""
                <div style="text-align: right; font-size: 0.88rem; font-weight: 700; color: #334155; padding-top: 6px;">
                    📝 Đã trả lời: <span style="color: #1D4ED8;">{answered_total} / {total_qs_selected}</span> câu
                </div>
                """,
                unsafe_allow_html=True,
            )

        if is_submitted and test_result is not None:
            self._render_test_result_header(test_result)

        # Bộ chuyển đổi Passage ở thanh trên khi làm nhiều hơn 1 Passage
        q_offsets = self._compute_question_offsets(selected_passages)
        if len(selected_passages) > 1:
            nav_cols = st.columns(len(selected_passages))
            for idx, p in enumerate(selected_passages):
                ans_in_p = sum(1 for q in p.questions if str(user_answers.get(q.id, "")).strip())
                btn_type = "primary" if idx == active_idx else "secondary"
                with nav_cols[idx]:
                    if st.button(
                        f"Passage {p.passage_number} ({ans_in_p}/{len(p.questions)})",
                        key=f"btn_switch_reading_p_{p.id}",
                        type=btn_type,
                        use_container_width=True,
                    ):
                        self._switch_to_passage(idx, selected_passages, test_result)
                        trigger_full_rerun()
                        return

        self._render_split_workspace(
            active_test=active_test,
            active_passage=active_passage,
            active_idx=active_idx,
            selected_passages=selected_passages,
            q_offsets=q_offsets,
            test_result=test_result,
            user_id=user_id,
        )

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        self._render_passage_qa_expander(active_passage, user_id=user_id)

    @staticmethod
    def _compute_question_offsets(passages: List[ReadingPassage]) -> Dict[str, int]:
        """Tính số thứ tự bắt đầu của câu hỏi cho từng Passage đã chọn."""
        offsets: Dict[str, int] = {}
        current = 1
        for p in passages:
            offsets[p.id] = current
            current += len(p.questions)
        return offsets

    @staticmethod
    def _format_missing_questions_summary(
        selected_passages: List[ReadingPassage],
        user_answers: Dict[str, str],
        q_offsets: Dict[str, int],
    ) -> Tuple[int, str]:
        """Thống kê số câu bỏ trống kèm danh sách Passage và số thứ tự câu hỏi cụ thể."""
        total_missing = 0
        parts: List[str] = []
        for p in selected_passages:
            start_num = q_offsets.get(p.id, 1)
            missing_nums = [
                str(start_num + i)
                for i, q in enumerate(p.questions)
                if not str(user_answers.get(q.id, "")).strip()
            ]
            if missing_nums:
                total_missing += len(missing_nums)
                preview = ", ".join(missing_nums[:6])
                if len(missing_nums) > 6:
                    preview += ", ..."
                parts.append(f"Passage {p.passage_number} (Câu {preview})")
        return total_missing, " • ".join(parts)

    def _render_test_result_header(self, test_result: ReadingTestGradingResult) -> None:
        """Hiển thị Card Tổng kết Điểm số & IELTS Band Score + Bảng phân tích từng Passage."""
        render_overall_score_banner(
            title=f"KẾT QUẢ BÀI THI: {test_result.test_title}",
            band_score=test_result.band_score,
            score_10=test_result.score_10,
            correct_count=test_result.correct_count,
            total_questions=test_result.total_questions,
            percentage=test_result.percentage,
            time_taken_seconds=test_result.time_taken_seconds,
            summary_feedback=test_result.summary_feedback or "",
            auto_submitted=bool(st.session_state.get("reading_auto_submitted", False)),
        )

        if len(test_result.passage_results) > 1:
            p_cols = st.columns(len(test_result.passage_results))
            for idx, p_res in enumerate(test_result.passage_results):
                with p_cols[idx]:
                    band_str = f"{p_res.band_score:.1f}" if p_res.band_score is not None else "N/A"
                    st.markdown(
                        f"""
                        <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 10px 14px; margin-bottom: 12px;">
                            <div style="font-size: 0.78rem; font-weight: 700; color: #64748B;">PASSAGE {p_res.passage_number or (idx + 1)}</div>
                            <div style="font-size: 1.05rem; font-weight: 800; color: #1D4ED8; margin: 2px 0;">Band {band_str}</div>
                            <div style="font-size: 0.84rem; color: #334155;">Đúng <b>{p_res.correct_count}/{p_res.total_questions}</b> câu ({p_res.percentage}%)</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    @staticmethod
    def _open_scroll_pane(height_px: int = 620) -> Any:
        """Mở container cuộn song song (fallback nhẹ nhàng nếu môi trường test mock không hỗ trợ height)."""
        try:
            sig = inspect.signature(st.container)
            if "height" in sig.parameters:
                return st.container(height=height_px, border=False)
        except (ValueError, TypeError):
            pass
        return st.container(border=False)

    def _render_split_workspace(
        self,
        active_test: ReadingTest,
        active_passage: ReadingPassage,
        active_idx: int,
        selected_passages: List[ReadingPassage],
        q_offsets: Dict[str, int],
        test_result: Optional[ReadingTestGradingResult],
        user_id: Union[str, int],
    ) -> None:
        """Không gian làm bài chia đôi: Trái đọc bài cuộn 620px, Phải câu hỏi cuộn song song 620px."""
        col_passage, col_questions = st.columns([1, 1], gap="large")

        with col_passage:
            safe_title = html.escape(active_passage.title)
            safe_topic = html.escape(active_passage.topic or "Academic Reading")
            safe_level = html.escape(active_passage.level or "IELTS Academic")
            tags_html = render_tag_badges_html(self._get_passage_tags(active_passage))
            safe_content = self._format_passage_html(active_passage.passage)

            st.markdown(
                f"""
                <div style="height: 620px; overflow-y: auto; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; padding: 20px 24px; font-size: 0.95rem; line-height: 1.75; color: #1E293B;">
                    <h3 style="margin-top: 0; margin-bottom: 4px; color: #1D4ED8; font-weight: 800;">{safe_title}</h3>
                    <div style="font-size: 0.8rem; color: #64748B; margin-bottom: 8px;">
                        Chủ đề: {safe_topic} • Trình độ: {safe_level}
                    </div>
                    <div style="margin-bottom: 14px;">{tags_html}</div>
                    <div>{safe_content}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_questions:
            with self._open_scroll_pane(height_px=620):
                self._render_questions_column(
                    active_test=active_test,
                    active_passage=active_passage,
                    active_idx=active_idx,
                    selected_passages=selected_passages,
                    q_offsets=q_offsets,
                    test_result=test_result,
                    user_id=user_id,
                )

    def _render_questions_column(
        self,
        active_test: ReadingTest,
        active_passage: ReadingPassage,
        active_idx: int,
        selected_passages: List[ReadingPassage],
        q_offsets: Dict[str, int],
        test_result: Optional[ReadingTestGradingResult],
        user_id: Union[str, int],
    ) -> None:
        """Cột phải: Render danh sách câu hỏi, thẻ đúng/sai, điều hướng đáy & phân tích Gia sư AI."""
        if not active_passage.questions:
            st.info("Passage này hiện chưa có câu hỏi nào.")
            return

        is_submitted = test_result is not None
        passage_res: Optional[ReadingGradingResult] = None
        if test_result is not None:
            passage_res = next(
                (pr for pr in test_result.passage_results if pr.passage_id == active_passage.id),
                None,
            )

        details_by_qid: Dict[str, ReadingQuestionResult] = {}
        if passage_res is not None:
            details_by_qid = {d.question_id: d for d in passage_res.details}

        user_answers: Dict[str, str] = st.session_state.setdefault("reading_answers", {})
        ai_cache: Dict[str, ReadingExplanationResult] = st.session_state.setdefault(
            "reading_ai_explanations", {}
        )

        q_start_num = q_offsets.get(active_passage.id, 1)
        for local_idx, q in enumerate(active_passage.questions):
            global_num = q_start_num + local_idx
            q_type_label = html.escape(ReadingQuestionType.get_display_name(q.type))
            st.markdown(
                f"**Câu {global_num}** <span style='font-size:0.78rem; color:#64748B;'>({q_type_label})</span>: {html.escape(q.stem)}",
                unsafe_allow_html=True,
            )
            self._render_single_question_input(
                passage_id=active_passage.id,
                question=q,
                global_num=global_num,
                user_answers=user_answers,
                is_submitted=is_submitted,
            )

            if is_submitted and q.id in details_by_qid:
                detail = details_by_qid[q.id]
                self._render_question_feedback_card(detail)

                has_cached_ai = q.id in ai_cache
                if has_cached_ai:
                    self._render_ai_explanation_card(ai_cache[q.id])

                ai_btn_label = (
                    f"🔄 Phân tích lại với Gia sư AI (Câu {global_num})"
                    if has_cached_ai
                    else f"🤖 Nhờ AI phân tích lỗi sai & kiến thức (Câu {global_num})"
                )
                if st.button(
                    ai_btn_label,
                    key=f"btn_ai_{active_passage.id}_{q.id}",
                    use_container_width=True,
                ):
                    with st.spinner(f"🤖 Gia sư AI đang phân tích Câu {global_num} và trích dẫn bài đọc..."):
                        expl_resp = self._controller.explain_question(
                            passage=active_passage,
                            question_id=q.id,
                            user_answer=detail.user_answer,
                            user_id=user_id,
                        )
                    if expl_resp.success and expl_resp.data:
                        ai_cache[q.id] = expl_resp.data
                        st.session_state["reading_ai_explanations"] = ai_cache
                        trigger_full_rerun()
                        return
                    else:
                        st.warning(expl_resp.message or "Không thể kết nối Gia sư AI lúc này.")

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        # Nút chuyển nhanh Passage trước / tiếp theo ở cuối cột câu hỏi
        if len(selected_passages) > 1:
            col_prev, col_next = st.columns(2)
            with col_prev:
                if st.button(
                    "⬅️ Passage trước",
                    key=f"btn_reading_prev_{active_passage.id}",
                    disabled=(active_idx <= 0),
                    use_container_width=True,
                ):
                    self._switch_to_passage(active_idx - 1, selected_passages, test_result)
                    trigger_full_rerun()
                    return
            with col_next:
                if st.button(
                    "➡️ Sang Passage tiếp theo",
                    key=f"btn_reading_next_{active_passage.id}",
                    disabled=(active_idx >= len(selected_passages) - 1),
                    use_container_width=True,
                ):
                    self._switch_to_passage(active_idx + 1, selected_passages, test_result)
                    trigger_full_rerun()
                    return

        self._render_action_buttons(
            active_test=active_test,
            selected_passages=selected_passages,
            q_offsets=q_offsets,
            user_answers=user_answers,
            is_submitted=is_submitted,
        )

    @staticmethod
    def _render_single_question_input(
        passage_id: str,
        question: ReadingQuestion,
        global_num: int,
        user_answers: Dict[str, str],
        is_submitted: bool,
    ) -> None:
        """Render radio (trắc nghiệm) hoặc text_input (điền từ / trả lời ngắn)."""
        option_keys = list(question.options.keys())
        if option_keys:
            radio_key = f"reading_radio_{passage_id}_{question.id}"
            prev_choice = user_answers.get(question.id)
            default_index = option_keys.index(prev_choice) if prev_choice in option_keys else None
            selected = st.radio(
                label=f"Lựa chọn câu {global_num}",
                options=option_keys,
                index=default_index,
                format_func=lambda opt_k, opts=question.options: f"{opt_k}. {opts.get(opt_k, '')}",
                key=radio_key,
                disabled=is_submitted,
                label_visibility="collapsed",
            )
            if selected is not None and not is_submitted:
                user_answers[question.id] = selected
        else:
            text_key = f"reading_text_{passage_id}_{question.id}"
            prev_text = str(user_answers.get(question.id, ""))
            typed = st.text_input(
                label=f"Đáp án câu {global_num}",
                value=prev_text,
                placeholder="Nhập từ/cụm từ chính xác từ bài đọc...",
                key=text_key,
                disabled=is_submitted,
                label_visibility="collapsed",
            )
            if not is_submitted:
                user_answers[question.id] = str(typed or "").strip()

    @staticmethod
    def _render_question_feedback_card(detail: ReadingQuestionResult) -> None:
        """Hiển thị thẻ kết quả đúng/sai kèm dẫn chứng bài đọc có sẵn."""
        safe_user = html.escape(detail.user_answer)
        safe_correct = html.escape(detail.correct_answer)
        safe_explanation = html.escape(detail.explanation)

        if detail.is_correct:
            bg_color = "#F0FDF4"
            border_color = "#16A34A"
            text_color = "#15803D"
            status_line = f"✅ Chính xác! Đáp án đúng: {safe_correct}"
        else:
            bg_color = "#FEF2F2"
            border_color = "#DC2626"
            text_color = "#B91C1C"
            status_line = f"❌ Chưa chính xác. Bạn chọn: {safe_user} | Đáp án đúng: {safe_correct}"

        st.markdown(
            f"""
            <div style="background: {bg_color}; border-left: 4px solid {border_color}; border-radius: 6px; padding: 10px 14px; margin: 6px 0 8px 0; color: {text_color}; font-size: 0.88rem;">
                <div style="font-weight: 700; margin-bottom: 4px;">{status_line}</div>
                <div style="color: #334155; line-height: 1.55;">
                    <strong>💡 Dẫn chứng chuẩn:</strong> {safe_explanation}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_ai_explanation_card(self, expl: ReadingExplanationResult) -> None:
        """Render Box AI Phân tích Lỗi sai, Trích dẫn & Kiến thức mở rộng."""
        sections: List[Tuple[str, str]] = [
            ("🔍 Phân tích bẫy & Lời giải", expl.error_analysis),
            ("📌 Trích dẫn dẫn chứng từ bài đọc", expl.evidence_quote),
            ("💡 Từ vựng & Kiến thức mở rộng", expl.extended_knowledge),
        ]
        blocks_html = "".join(
            f"<div style='margin-bottom: 8px;'><strong>{html.escape(heading)}:</strong><br/>{self._format_safe_markdown(body)}</div>"
            for heading, body in sections
            if str(body or "").strip()
        )
        if not blocks_html:
            blocks_html = "<div>Chưa có nội dung phân tích chi tiết.</div>"

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1.5px solid #93C5FD; border-radius: 10px; padding: 14px 16px; margin-top: 8px; margin-bottom: 6px;">
                <div style="font-size: 0.92rem; font-weight: 800; color: #1D4ED8; margin-bottom: 8px;">
                    ✨ Gia sư AI Phân tích Bẫy, Dẫn chứng &amp; Kiến thức
                </div>
                <div style="font-size: 0.88rem; color: #334155; line-height: 1.65;">
                    {blocks_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_action_buttons(
        self,
        active_test: ReadingTest,
        selected_passages: List[ReadingPassage],
        q_offsets: Dict[str, int],
        user_answers: Dict[str, str],
        is_submitted: bool,
    ) -> None:
        """Hiển thị nút Nộp bài, xác nhận nộp sớm kèm chi tiết câu thiếu, hoặc Làm lại / Chọn lại."""
        if not is_submitted:
            total_missing, missing_summary = self._format_missing_questions_summary(
                selected_passages, user_answers, q_offsets
            )
            submit_clicked = st.button(
                "📤 Nộp bài & Chấm điểm",
                key=f"btn_submit_reading_{active_test.id}",
                type="primary",
                use_container_width=True,
            )
            if submit_clicked:
                if total_missing > 0:
                    st.session_state["reading_confirm_early_submit"] = True
                else:
                    self._perform_submit(active_test, selected_passages, user_answers)
                    return

            if total_missing == 0 and st.session_state.get("reading_confirm_early_submit"):
                st.session_state["reading_confirm_early_submit"] = False

            if st.session_state.get("reading_confirm_early_submit") and total_missing > 0:
                st.warning(f"Bạn còn {total_missing} câu chưa chọn đáp án: {missing_summary}!")
                if st.button(
                    "⚠️ Vẫn nộp bài ngay",
                    key=f"btn_force_submit_reading_{active_test.id}",
                    use_container_width=True,
                ):
                    self._perform_submit(active_test, selected_passages, user_answers)
        else:
            col_retry, col_reselect = st.columns(2)
            with col_retry:
                if st.button(
                    "🔄 Làm lại bài này",
                    key=f"btn_retry_reading_{active_test.id}",
                    use_container_width=True,
                ):
                    self._clear_passage_widget_keys(active_test.passages)
                    SessionStateManager.reset_reading_session_state(clear_passage=False)
                    st.session_state["reading_start_time"] = time.time()
                    trigger_full_rerun()
            with col_reselect:
                if st.button(
                    "📋 Chọn lại Passage khác",
                    key=f"btn_choose_other_reading_{active_test.id}",
                    use_container_width=True,
                ):
                    SessionStateManager.reset_reading_session_state(clear_passage=True)
                    trigger_full_rerun()

    def _perform_submit(
        self,
        active_test: ReadingTest,
        selected_passages: List[ReadingPassage],
        user_answers: Dict[str, str],
    ) -> None:
        """Tính thời gian làm bài và gọi Controller chấm điểm toàn bộ phần đã chọn."""
        start_ts = st.session_state.get("reading_start_time")
        time_taken = max(0, int(time.time() - start_ts)) if start_ts is not None else 0
        stored = _grade_and_store_reading_test(
            controller=self._controller,
            active_test=active_test,
            selected_passages=selected_passages,
            user_answers=user_answers,
            time_taken_seconds=time_taken,
            auto_submitted=False,
        )
        if stored is None:
            st.error("Có lỗi khi chấm điểm bài đọc. Vui lòng thử lại.")
            return
        trigger_full_rerun()

    def _render_passage_qa_expander(self, passage: ReadingPassage, user_id: Union[str, int]) -> None:
        """Khung Hỏi đáp nhanh 1-1 với Gia sư AI về Passage đang xem."""
        qa_history: List[Dict[str, str]] = st.session_state.setdefault("reading_qa_history", [])
        passage_label = f"Passage {passage.passage_number}"
        with st.expander(
            f"💬 Hỏi đáp 1-1 với Gia sư AI về {passage_label}: {passage.title}",
            expanded=bool(qa_history),
        ):
            for msg in qa_history:
                role = msg.get("role", "assistant")
                avatar = "👤" if role == "user" else "🤖"
                p_tag = msg.get("passage_label")
                with st.chat_message(role, avatar=avatar):
                    if p_tag and role == "user":
                        st.caption(f"Ngữ cảnh: {p_tag}")
                    st.markdown(msg.get("content", ""))

            with st.form(key=f"reading_qa_form_{passage.id}", clear_on_submit=True):
                user_query = st.text_input(
                    f"Nhập câu hỏi về từ vựng, ngữ pháp hoặc ý nghĩa {passage_label}...",
                    placeholder="Ví dụ: Dịch giúp em đoạn C sang tiếng Việt hoặc giải thích từ 'olfaction'...",
                    key=f"reading_qa_input_{passage.id}",
                )
                submitted_qa = st.form_submit_button(
                    "📩 Gửi câu hỏi cho Gia sư AI",
                    type="primary",
                    use_container_width=True,
                )

            if submitted_qa:
                clean_q = (user_query or "").strip()
                if not clean_q:
                    st.warning("Vui lòng nhập câu hỏi trước khi gửi cho Gia sư AI.")
                    return

                with st.spinner("🤖 Gia sư AI đang đọc lại bài khóa và soạn câu trả lời..."):
                    qa_resp = self._controller.ask_ai_about_passage(
                        passage=passage,
                        user_query=clean_q,
                        user_id=user_id,
                    )

                if qa_resp.success and qa_resp.data:
                    qa_history.append({"role": "user", "content": clean_q, "passage_label": passage_label})
                    qa_history.append({"role": "assistant", "content": qa_resp.data, "passage_label": passage_label})
                    st.session_state["reading_qa_history"] = qa_history
                    trigger_full_rerun()
                else:
                    st.warning(qa_resp.message or "Gia sư AI hiện chưa thể phản hồi, vui lòng thử lại.")
