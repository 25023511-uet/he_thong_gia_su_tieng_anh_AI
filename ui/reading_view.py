"""
Reading Comprehension View Module (Presentation Layer)
Giao diện Luyện Đọc hiểu IELTS (Split View 2 cột):
- Tab 1: 3 bài đọc IELTS mẫu (Offline Ready)
- Tab 2: Gia sư AI sinh câu hỏi từ đoạn văn tùy chọn
- Chấm điểm, hiển thị thẻ kết quả và trích dẫn giải thích tiếng Việt
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional

import streamlit as st

from controllers.reading_controller import ReadingController
from models.reading_models import (
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestionResult,
    ReadingQuestionType,
)
from ui.state_manager import SessionStateManager


class ReadingView:
    """Giao diện Luyện Đọc hiểu IELTS theo chuẩn Design System PrepAI."""

    LEVEL_OPTIONS = [
        "IELTS 5.5 - 6.0",
        "IELTS 6.5",
        "IELTS 7.0 - 8.0",
    ]

    def __init__(self, reading_controller: Optional[ReadingController] = None) -> None:
        self._controller: ReadingController = reading_controller or ReadingController()

    def render(self, user_id: int = 1) -> None:
        """Render toàn bộ màn hình Luyện Đọc hiểu IELTS."""
        _ = user_id  # Giữ tham số đồng bộ với các View khác
        self._render_header()

        notice = st.session_state.pop("reading_notice", None)
        if isinstance(notice, tuple) and len(notice) == 2:
            level, msg = notice
            if level == "success":
                st.success(msg)
            elif level == "warning":
                st.warning(msg)
            else:
                st.info(msg)

        self._render_source_selector_tabs()

        active_passage: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        if active_passage is not None:
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            self._render_split_workspace(active_passage)
        else:
            st.info("👆 Hãy chọn một bài đọc IELTS mẫu ở Tab 1 hoặc dán đoạn văn tiếng Anh ở Tab 2 để bắt đầu luyện tập.")

    def _render_header(self) -> None:
        """Hiển thị tiêu đề phân hệ Reading."""
        st.markdown(
            """
            <div style="margin-bottom: 16px;">
                <h2 style="margin: 0; font-size: 1.5rem; font-weight: 800; color: #0F172A;">
                    📖 Luyện Đọc hiểu IELTS (Reading Comprehension)
                </h2>
                <div style="font-size: 0.9rem; color: #64748B; margin-top: 4px;">
                    Đọc bài khóa học thuật song song với câu hỏi khảo thí, chấm điểm tức thì và xem dẫn chứng chi tiết.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    def _render_source_selector_tabs(self) -> None:
        """Hiển thị 2 tab chọn nguồn bài đọc: Offline mẫu hoặc AI sinh đề."""
        tab_offline, tab_ai = st.tabs([
            "📚 Đề thi IELTS mẫu (Offline Ready)",
            "✨ Gia sư AI sinh bài từ đoạn văn tùy chọn",
        ])

        with tab_offline:
            self._render_offline_tab()

        with tab_ai:
            self._render_ai_generator_tab()

    def _render_offline_tab(self) -> None:
        """Tab 1: Chọn 1 trong 3 bài đọc IELTS mẫu có sẵn."""
        resp = self._controller.get_fallback_passages()
        if not resp.success or not resp.data:
            st.error("Không thể tải danh sách bài đọc mẫu. Vui lòng kiểm tra dữ liệu reading_bank.json.")
            return

        passages: List[ReadingPassage] = resp.data
        passage_map: Dict[str, ReadingPassage] = {p.id: p for p in passages}
        passage_ids = [p.id for p in passages]

        selected_id = st.selectbox(
            "Chọn bài đọc IELTS mẫu:",
            options=passage_ids,
            format_func=lambda pid: f"{passage_map[pid].title} ({passage_map[pid].level})",
            key="reading_offline_selectbox",
        )

        selected_passage = passage_map[selected_id]

        # Hiển thị Metadata Card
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

        current_active: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        current_mode = st.session_state.get("reading_mode", "FALLBACK")
        last_offline_id = st.session_state.get("reading_last_offline_id")
        awaiting = st.session_state.get("reading_awaiting_selection", False)

        # Chỉ tự động nạp bài đọc khi người dùng đổi bài trong selectbox hoặc lần đầu mở trang
        user_changed_selection = last_offline_id is not None and selected_id != last_offline_id
        initial_auto_load = current_mode == "FALLBACK" and current_active is None and not awaiting
        if user_changed_selection or initial_auto_load:
            self._activate_passage(selected_passage, mode="FALLBACK")

        st.session_state["reading_last_offline_id"] = selected_id

        if st.button("📖 Bắt đầu làm bài đọc này", key="btn_start_offline_reading", type="secondary"):
            self._activate_passage(selected_passage, mode="FALLBACK")
            st.rerun()

    def _render_ai_generator_tab(self) -> None:
        """Tab 2: Dán đoạn văn tiếng Anh tùy chọn và yêu cầu AI sinh câu hỏi."""
        custom_text = st.text_area(
            "Dán đoạn văn tiếng Anh bạn muốn luyện đọc hiểu:",
            height=180,
            placeholder="Paste an English academic passage here (e.g. Paragraphs A, B, C...)...",
            key="reading_custom_passage_input",
        )

        question_types = [q.value for q in ReadingQuestionType]
        col_type, col_count, col_level = st.columns([2, 1, 1])
        with col_type:
            selected_type = st.selectbox(
                "Dạng câu hỏi IELTS:",
                options=question_types,
                format_func=ReadingQuestionType.get_display_name,
                key="reading_ai_qtype",
            )
        with col_count:
            question_count = st.slider(
                "Số câu hỏi:",
                min_value=3,
                max_value=10,
                value=5,
                key="reading_ai_count",
            )
        with col_level:
            selected_level = st.selectbox(
                "Trình độ mục tiêu:",
                options=self.LEVEL_OPTIONS,
                index=1,
                key="reading_ai_level",
            )

        if st.button(
            "🚀 Yêu cầu AI phân tích & Sinh câu hỏi",
            key="btn_generate_ai_reading",
            type="primary",
            use_container_width=True,
        ):
            if not custom_text or not custom_text.strip():
                st.warning("Vui lòng dán đoạn văn tiếng Anh trước khi yêu cầu AI sinh câu hỏi.")
                return

            with st.spinner("🤖 Gia sư AI đang đọc hiểu văn bản và thiết kế câu hỏi..."):
                gen_resp = self._controller.generate_exercise(
                    passage_text=custom_text,
                    question_type=selected_type,
                    count=question_count,
                    level=selected_level,
                )

            if not gen_resp.success or not gen_resp.data:
                st.warning(gen_resp.message or "Không thể sinh câu hỏi lúc này. Vui lòng thử lại.")
                return

            generated_passage = gen_resp.data
            if not generated_passage.is_ai_generated:
                st.session_state["reading_notice"] = (
                    "info",
                    "Kết nối AI tạm thời gián đoạn hoặc chưa cấu hình API key. "
                    "Hệ thống đã tự động nạp bài đọc IELTS mẫu tương ứng để bạn luyện tập ngay!",
                )
            else:
                st.session_state["reading_notice"] = (
                    "success",
                    f"✨ Gia sư AI đã phân tích đoạn văn và sinh thành công {len(generated_passage.questions)} câu hỏi đọc hiểu!",
                )
            self._activate_passage(generated_passage, mode="AI")
            st.rerun()

    def _activate_passage(self, passage: ReadingPassage, mode: str) -> None:
        """Nạp bài đọc vào session_state và làm mới trạng thái trả lời."""
        prev_passage: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        self._clear_radio_widget_keys(prev_passage)
        self._clear_radio_widget_keys(passage)
        st.session_state["reading_active_passage"] = passage
        st.session_state["reading_answers"] = {}
        st.session_state["reading_result"] = None
        st.session_state["reading_mode"] = mode
        st.session_state["reading_awaiting_selection"] = False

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

    def _render_split_workspace(self, passage: ReadingPassage) -> None:
        """Không gian làm bài chia đôi: Trái đọc bài cuộn độc lập, Phải làm câu hỏi."""
        col_left, col_right = st.columns([1, 1], gap="large")

        with col_left:
            safe_title = html.escape(passage.title)
            safe_topic = html.escape(passage.topic)
            safe_level = html.escape(passage.level)
            safe_content = self._format_passage_html(passage.passage)

            st.markdown(
                f"""
                <div style="margin-bottom: 10px;">
                    <div style="font-size: 1.15rem; font-weight: 800; color: #1D4ED8;">
                        {safe_title}
                    </div>
                    <div style="font-size: 0.82rem; color: #64748B; margin-top: 2px;">
                        Chủ đề: {safe_topic} • Trình độ: {safe_level}
                    </div>
                </div>
                <div style="height: 600px; overflow-y: auto; background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px; padding: 18px 22px; font-size: 0.95rem; line-height: 1.7; color: #1E293B;">
                    {safe_content}
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_right:
            self._render_questions_column(passage)

    def _render_questions_column(self, passage: ReadingPassage) -> None:
        """Cột phải: Render danh sách câu hỏi, thẻ điểm tổng kết và kết quả từng câu."""
        grading_result: Optional[ReadingGradingResult] = st.session_state.get("reading_result")
        is_submitted = grading_result is not None

        if grading_result is not None:
            self._render_score_summary_card(grading_result)

        details_by_qid: Dict[str, ReadingQuestionResult] = {}
        if grading_result is not None:
            details_by_qid = {d.question_id: d for d in grading_result.details}

        user_answers: Dict[str, str] = st.session_state.setdefault("reading_answers", {})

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
            if selected is not None:
                user_answers[q.id] = selected

            if is_submitted and q.id in details_by_qid:
                self._render_question_feedback_card(details_by_qid[q.id])

            st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

        self._render_action_buttons(passage, user_answers, is_submitted)

    @staticmethod
    def _render_score_summary_card(result: ReadingGradingResult) -> None:
        """Hiển thị Card tổng kết điểm số nền tối #1E293B chữ Cyan #38BDF8."""
        st.markdown(
            f"""
            <div style="background: #1E293B; border-radius: 12px; padding: 18px 20px; margin-bottom: 18px; color: #F8FAFC;">
                <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; color: #94A3B8; font-weight: 700;">
                    Kết quả bài Đọc hiểu
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; flex-wrap: wrap; gap: 12px;">
                    <div>
                        <div style="font-size: 1.7rem; font-weight: 800; color: #38BDF8;">
                            {result.score_10} / 10
                        </div>
                        <div style="font-size: 0.8rem; color: #CBD5E1;">Thang điểm 10</div>
                    </div>
                    <div>
                        <div style="font-size: 1.4rem; font-weight: 800; color: #38BDF8;">
                            {result.percentage}%
                        </div>
                        <div style="font-size: 0.8rem; color: #CBD5E1;">Tỷ lệ chính xác</div>
                    </div>
                    <div>
                        <div style="font-size: 1.4rem; font-weight: 800; color: #38BDF8;">
                            {result.correct_count} / {result.total_questions}
                        </div>
                        <div style="font-size: 0.8rem; color: #CBD5E1;">Số câu đúng</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    @staticmethod
    def _render_question_feedback_card(detail: ReadingQuestionResult) -> None:
        """Hiển thị thẻ kết quả đúng/sai kèm dẫn chứng & giải thích tiếng Việt."""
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
            <div style="background: {bg_color}; border-left: 4px solid {border_color}; border-radius: 6px; padding: 10px 14px; margin-top: 6px; color: {text_color}; font-size: 0.88rem;">
                <div style="font-weight: 700; margin-bottom: 4px;">{status_line}</div>
                <div style="color: #334155; line-height: 1.5;">
                    <strong>💡 Dẫn chứng &amp; Giải thích:</strong> {safe_explanation}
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
        """Hiển thị nút Nộp bài hoặc 2 nút Làm lại / Chọn bài khác."""
        if not is_submitted:
            if st.button(
                "📤 Nộp bài & Xem giải thích",
                key=f"btn_submit_reading_{passage.id}",
                type="primary",
                use_container_width=True,
            ):
                missing_count = sum(1 for q in passage.questions if not user_answers.get(q.id))
                if missing_count > 0:
                    st.warning(f"Bạn còn {missing_count} câu chưa trả lời. Hãy hoàn thành hết các câu nhé!")
                    return

                grade_resp = self._controller.grade_submission(passage=passage, user_answers=user_answers)
                if not grade_resp.success or not grade_resp.data:
                    st.error(grade_resp.message or "Có lỗi khi chấm điểm bài đọc.")
                    return

                st.session_state["reading_result"] = grade_resp.data
                st.rerun()
        else:
            col_retry, col_other = st.columns(2)
            with col_retry:
                if st.button(
                    "🔄 Làm lại bài này",
                    key=f"btn_retry_reading_{passage.id}",
                    use_container_width=True,
                ):
                    self._clear_radio_widget_keys(passage)
                    SessionStateManager.reset_reading_session_state(clear_passage=False)
                    st.rerun()
            with col_other:
                if st.button(
                    "📋 Chọn bài đọc khác",
                    key=f"btn_other_reading_{passage.id}",
                    use_container_width=True,
                ):
                    self._clear_radio_widget_keys(passage)
                    SessionStateManager.reset_reading_session_state(clear_passage=True)
                    st.session_state["reading_awaiting_selection"] = True
                    st.rerun()
