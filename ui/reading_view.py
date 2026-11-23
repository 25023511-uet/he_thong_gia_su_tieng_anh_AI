"""
Reading Comprehension View Module (Presentation Layer)
Giao diện Luyện Đọc hiểu IELTS (Split View 2 cột) theo luồng nghiệp vụ mới:
1. Chọn bài đọc IELTS mẫu có sẵn (Metadata Card + Bộ đếm giờ làm bài).
2. Không gian làm bài chia đôi: Cột trái đọc bài khóa cuộn độc lập, Cột phải trả lời câu hỏi.
3. Nộp bài & Chấm điểm tức thì dựa trên bộ đáp án chuẩn có sẵn.
4. Nhờ Gia sư AI phân tích chuyên sâu lỗi sai, trích dẫn dẫn chứng và mở rộng kiến thức.
5. Khung hỏi đáp tự do 1-1 với Gia sư AI về bài đọc đang học.
"""

from __future__ import annotations

import html
import re
import time
from typing import Any, Dict, List, Optional, Union

import streamlit as st

from controllers.reading_controller import ReadingController
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestionResult,
    ReadingQuestionType,
)
from ui.state_manager import SessionStateManager


def _has_streamlit_context() -> bool:
    """Kiểm tra đang chạy trong phiên ScriptRunContext thực của Streamlit hay không."""
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx

        return get_script_run_ctx() is not None
    except Exception:
        return False


def _render_reading_timer_badge(elapsed_sec: int, prefix_label: str = "⏱️ Thời gian làm bài:") -> None:
    """Render badge đồng hồ chuẩn Design System PrepAI."""
    mins, secs = divmod(max(0, int(elapsed_sec)), 60)
    st.markdown(
        f"""
        <div style="display: inline-flex; align-items: center; gap: 8px; background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 20px; padding: 4px 14px; font-size: 0.85rem; font-weight: 700; color: #1D4ED8; margin-bottom: 12px;">
            <span>{html.escape(prefix_label)}</span>
            <span style="font-family: monospace; font-size: 0.95rem;">{mins:02d}:{secs:02d}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _reading_live_timer_impl() -> None:
    start_ts = st.session_state.get("reading_start_time")
    if start_ts is None:
        start_ts = time.time()
        st.session_state["reading_start_time"] = start_ts
    elapsed = max(0, int(time.time() - start_ts))
    _render_reading_timer_badge(elapsed)


if hasattr(st, "fragment") and callable(st.fragment):
    _reading_live_timer_fragment = st.fragment(run_every=1)(_reading_live_timer_impl)
else:
    _reading_live_timer_fragment = _reading_live_timer_impl


class ReadingView:
    """Giao diện Luyện Đọc hiểu IELTS theo chuẩn Design System PrepAI."""

    def __init__(self, reading_controller: Optional[ReadingController] = None) -> None:
        self._controller: ReadingController = reading_controller or ReadingController()

    def render(self, user_id: Union[str, int] = 1) -> None:
        """Render toàn bộ màn hình Luyện Đọc hiểu IELTS."""
        self._render_header()

        passages = self._load_passages()
        if not passages:
            st.error("Không thể tải danh sách bài đọc mẫu. Vui lòng kiểm tra CSDL hoặc reading_bank.json.")
            return

        selected_passage = self._render_passage_selector_and_metadata(passages)
        if selected_passage is None:
            return

        self._ensure_active_passage(selected_passage)
        active_passage: ReadingPassage = st.session_state["reading_active_passage"]

        grading_result: Optional[ReadingGradingResult] = st.session_state.get("reading_result")
        is_submitted = grading_result is not None
        final_seconds = grading_result.time_taken_seconds if grading_result else None

        self._render_live_timer(is_submitted=is_submitted, final_seconds=final_seconds)
        self._render_split_workspace(active_passage, user_id=user_id)

        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        self._render_passage_qa_expander(active_passage, user_id=user_id)

    def _load_passages(self) -> List[ReadingPassage]:
        """Nạp danh sách bài đọc từ ReadingController."""
        if hasattr(self._controller, "get_all_passages"):
            resp = self._controller.get_all_passages()
        else:
            resp = self._controller.get_fallback_passages()
        if not resp.success or not resp.data:
            return []
        return list(resp.data)

    def _render_header(self) -> None:
        """Hiển thị tiêu đề phân hệ Reading."""
        st.markdown(
            """
            <div style="margin-bottom: 14px;">
                <h2 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #0F172A;">
                    📖 Luyện Đọc hiểu IELTS (Reading Comprehension)
                </h2>
                <div style="font-size: 0.9rem; color: #64748B; margin-top: 4px;">
                    Chọn bài đọc IELTS chuẩn hóa ➔ Làm bài &amp; Chấm điểm tức thì ➔ Nhờ Gia sư AI phân tích bẫy và mở rộng kiến thức.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_passage_selector_and_metadata(
        self,
        passages: List[ReadingPassage],
    ) -> Optional[ReadingPassage]:
        """Thanh chọn bài đọc IELTS và Card Metadata chi tiết."""
        passage_map: Dict[str, ReadingPassage] = {p.id: p for p in passages}
        passage_ids = [p.id for p in passages]

        current_active: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        default_idx = 0
        if current_active is not None and current_active.id in passage_ids:
            default_idx = passage_ids.index(current_active.id)

        selected_id = st.selectbox(
            "📚 Chọn bài đọc IELTS:",
            options=passage_ids,
            index=default_idx,
            format_func=lambda pid: f"{passage_map[pid].title} ({passage_map[pid].level})",
            key="reading_offline_selectbox",
        )
        selected_passage = passage_map.get(selected_id)
        if selected_passage is None:
            return None

        safe_topic = html.escape(selected_passage.topic)
        safe_level = html.escape(selected_passage.level)
        badges_html = "".join(
            f'<span style="display:inline-block; background:#EFF6FF; color:#1D4ED8; '
            f'border:1px solid #BFDBFE; border-radius:999px; padding:2px 10px; '
            f'font-size:0.76rem; font-weight:600; margin-right:6px; margin-top:4px;">'
            f'{html.escape(ReadingQuestionType.get_display_name(q_type))}</span>'
            for q_type in selected_passage.supported_types
        )

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px; padding: 14px 16px; margin: 8px 0 12px 0;">
                <div style="display: flex; flex-wrap: wrap; gap: 18px; font-size: 0.88rem; color: #334155;">
                    <div><strong style="color: #0F172A;">Chủ đề:</strong> {safe_topic}</div>
                    <div><strong style="color: #0F172A;">Trình độ:</strong> {safe_level}</div>
                    <div><strong style="color: #0F172A;">Số câu hỏi:</strong> {len(selected_passage.questions)} câu</div>
                </div>
                <div style="margin-top: 8px;">{badges_html}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return selected_passage

    def _ensure_active_passage(self, selected_passage: ReadingPassage) -> None:
        """Đồng bộ bài đọc đang chọn và reset trạng thái làm bài khi đổi bài."""
        current_active: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        if current_active is None or current_active.id != selected_passage.id:
            self._clear_radio_widget_keys(current_active)
            self._clear_radio_widget_keys(selected_passage)
            st.session_state["reading_active_passage"] = selected_passage
            st.session_state["reading_answers"] = {}
            st.session_state["reading_result"] = None
            st.session_state["reading_ai_explanations"] = {}
            st.session_state["reading_qa_history"] = []
            st.session_state["reading_start_time"] = time.time()
        elif st.session_state.get("reading_start_time") is None:
            st.session_state["reading_start_time"] = time.time()

    @staticmethod
    def _clear_radio_widget_keys(passage: Optional[ReadingPassage]) -> None:
        """Xóa các key radio cũ của bài đọc để reset lựa chọn sạch sẽ."""
        if passage is None:
            return
        for q in passage.questions:
            radio_key = f"reading_radio_{passage.id}_{q.id}"
            if radio_key in st.session_state:
                del st.session_state[radio_key]

    @staticmethod
    def _format_duration(seconds: Optional[int]) -> str:
        """Định dạng thời gian làm bài sang tiếng Việt dễ đọc."""
        total_sec = max(0, int(seconds or 0))
        mins, secs = divmod(total_sec, 60)
        if mins == 0:
            return f"{secs} giây"
        return f"{mins} phút {secs:02d} giây"

    @staticmethod
    def _render_timer_badge_html(elapsed_sec: int, prefix_label: str = "⏱️ Thời gian làm bài:") -> None:
        """Render badge đồng hồ chuẩn Design System PrepAI."""
        _render_reading_timer_badge(elapsed_sec, prefix_label=prefix_label)

    def _render_live_timer(self, is_submitted: bool, final_seconds: Optional[int]) -> None:
        """Hiển thị bộ đếm giờ thời gian thực bằng st.fragment (hoặc chốt thời gian khi đã nộp)."""
        if is_submitted:
            if final_seconds is not None:
                _render_reading_timer_badge(final_seconds, prefix_label="⏱️ Thời gian hoàn thành:")
            return

        if _has_streamlit_context():
            _reading_live_timer_fragment()
        else:
            _reading_live_timer_impl()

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

    @staticmethod
    def _format_safe_markdown(text: str) -> str:
        """Escape HTML chống XSS trước khi chuyển đổi Markdown cơ bản sang HTML an toàn."""
        safe = html.escape(str(text or "").strip())
        safe = re.sub(r"^###?\s*(.+)$", r"<strong>\1</strong>", safe, flags=re.MULTILINE)
        safe = re.sub(r"^\s*[-*]\s+", "• ", safe, flags=re.MULTILINE)
        safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
        safe = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", safe)
        return safe.replace("\n", "<br/>")

    def _render_split_workspace(self, passage: ReadingPassage, user_id: Union[str, int]) -> None:
        """Không gian làm bài chia đôi: Trái đọc bài cuộn độc lập, Phải làm câu hỏi."""
        col_passage, col_questions = st.columns([1, 1], gap="large")

        with col_passage:
            safe_title = html.escape(passage.title)
            safe_topic = html.escape(passage.topic)
            safe_level = html.escape(passage.level)
            safe_content = self._format_passage_html(passage.passage)

            st.markdown(
                f"""
                <div style="height: 620px; overflow-y: auto; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 20px 24px; font-size: 0.95rem; line-height: 1.75; color: #1E293B;">
                    <h3 style="margin-top: 0; margin-bottom: 4px; color: #1D4ED8; font-weight: 800;">{safe_title}</h3>
                    <div style="font-size: 0.8rem; color: #64748B; margin-bottom: 14px;">
                        Chủ đề: {safe_topic} • Trình độ: {safe_level}
                    </div>
                    <div>{safe_content}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_questions:
            self._render_questions_column(passage, user_id=user_id)

    def _render_questions_column(self, passage: ReadingPassage, user_id: Union[str, int]) -> None:
        """Cột phải: Render danh sách câu hỏi, thẻ điểm tổng kết, dẫn chứng và nút gọi AI."""
        if not passage.questions:
            st.info("Bài đọc này hiện chưa có câu hỏi nào.")
            return

        grading_result: Optional[ReadingGradingResult] = st.session_state.get("reading_result")
        is_submitted = grading_result is not None

        if grading_result is not None:
            self._render_score_summary_card(grading_result)

        details_by_qid: Dict[str, ReadingQuestionResult] = {}
        if grading_result is not None:
            details_by_qid = {d.question_id: d for d in grading_result.details}

        user_answers: Dict[str, str] = st.session_state.setdefault("reading_answers", {})
        ai_cache: Dict[str, ReadingExplanationResult] = st.session_state.setdefault(
            "reading_ai_explanations", {}
        )

        for idx, q in enumerate(passage.questions, start=1):
            st.markdown(
                f"**Câu {idx}:** {html.escape(q.stem)}",
                unsafe_allow_html=True,
            )
            option_keys = list(q.options.keys())
            radio_key = f"reading_radio_{passage.id}_{q.id}"

            if not option_keys:
                st.warning("Câu hỏi này chưa có phương án lựa chọn hợp lệ.")
                continue

            prev_choice = user_answers.get(q.id)
            default_index = option_keys.index(prev_choice) if prev_choice in option_keys else None

            selected = st.radio(
                label=f"Lựa chọn câu {idx}",
                options=option_keys,
                index=default_index,
                format_func=lambda opt_k, opts=q.options: f"{opt_k}. {opts.get(opt_k, '')}",
                key=radio_key,
                disabled=is_submitted,
                label_visibility="collapsed",
            )
            if selected is not None and not is_submitted:
                user_answers[q.id] = selected

            if is_submitted and q.id in details_by_qid:
                detail = details_by_qid[q.id]
                self._render_question_feedback_card(detail)

                has_cached_ai = q.id in ai_cache
                if has_cached_ai:
                    self._render_ai_explanation_card(ai_cache[q.id])

                ai_btn_label = (
                    f"🔄 Phân tích lại với Gia sư AI (Câu {idx})"
                    if has_cached_ai
                    else f"🤖 Nhờ AI phân tích lỗi sai & kiến thức (Câu {idx})"
                )
                if st.button(
                    ai_btn_label,
                    key=f"btn_ai_{passage.id}_{q.id}",
                    use_container_width=True,
                ):
                    with st.spinner(f"🤖 Gia sư AI đang phân tích Câu {idx} và trích dẫn bài đọc..."):
                        expl_resp = self._controller.explain_question(
                            passage=passage,
                            question_id=q.id,
                            user_answer=detail.user_answer,
                            user_id=user_id,
                        )
                    if expl_resp.success and expl_resp.data:
                        ai_cache[q.id] = expl_resp.data
                        st.session_state["reading_ai_explanations"] = ai_cache
                        st.rerun()
                    else:
                        st.warning(expl_resp.message or "Không thể kết nối Gia sư AI lúc này.")

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

        self._render_action_buttons(passage, user_answers, is_submitted)

    def _render_score_summary_card(self, result: ReadingGradingResult) -> None:
        """Hiển thị Banner Tổng kết Điểm số nền tối #1E293B chữ Cyan #38BDF8."""
        safe_feedback = html.escape(result.summary_feedback or "")
        time_line = ""
        if result.time_taken_seconds is not None:
            formatted_time = html.escape(self._format_duration(result.time_taken_seconds))
            time_line = (
                f'<div style="font-size: 0.85rem; color: #38BDF8; font-weight: 600; margin-top: 6px;">'
                f'⏱️ Thời gian hoàn thành: {formatted_time}</div>'
            )

        st.markdown(
            f"""
            <div style="background: #1E293B; color: #FFFFFF; border-radius: 10px; padding: 16px 20px; margin-bottom: 20px; text-align: center;">
                <div style="font-size: 0.82rem; color: #94A3B8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.04em;">
                    KẾT QUẢ BÀI THI ĐỌC HIỂU
                </div>
                <div style="font-size: 2.2rem; font-weight: 800; color: #38BDF8; margin: 4px 0;">
                    {result.score_10} / 10
                </div>
                <div style="font-size: 0.95rem; color: #E2E8F0;">
                    Số câu đúng: <b>{result.correct_count} / {result.total_questions}</b> ({result.percentage}%)
                </div>
                {time_line}
                <div style="font-size: 0.85rem; color: #CBD5E1; margin-top: 8px; font-style: italic;">
                    {safe_feedback}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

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
                    <strong>💡 Dẫn chứng bài đọc:</strong> {safe_explanation}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_ai_explanation_card(self, expl: ReadingExplanationResult) -> None:
        """Render Box AI Phân tích Lỗi sai & Mở rộng Kiến thức theo Design System."""
        body_html = self._format_safe_markdown(expl.full_explanation)
        if not body_html:
            parts = [
                expl.error_analysis,
                expl.evidence_quote,
                expl.knowledge_points,
            ]
            body_html = "<br/><br/>".join(self._format_safe_markdown(p) for p in parts if p)

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1.5px solid #93C5FD; border-radius: 10px; padding: 14px 16px; margin-top: 8px; margin-bottom: 6px;">
                <div style="font-size: 0.92rem; font-weight: 800; color: #1D4ED8; margin-bottom: 8px;">
                    ✨ Gia sư AI Phân tích Bẫy, Dẫn chứng &amp; Kiến thức
                </div>
                <div style="font-size: 0.88rem; color: #334155; line-height: 1.65;">
                    {body_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_action_buttons(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
        is_submitted: bool,
    ) -> None:
        """Hiển thị nút Nộp bài hoặc Làm lại bài này."""
        if not is_submitted:
            if st.button(
                "📤 Nộp bài & Chấm điểm",
                key=f"btn_submit_reading_{passage.id}",
                type="primary",
                use_container_width=True,
            ):
                missing_count = sum(1 for q in passage.questions if q.options and not user_answers.get(q.id))
                if missing_count > 0:
                    st.warning(f"Bạn còn {missing_count} câu chưa chọn đáp án!")
                    return

                start_ts = st.session_state.get("reading_start_time")
                time_taken = max(0, int(time.time() - start_ts)) if start_ts is not None else None

                grade_resp = self._controller.grade_submission(
                    passage=passage,
                    user_answers=user_answers,
                    time_taken_seconds=time_taken,
                )
                if not grade_resp.success or not grade_resp.data:
                    st.error(grade_resp.message or "Có lỗi khi chấm điểm bài đọc.")
                    return

                st.session_state["reading_result"] = grade_resp.data
                st.rerun()
        else:
            if st.button(
                "🔄 Làm lại bài này",
                key=f"btn_retry_reading_{passage.id}",
                use_container_width=True,
            ):
                self._clear_radio_widget_keys(passage)
                SessionStateManager.reset_reading_session_state(clear_passage=False)
                st.session_state["reading_start_time"] = time.time()
                st.rerun()

    def _render_passage_qa_expander(self, passage: ReadingPassage, user_id: Union[str, int]) -> None:
        """Khung Hỏi đáp nhanh 1-1 với Gia sư AI về bài đọc hiện tại."""
        qa_history: List[Dict[str, str]] = st.session_state.setdefault("reading_qa_history", [])
        with st.expander(
            "💬 Đặt câu hỏi thắc mắc cho Gia sư AI về bài đọc này",
            expanded=bool(qa_history),
        ):
            for msg in qa_history:
                role = msg.get("role", "assistant")
                avatar = "👤" if role == "user" else "🤖"
                with st.chat_message(role, avatar=avatar):
                    st.markdown(msg.get("content", ""))

            with st.form(key=f"reading_qa_form_{passage.id}", clear_on_submit=True):
                user_query = st.text_input(
                    "Nhập câu hỏi về từ vựng, ngữ pháp hoặc ý nghĩa đoạn văn...",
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
                    qa_history.append({"role": "user", "content": clean_q})
                    qa_history.append({"role": "assistant", "content": qa_resp.data})
                    st.session_state["reading_qa_history"] = qa_history
                    st.rerun()
                else:
                    st.warning(qa_resp.message or "Gia sư AI hiện chưa thể phản hồi, vui lòng thử lại.")
