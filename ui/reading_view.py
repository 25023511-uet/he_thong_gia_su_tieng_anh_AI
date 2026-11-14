"""
Reading View Module (UI Layer)
Giao diện Luyện tập Đọc hiểu Tiếng Anh (Reading Comprehension Module):
- Chế độ 1: Bộ đề thi thật IELTS chuẩn (3 bài Fallback Offline: Matching Headings, True/False, Matching Info)
- Chế độ 2: Gia sư AI phân tích đoạn văn tùy chọn và tự sinh bài tập theo dạng yêu cầu
- Giao diện làm bài chia đôi: Cột trái hiển thị bài đọc (Passage) - Cột phải chọn đáp án
- Chấm điểm tức thì kèm giải thích chi tiết trích dẫn từ bài đọc.
"""

from __future__ import annotations

import streamlit as st
from typing import Any, Dict, Optional

from controllers.reading_controller import ReadingController
from models.reading_models import ReadingPassage, ReadingQuestionType


class ReadingView:
    """Giao diện tương tác Luyện Đọc hiểu (IELTS Reading Coach)."""

    def __init__(self, reading_controller: Optional[ReadingController] = None):
        self.reading_ctrl = reading_controller or ReadingController()

    def render(self, user_id: int) -> None:
        """Render giao diện chính của phân hệ Đọc hiểu."""
        st.markdown(
            """
            <div style="margin-bottom: 20px;">
                <h1 style="color: #0F172A; font-size: 1.65rem; font-weight: 800; margin-bottom: 6px;">
                    📖 Phân hệ Luyện Đọc hiểu (IELTS Reading Coach)
                </h1>
                <p style="color: #64748B; font-size: 0.95rem; margin: 0;">
                    Rèn luyện kỹ năng đọc hiểu chuyên sâu với <b>Đề thi thật IELTS chuẩn hóa</b> 
                    hoặc để <b>Gia sư AI tự động sinh bài tập</b> từ bất kỳ đoạn văn bản nào bạn muốn học!
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Khởi tạo session state lưu bài đọc đang làm và kết quả
        if "reading_active_passage" not in st.session_state:
            res = self.reading_ctrl.get_fallback_passages()
            if res.success and res.data:
                st.session_state["reading_active_passage"] = res.data[0]
            else:
                st.session_state["reading_active_passage"] = None

        if "reading_answers" not in st.session_state:
            st.session_state["reading_answers"] = {}

        if "reading_result" not in st.session_state:
            st.session_state["reading_result"] = None

        if "reading_mode" not in st.session_state:
            st.session_state["reading_mode"] = "FALLBACK"

        # Tabs chuyển đổi giữa 2 chế độ
        tab_sample, tab_custom = st.tabs([
            "📚 Đề thi IELTS mẫu (Offline Ready)",
            "✨ Gia sư AI sinh bài từ đoạn văn tùy chọn"
        ])

        with tab_sample:
            self._render_sample_passages_selector()

        with tab_custom:
            self._render_custom_passage_generator()

        # Hiển thị không gian làm bài (Reading Workspace)
        active_passage: Optional[ReadingPassage] = st.session_state.get("reading_active_passage")
        if active_passage and active_passage.passage:
            st.markdown("<hr style='margin: 24px 0; border: none; border-top: 1px solid #E2E8F0;'>", unsafe_allow_html=True)
            self._render_reading_workspace(active_passage)
        else:
            st.info("Vui lòng chọn bài đọc mẫu hoặc dán đoạn văn bản để bắt đầu luyện tập.")

    def _render_sample_passages_selector(self) -> None:
        """Render thanh chọn 1 trong 3 bài đọc mẫu IELTS có sẵn."""
        res = self.reading_ctrl.get_fallback_passages()
        if not res.success or not res.data:
            st.warning("Chưa có bài đọc mẫu nào trong hệ thống.")
            return

        passages = res.data
        options_map = {f"{p.id} - {p.title}": p for p in passages}

        current_id = (
            st.session_state["reading_active_passage"].id
            if st.session_state.get("reading_active_passage")
            else passages[0].id
        )
        default_idx = 0
        for idx, (label, p) in enumerate(options_map.items()):
            if p.id == current_id:
                default_idx = idx
                break

        col_sel, col_info = st.columns([3, 2])
        with col_sel:
            selected_label = st.selectbox(
                "Chọn bài đọc IELTS muốn luyện tập:",
                list(options_map.keys()),
                index=default_idx,
                key="sample_passage_select",
            )
            chosen_passage = options_map[selected_label]
            if (
                st.session_state.get("reading_active_passage") is None
                or st.session_state["reading_active_passage"].id != chosen_passage.id
            ):
                st.session_state["reading_active_passage"] = chosen_passage
                st.session_state["reading_answers"] = {}
                st.session_state["reading_result"] = None
                st.session_state["reading_mode"] = "FALLBACK"
                st.rerun()

        with col_info:
            if st.session_state.get("reading_active_passage"):
                p = st.session_state["reading_active_passage"]
                st.markdown(
                    f"""
                    <div style="background: #F1F5F9; border-radius: 8px; padding: 10px 14px; margin-top: 4px;">
                        <span style="font-size: 0.8rem; color: #475569; font-weight: 700;">CHỦ ĐỀ:</span> 
                        <span style="font-size: 0.85rem; color: #0F172A; font-weight: 600;">{p.topic}</span><br>
                        <span style="font-size: 0.8rem; color: #475569; font-weight: 700;">TRÌNH ĐỘ:</span> 
                        <span style="background: #2563EB; color: white; border-radius: 4px; padding: 1px 6px; font-size: 0.75rem; font-weight: 700;">{p.level}</span>
                        <span style="font-size: 0.8rem; color: #475569; font-weight: 700; margin-left: 10px;">CÂU HỎI:</span>
                        <span style="font-size: 0.85rem; font-weight: 700; color: #0F172A;">{len(p.questions)} câu</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    def _render_custom_passage_generator(self) -> None:
        """Render giao diện nhập đoạn văn tùy chọn để AI tự sinh câu hỏi."""
        st.markdown(
            """
            <div style="font-size: 0.9rem; color: #334155; margin-bottom: 8px;">
                💡 <i>Dán bất kỳ đoạn văn nào (từ báo chí BBC/CNN, bài thi IELTS hoặc giáo trình tiếng Anh) và chọn dạng câu hỏi bạn muốn ôn luyện:</i>
            </div>
            """,
            unsafe_allow_html=True,
        )

        custom_text = st.text_area(
            "Đoạn văn bản tiếng Anh cần tạo bài tập:",
            height=160,
            placeholder="Dán đoạn văn tiếng Anh vào đây (Ví dụ: The development of renewable energy sources has experienced tremendous growth over the past decade...)...",
            key="custom_passage_input",
        )

        col_type, col_count, col_btn = st.columns([2.5, 1.2, 1.8])
        with col_type:
            q_type = st.selectbox(
                "Dạng câu hỏi mong muốn:",
                [
                    ("MATCHING_HEADINGS", "Matching Headings (Nối tiêu đề đoạn)"),
                    ("TRUE_FALSE_NOT_GIVEN", "True / False / Not Given"),
                    ("MULTIPLE_CHOICE", "Multiple Choice (Trắc nghiệm chi tiết)"),
                    ("MATCHING_INFORMATION", "Matching Information (Đoạn văn chứa thông tin)"),
                ],
                format_func=lambda x: x[1],
                key="custom_qtype_select",
            )[0]

        with col_count:
            count = st.number_input("Số câu hỏi:", min_value=3, max_value=8, value=5, step=1, key="custom_qcount_input")

        with col_btn:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if st.button("🤖 AI Tạo bài luyện tập", type="primary", use_container_width=True, key="btn_generate_reading"):
                if not custom_text.strip():
                    st.warning("Vui lòng dán đoạn văn bản vào ô trước khi tạo bài tập.")
                else:
                    with st.spinner("Gia sư AI đang đọc hiểu đoạn văn bản và biên soạn bộ câu hỏi..."):
                        res = self.reading_ctrl.generate_exercise(
                            passage_text=custom_text.strip(),
                            question_type=q_type,
                            count=int(count),
                        )
                        if res.success and res.data:
                            st.session_state["reading_active_passage"] = res.data
                            st.session_state["reading_answers"] = {}
                            st.session_state["reading_result"] = None
                            st.session_state["reading_mode"] = "CUSTOM"
                            st.success("Đã tạo bài tập đọc hiểu thành công!")
                            st.rerun()
                        else:
                            st.error(f"Không thể sinh bài tập: {res.message}")

    def _render_reading_workspace(self, passage: ReadingPassage) -> None:
        """Render không gian làm bài chia đôi: Cột trái Passage - Cột phải Questions."""
        # Header bài đọc
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%); border: 1px solid #BFDBFE; border-radius: 12px; padding: 14px 18px; margin-bottom: 20px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span style="font-size: 0.75rem; font-weight: 700; color: #1D4ED8; text-transform: uppercase;">{'🤖 AI GENERATED READING' if passage.is_ai_generated else '📖 IELTS OFFICIAL READING PASSAGE'}</span>
                        <h2 style="font-size: 1.25rem; font-weight: 800; color: #1E3A8A; margin: 4px 0 0 0;">{passage.title}</h2>
                    </div>
                    <div>
                        <span style="background: #2563EB; color: white; padding: 4px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 700;">{passage.level}</span>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_passage, col_questions = st.columns([1.15, 1.0], gap="large")

        # CỘT TRÁI: ĐOẠN VĂN (PASSAGE)
        with col_passage:
            st.markdown(
                """
                <div style="font-size: 0.95rem; font-weight: 700; color: #0F172A; margin-bottom: 8px; display: flex; align-items: center; gap: 6px;">
                    📄 NỘI DUNG BÀI ĐỌC (READING PASSAGE)
                </div>
                """,
                unsafe_allow_html=True,
            )
            # Khung cuộn bài đọc với typography dễ đọc
            st.markdown(
                f"""
                <div style="background: #FAFAFA; border: 1px solid #E2E8F0; border-radius: 10px; padding: 18px 22px; max-height: 640px; overflow-y: auto; font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 0.95rem; line-height: 1.75; color: #1E293B; white-space: pre-wrap;">{passage.passage}</div>
                """,
                unsafe_allow_html=True,
            )

        # CỘT PHẢI: BỘ CÂU HỎI & CHỌN ĐÁP ÁN
        with col_questions:
            st.markdown(
                f"""
                <div style="font-size: 0.95rem; font-weight: 700; color: #0F172A; margin-bottom: 8px;">
                    📝 BỘ CÂU HỎI ({len(passage.questions)} CÂU)
                </div>
                """,
                unsafe_allow_html=True,
            )

            result = st.session_state.get("reading_result")
            is_submitted = result is not None

            # Render từng câu hỏi
            for idx, q in enumerate(passage.questions, start=1):
                st.markdown(
                    f"""
                    <div style="margin-top: 14px; margin-bottom: 6px;">
                        <span style="font-size: 0.85rem; font-weight: 800; color: #2563EB;">CÂU {idx} [{q.type}]:</span>
                        <div style="font-size: 0.92rem; font-weight: 600; color: #0F172A; margin-top: 2px;">{q.stem}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Danh sách lựa chọn
                options_labels = [f"{k}. {v}" for k, v in q.options.items()]
                current_ans = st.session_state["reading_answers"].get(q.id, "")
                default_idx = None
                for opt_idx, k in enumerate(q.options.keys()):
                    if k == current_ans:
                        default_idx = opt_idx
                        break

                radio_key = f"radio_read_{passage.id}_{q.id}"
                selected_opt = st.radio(
                    f"Chọn đáp án cho câu {idx}:",
                    options_labels,
                    index=default_idx,
                    key=radio_key,
                    label_visibility="collapsed",
                    disabled=is_submitted,
                )

                if selected_opt:
                    opt_char = selected_opt.split(".")[0].strip()
                    st.session_state["reading_answers"][q.id] = opt_char

                # Nếu đã nộp bài, hiển thị kết quả và giải thích chi tiết ngay dưới câu hỏi
                if is_submitted and result:
                    q_res = next((d for d in result.details if d.question_id == q.id), None)
                    if q_res:
                        if q_res.is_correct:
                            st.markdown(
                                f"""
                                <div style="background: #F0FDF4; border-left: 4px solid #16A34A; padding: 8px 12px; border-radius: 4px; margin-top: 6px; font-size: 0.85rem;">
                                    <span style="color: #16A34A; font-weight: 700;">✅ Chính xác! Đáp án đúng: {q_res.correct_answer}</span>
                                    <div style="color: #334155; margin-top: 4px;">💡 <b>Dẫn chứng & Giải thích:</b> {q_res.explanation}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )
                        else:
                            st.markdown(
                                f"""
                                <div style="background: #FEF2F2; border-left: 4px solid #DC2626; padding: 8px 12px; border-radius: 4px; margin-top: 6px; font-size: 0.85rem;">
                                    <span style="color: #DC2626; font-weight: 700;">❌ Chưa chính xác. Bạn chọn: {q_res.user_answer} | Đáp án đúng: {q_res.correct_answer}</span>
                                    <div style="color: #334155; margin-top: 4px;">💡 <b>Dẫn chứng & Giải thích:</b> {q_res.explanation}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

            # Nút Nộp bài hoặc Làm lại
            st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
            if not is_submitted:
                if st.button("📤 Nộp bài & Xem giải thích", type="primary", use_container_width=True, key="btn_submit_reading"):
                    unanswered = [q.id for q in passage.questions if q.id not in st.session_state["reading_answers"]]
                    if unanswered:
                        st.warning(f"Bạn còn {len(unanswered)} câu chưa trả lời. Hãy chọn hết đáp án trước khi nộp nhé!")
                    else:
                        grade_res = self.reading_ctrl.grade_submission(
                            passage=passage,
                            user_answers=st.session_state["reading_answers"],
                        )
                        if grade_res.success and grade_res.data:
                            st.session_state["reading_result"] = grade_res.data
                            st.rerun()
            else:
                # Hiển thị Card tổng kết điểm số
                st.markdown(
                    f"""
                    <div style="background: #1E293B; color: white; border-radius: 10px; padding: 14px 18px; margin-top: 10px; text-align: center;">
                        <div style="font-size: 0.85rem; color: #94A3B8; text-transform: uppercase; font-weight: 700;">KẾT QUẢ BÀI LÀM ĐỌC HIỂU</div>
                        <div style="font-size: 2rem; font-weight: 800; color: #38BDF8; margin: 4px 0;">{result.score_10} / 10</div>
                        <div style="font-size: 0.9rem; color: #E2E8F0;">
                            Số câu đúng: <b>{result.correct_count} / {result.total_questions}</b> ({result.percentage}%)
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                col_retry, col_next = st.columns(2)
                with col_retry:
                    if st.button("🔄 Làm lại bài này", use_container_width=True, key="btn_retry_reading"):
                        st.session_state["reading_answers"] = {}
                        st.session_state["reading_result"] = None
                        st.rerun()
                with col_next:
                    if st.button("📋 Chọn bài đọc khác", use_container_width=True, key="btn_next_reading"):
                        st.session_state["reading_answers"] = {}
                        st.session_state["reading_result"] = None
                        st.rerun()
