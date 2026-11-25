"""
Speaking View Module (PrepAI English)
Màn hình Trợ lý Luyện Nói AI qua Giọng nói (Voice Speaking Coach - Module II).
Hỗ trợ:
- Luyện đọc câu mẫu (Read-Aloud): so khớp ngữ âm, phân tích IPA, hướng dẫn khẩu hình.
- Luyện nói tự do (Topic Speech): chấm điểm trôi chảy, tự nhiên, sửa câu Vinglish và đề xuất văn phong bản xứ.
- Thống kê tiến bộ (Progress Summary): tổng hợp KPI, top từ hay phát âm sai.
Tuân thủ chuẩn bảo mật chống XSS và tích hợp Demo Mode không cần micro.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional
import streamlit as st

from controllers.speaking_controller import SpeakingController
from models.enums import SpeakingPracticeMode, WordPronunciationStatus
from ui.ielts_shared import render_tts_button


class SpeakingView:
    """Giao diện Trợ lý Luyện Nói AI tích hợp Streamlit"""

    def __init__(
        self,
        speaking_controller: Optional[Any] = None,
        speaking_service: Optional[Any] = None,
    ) -> None:
        if speaking_controller is not None:
            self.speaking_controller = speaking_controller
            self.speaking_service = speaking_service or getattr(speaking_controller, "_speaking_service", None)
        elif speaking_service is not None:
            self.speaking_controller = SpeakingController(speaking_service=speaking_service)
            self.speaking_service = speaking_service
        else:
            self.speaking_controller = None
            self.speaking_service = None

    def render(self, user_id: int = 1) -> None:
        """Render giao diện chính của Voice Speaking Coach"""
        st.markdown(
            """
            <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 20px;">
                <div style="font-size: 2.2rem; background: #EEF2FF; padding: 6px 12px; border-radius: 12px; border: 1px solid #C7D2FE;">
                    🎙️
                </div>
                <div>
                    <div style="font-size: 1.5rem; font-weight: 800; color: #0F172A; line-height: 1.2;">
                        Trợ lý Luyện Nói AI (Voice Speaking Coach)
                    </div>
                    <div style="font-size: 0.88rem; color: #64748B; margin-top: 3px;">
                        Gỡ băng STT Whisper • So khớp ngữ âm IPA • Chấm điểm trôi chảy & Sửa lỗi Vinglish
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not self.speaking_controller:
            st.warning("⚠️ SpeakingController chưa được kết nối. Vui lòng kiểm tra Dependency Injection Container.")
            return

        tab_read, tab_topic, tab_history = st.tabs([
            "📖 Luyện Đọc Câu Mẫu (Read-Aloud)",
            "💬 Luyện Nói Tự Do (Topic Speech)",
            "📊 Thống Kê & Tiến Bộ (Progress)",
        ])

        with tab_read:
            self._render_read_aloud_tab(user_id)

        with tab_topic:
            self._render_topic_speech_tab(user_id)

        with tab_history:
            self._render_progress_tab(user_id)

    def _render_read_aloud_tab(self, user_id: int) -> None:
        """Tab 1: Luyện đọc câu mẫu theo chuẩn ngữ âm"""
        prompts_resp = self.speaking_controller.get_sample_prompts(SpeakingPracticeMode.READ_ALOUD)
        prompts = prompts_resp.data if (prompts_resp and prompts_resp.success and prompts_resp.data) else []
        if not prompts:
            prompts = [
                {
                    "id": "RA-01",
                    "mode": "READ_ALOUD",
                    "title": "Daily Routine",
                    "level": "A1-A2",
                    "sample_text": "I usually wake up at six in the morning and drink a glass of warm water.",
                    "tips": "Chú ý phát âm rõ ending sound /k/ trong 'wake' và /t/ trong 'at'.",
                }
            ]

        options = {f"[{p.get('level', 'A1')}] {p.get('title', 'Prompt')}": p for p in prompts}
        selected_label = st.selectbox("Chọn câu mẫu luyện đọc:", list(options.keys()), key="select_prompt_read_aloud")
        selected_prompt = options.get(selected_label, next(iter(options.values())))
        prompt_id = selected_prompt.get("id", "RA-01")

        # Xóa kết quả chấm điểm cũ nếu người dùng vừa đổi sang câu mẫu khác
        if st.session_state.get("_prev_read_aloud_prompt_id") not in (None, prompt_id):
            st.session_state["last_read_aloud_result"] = None
        st.session_state["_prev_read_aloud_prompt_id"] = prompt_id

        escaped_level = html.escape(str(selected_prompt.get("level", "")))
        escaped_sample_text = html.escape(str(selected_prompt.get("sample_text", "")))
        escaped_tips = html.escape(str(selected_prompt.get("tips", "")))

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 18px; margin: 15px 0 8px 0;">
                <div style="font-size: 0.8rem; font-weight: 700; color: #3B82F6; text-transform: uppercase;">Câu mẫu chuẩn ({escaped_level}):</div>
                <div style="font-size: 1.25rem; font-weight: 700; color: #1E293B; margin: 8px 0;">"{escaped_sample_text}"</div>
                <div style="font-size: 0.85rem; color: #64748B;">💡 <strong>Lưu ý phát âm:</strong> {escaped_tips}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_tts_button(
            text=str(selected_prompt.get("sample_text", "")),
            widget_id=f"ra_{prompt_id}",
            play_label="🔊 Nghe đọc mẫu chuẩn",
            include_pause=False,
        )

        is_demo_mode = st.checkbox(
            "🧪 Dùng âm thanh mẫu thử nghiệm (Demo Mode - không cần Micro)",
            value=False,
            key="demo_mode_read_aloud",
            help="Bật chế độ này để thử nghiệm chấm điểm phát âm ngay cả khi không có microphone.",
        )

        audio_bytes: Optional[bytes] = None
        filename = "recording.wav"
        demo_transcript = ""

        if is_demo_mode:
            st.info("ℹ️ Chế độ Demo: Hệ thống sử dụng âm thanh giả lập chuẩn WAV để kiểm tra thuật toán so khớp ngữ âm.")
            raw_sample = str(selected_prompt.get("sample_text", ""))

            scenario_choice = st.radio(
                "Chọn kịch bản thử nghiệm nhanh:",
                [
                    "Kịch bản 1: Đọc sai 1-2 từ (~85 điểm)",
                    "Kịch bản 2: Đọc sai & bỏ sót nhiều từ (~55 điểm)",
                    "Kịch bản 3: Đọc chuẩn 100% (100 điểm)",
                ],
                key=f"scenario_choice_{prompt_id}",
                horizontal=True,
            )

            scenario_idx = 1
            if "Kịch bản 2" in scenario_choice:
                scenario_idx = 2
            elif "Kịch bản 3" in scenario_choice:
                scenario_idx = 3

            default_demo_spoken = self._generate_scenario_spoken_text(raw_sample, scenario_idx)

            input_key = f"mock_transcript_read_aloud_{prompt_id}"
            scenario_tracker_key = f"_prev_scenario_{prompt_id}"
            if (
                scenario_tracker_key not in st.session_state
                or st.session_state[scenario_tracker_key] != scenario_choice
                or input_key not in st.session_state
            ):
                st.session_state[scenario_tracker_key] = scenario_choice
                st.session_state[input_key] = default_demo_spoken

            demo_transcript = st.text_input(
                "Nội dung nhận dạng giọng nói giả lập (STT Transcript):",
                key=input_key,
                help="Bạn có thể chỉnh sửa câu này để kiểm tra xem hệ thống phát hiện từ đúng / sai / thừa / thiếu như thế nào.",
            )
            audio_bytes = b"RIFF____WAVEfmt " + b"\x00" * 64
            filename = "demo_audio.wav"
        else:
            col_mic, col_file = st.columns([1, 1])
            with col_mic:
                st.markdown("**Cách 1: Thu âm trực tiếp bằng micro**")
                if hasattr(st, "audio_input"):
                    mic_audio = st.audio_input("Nhấn mic để bắt đầu đọc:", key="mic_read_aloud")
                    if mic_audio:
                        audio_bytes = mic_audio.read()
                        filename = "mic_read_aloud.wav"
                else:
                    st.info("Trình duyệt không hỗ trợ st.audio_input. Hãy dùng mục tải file bên cạnh.")

            with col_file:
                st.markdown("**Cách 2: Tải lên file ghi âm có sẵn**")
                uploaded_file = st.file_uploader(
                    "Tải file (.wav, .mp3, .m4a):",
                    type=["wav", "mp3", "m4a"],
                    key="file_read_aloud",
                )
                if uploaded_file and not audio_bytes:
                    audio_bytes = uploaded_file.read()
                    filename = uploaded_file.name

        if st.button("🚀 Chấm điểm phát âm", type="primary", use_container_width=True, key="btn_score_read_aloud"):
            if not audio_bytes:
                st.warning("Vui lòng thu âm hoặc tải file âm thanh trước khi chấm điểm.")
                return

            self.speaking_controller.configure_demo_mode(
                is_demo_mode=is_demo_mode,
                demo_transcript=demo_transcript,
            )

            with st.spinner("🤖 Gia sư AI đang nghe và phân tích ngữ âm..."):
                eval_resp = self.speaking_controller.evaluate_read_aloud(
                    user_id=user_id,
                    prompt_id=selected_prompt.get("id", "RA-01"),
                    sample_text=selected_prompt.get("sample_text", ""),
                    audio_bytes=audio_bytes,
                    filename=filename,
                )
                if eval_resp.success and eval_resp.data:
                    st.session_state["last_read_aloud_result"] = eval_resp.data
                    sum_resp = self.speaking_controller.get_progress_summary(user_id=user_id)
                    if sum_resp.success and sum_resp.data:
                        st.session_state["speaking_latest_summary"] = sum_resp.data
                else:
                    st.error(eval_resp.message or "Không thể chấm điểm phát âm lúc này.")

        res = st.session_state.get("last_read_aloud_result")
        if res:
            self._display_read_aloud_result(res)

    def _display_read_aloud_result(self, res: Any) -> None:
        """Hiển thị kết quả chấm điểm bài đọc câu mẫu"""
        st.markdown("<hr style='margin: 25px 0 20px 0;'/>", unsafe_allow_html=True)
        st.markdown("### 🎯 Kết quả Đánh giá Phát âm")

        col1, col2, col3 = st.columns(3)
        col1.metric("Điểm Tổng quan", f"{res.overall_score}/100")
        col2.metric("Điểm Phát âm", f"{res.pronunciation_score}/100")
        col3.metric("Độ Trôi chảy", f"{res.fluency_score}/100")

        escaped_transcript = html.escape(str(res.transcript_text or ""))
        st.markdown(f"**Văn bản AI nghe được:** *\"{escaped_transcript}\"*")

        st.markdown("#### 🔍 Chi tiết từng từ:")
        st.markdown(
            "<div style='font-size:0.8rem; color:#475569; margin-bottom:8px;'>"
            "Chú giải: <span style='color:#15803D; font-weight:600;'>✅ Đọc chuẩn</span> • "
            "<span style='color:#B91C1C; font-weight:600;'>⚠️ Phát âm lệch</span> • "
            "<span style='color:#64748B;'>❌ Bỏ sót từ</span> • "
            "<span style='color:#B45309; font-weight:600;'>+Từ đọc thừa</span>"
            "</div>",
            unsafe_allow_html=True,
        )
        words_html = []
        for w in res.word_breakdown:
            w_text = html.escape(str(w.word or ""))
            w_expected = html.escape(str(w.expected_word or ""))
            w_ipa = html.escape(str(w.ipa_phonetic or ""))
            w_tip = html.escape(str(w.tip or ""))

            if w.status == WordPronunciationStatus.CORRECT:
                words_html.append(
                    f"<span style='background:#DCFCE7; color:#15803D; padding:4px 8px; border-radius:6px; font-weight:600;'>{w_text} ✅</span>"
                )
            elif w.status == WordPronunciationStatus.MISPRONOUNCED:
                title_attr = f"IPA: {w_ipa} | Mẹo: {w_tip}" if (w_ipa or w_tip) else "Phát âm chưa chuẩn"
                words_html.append(
                    f"<span style='background:#FEE2E2; color:#B91C1C; padding:4px 8px; border-radius:6px; font-weight:700;' title='{title_attr}'>{w_text} ⚠️ ({w_expected})</span>"
                )
            elif w.status == WordPronunciationStatus.OMITTED:
                words_html.append(
                    f"<span style='background:#F1F5F9; color:#64748B; padding:4px 8px; border-radius:6px; text-decoration:line-through;'>{w_expected} ❌</span>"
                )
            else:
                words_html.append(
                    f"<span style='background:#FEF3C7; color:#B45309; padding:4px 8px; border-radius:6px;'>+{w_text}</span>"
                )

        st.markdown(f"<div style='line-height: 2.2; margin-bottom: 15px;'>{' '.join(words_html)}</div>", unsafe_allow_html=True)

        problematic = [
            w for w in res.word_breakdown
            if w.status in (WordPronunciationStatus.MISPRONOUNCED, WordPronunciationStatus.OMITTED)
        ]
        if problematic:
            st.markdown("##### 💡 Hướng dẫn sửa khẩu hình và phiên âm IPA:")
            for p in problematic:
                p_exp = html.escape(str(p.expected_word or ""))
                p_word = html.escape(str(p.word or ""))
                p_ipa = html.escape(str(p.ipa_phonetic or "N/A"))
                p_tip = html.escape(str(p.tip or "Luyện tập phát âm rõ âm tiết này."))
                if p.status == WordPronunciationStatus.OMITTED:
                    expander_label = f"Từ bị bỏ sót: {p.expected_word} ❌ (Chưa phát âm)"
                else:
                    expander_label = f"Từ: {p.expected_word} ⚠️ (Học sinh đọc thành: {p.word})"
                with st.expander(expander_label):
                    st.markdown(f"- **Phiên âm IPA chuẩn:** `{p_ipa}`", unsafe_allow_html=True)
                    st.markdown(f"- **Hướng dẫn khẩu hình:** {p_tip}", unsafe_allow_html=True)

        if res.general_actionable_tips:
            tips_text = " ".join(html.escape(str(tip)) for tip in res.general_actionable_tips)
            st.info("📌 **Lời khuyên từ Gia sư:** " + tips_text)

    def _render_topic_speech_tab(self, user_id: int) -> None:
        """Tab 2: Luyện nói tự do theo chủ đề và sửa lỗi Vinglish"""
        prompts_resp = self.speaking_controller.get_sample_prompts(SpeakingPracticeMode.TOPIC_SPEECH)
        prompts = prompts_resp.data if (prompts_resp and prompts_resp.success and prompts_resp.data) else []
        if not prompts:
            prompts = [
                {
                    "id": "TOPIC-01",
                    "mode": "TOPIC_SPEECH",
                    "title": "Introduce your favorite hobby",
                    "level": "A2-B1",
                    "sample_text": "Talk about what you enjoy doing in your free time, why you like it, and how often you do it.",
                    "tips": "Dùng thì hiện tại đơn, các liên từ (because, so, although) và từ vựng chỉ tần suất.",
                }
            ]

        options = {f"[{p.get('level', 'A2')}] {p.get('title', 'Topic')}": p for p in prompts}
        selected_label = st.selectbox("Chọn chủ đề giao tiếp:", list(options.keys()), key="select_topic_speech")
        selected_prompt = options.get(selected_label, next(iter(options.values())))
        topic_id = selected_prompt.get("id", "TOPIC-01")

        # Xóa kết quả chấm bài nói tự do cũ khi đổi chủ đề
        if st.session_state.get("_prev_topic_prompt_id") not in (None, topic_id):
            st.session_state["last_topic_result"] = None
        st.session_state["_prev_topic_prompt_id"] = topic_id

        escaped_title = html.escape(str(selected_prompt.get("title", "")))
        escaped_guide = html.escape(str(selected_prompt.get("sample_text", "")))
        escaped_tips = html.escape(str(selected_prompt.get("tips", "")))

        st.info(f"**Gợi ý chủ đề ({escaped_title}):** {escaped_guide}\n\n💡 *Mẹo:* {escaped_tips}")

        is_demo_mode = st.checkbox(
            "🧪 Dùng âm thanh mẫu thử nghiệm (Demo Mode - không cần Micro)",
            value=False,
            key="demo_mode_topic",
            help="Bật chế độ này để thử nghiệm phân tích bài nói tự do mà không cần thu âm.",
        )

        audio_bytes: Optional[bytes] = None
        filename = "topic_recording.wav"
        demo_transcript = ""

        if is_demo_mode:
            st.info("ℹ️ Chế độ Demo: Nhập hoặc chỉnh sửa đoạn văn bản giả lập bài nói của học sinh.")
            demo_transcript = st.text_area(
                "Đoạn văn giả lập bài nói của học sinh (STT Transcript):",
                value="I very like playing badminton with my friend on weekend. It help me stay healthy and relax after school.",
                key="mock_transcript_topic",
                help="Gia sư AI sẽ chấm điểm và gợi ý diễn đạt chuẩn bản xứ cho các câu Vinglish.",
            )
            audio_bytes = b"RIFF____WAVEfmt " + b"\x00" * 64
            filename = "demo_topic.wav"
        else:
            col_mic, col_file = st.columns([1, 1])
            with col_mic:
                st.markdown("**Cách 1: Thu âm bài nói bằng micro**")
                if hasattr(st, "audio_input"):
                    mic_audio = st.audio_input("Nhấn mic để nói về chủ đề này (tối đa 90 giây):", key="mic_topic")
                    if mic_audio:
                        audio_bytes = mic_audio.read()
                        filename = "mic_topic.wav"
                else:
                    st.info("Trình duyệt không hỗ trợ st.audio_input. Hãy dùng mục tải file bên cạnh.")

            with col_file:
                st.markdown("**Cách 2: Tải lên file bài nói có sẵn**")
                up_file = st.file_uploader(
                    "Tải file bài nói (.wav, .mp3, .m4a):",
                    type=["wav", "mp3", "m4a"],
                    key="file_topic",
                )
                if up_file and not audio_bytes:
                    audio_bytes = up_file.read()
                    filename = up_file.name

        if st.button("✨ Phân tích bài nói & Đề xuất cách diễn đạt", type="primary", use_container_width=True, key="btn_score_topic"):
            if not audio_bytes:
                st.warning("Vui lòng ghi âm bài nói của bạn trước khi phân tích.")
                return

            self.speaking_controller.configure_demo_mode(
                is_demo_mode=is_demo_mode,
                demo_transcript=demo_transcript,
            )

            with st.spinner("🤖 Gia sư AI đang chấm điểm độ trôi chảy và sửa lỗi diễn đạt..."):
                eval_resp = self.speaking_controller.evaluate_topic_speech(
                    user_id=user_id,
                    prompt_id=selected_prompt.get("id", "TOPIC-01"),
                    topic_title=selected_prompt.get("title", ""),
                    topic_prompt=selected_prompt.get("sample_text", ""),
                    audio_bytes=audio_bytes,
                    filename=filename,
                )
                if eval_resp.success and eval_resp.data:
                    st.session_state["last_topic_result"] = eval_resp.data
                    sum_resp = self.speaking_controller.get_progress_summary(user_id=user_id)
                    if sum_resp.success and sum_resp.data:
                        st.session_state["speaking_latest_summary"] = sum_resp.data
                else:
                    st.error(eval_resp.message or "Không thể phân tích bài nói lúc này.")

        res = st.session_state.get("last_topic_result")
        if res:
            self._display_topic_result(res)

    def _display_topic_result(self, res: Any) -> None:
        """Hiển thị kết quả đánh giá bài nói tự do"""
        st.markdown("<hr style='margin: 25px 0 20px 0;'/>", unsafe_allow_html=True)
        st.markdown("### 🎯 Đánh giá Kỹ năng Nói Tự Do")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tổng quan", f"{res.overall_score}/100")
        c2.metric("Trôi chảy", f"{res.fluency_score}/100")
        c3.metric("Phát âm", f"{res.pronunciation_score}/100")
        c4.metric("Tự nhiên", f"{res.naturalness_score}/100")

        escaped_transcript = html.escape(str(res.transcript_text or ""))
        st.markdown(f"**Văn bản gỡ băng:** *\"{escaped_transcript}\"*")

        if res.expression_improvements:
            st.markdown("#### 🛠️ Đề xuất diễn đạt chuẩn bản xứ (Sửa lỗi Vinglish):")
            for imp in res.expression_improvements:
                escaped_orig = html.escape(str(imp.original_expression or ""))
                escaped_native = html.escape(str(imp.native_rephrasing or ""))
                escaped_exp = html.escape(str(imp.explanation or ""))
                st.markdown(
                    f"""
                    <div style="background: #FFFBEB; border-left: 4px solid #F59E0B; padding: 10px 14px; margin-bottom: 8px; border-radius: 4px;">
                        <div style="color: #B45309; text-decoration: line-through;">❌ Bạn nói: <strong>"{escaped_orig}"</strong></div>
                        <div style="color: #15803D; font-weight: 700; margin-top: 4px;">✅ Nên nói: <strong>"{escaped_native}"</strong></div>
                        <div style="font-size: 0.85rem; color: #4B5563; margin-top: 4px;">💡 <em>{escaped_exp}</em></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        if res.native_full_response_rephrasing:
            st.markdown("#### 🌟 Bài nói hoàn chỉnh chuẩn bản xứ để tham khảo:")
            st.success(res.native_full_response_rephrasing)

        if res.general_actionable_tips:
            tips_text = " ".join(html.escape(str(tip)) for tip in res.general_actionable_tips)
            st.info("📌 **Lời khuyên từ Gia sư:** " + tips_text)

    def _render_progress_tab(self, user_id: int) -> None:
        """Tab 3: Báo cáo tiến độ luyện nói và thống kê lỗi phát âm"""
        sum_resp = self.speaking_controller.get_progress_summary(user_id=user_id)
        summary = sum_resp.data if (sum_resp and sum_resp.success and sum_resp.data) else {}
        if summary:
            st.session_state["speaking_latest_summary"] = summary
        st.markdown("### 📊 Thống Kê Tiến Bộ Luyện Nói")

        m1, m2, m3 = st.columns(3)
        m1.metric("Tổng số buổi luyện", summary.get("total_sessions", 0))
        m2.metric("Điểm Phát âm TB", summary.get("average_pronunciation_score", 0.0))
        m3.metric("Điểm Trôi chảy TB", summary.get("average_fluency_score", 0.0))

        rec = summary.get("recommended_focus", "")
        if rec:
            escaped_rec = html.escape(str(rec))
            st.info(f"💡 **Định hướng học tập:** {escaped_rec}")

        mispronounced = summary.get("most_mispronounced_words", [])
        if mispronounced:
            st.markdown("#### ⚠️ Top các từ bạn hay phát âm sai nhất:")
            for item in mispronounced:
                escaped_word = html.escape(str(item.get("word", "")))
                count = item.get("count", 0)
                st.markdown(f"- Từ **`{escaped_word}`**: đọc sai **{count}** lần", unsafe_allow_html=True)
        else:
            st.write("Chưa có từ nào bị phát âm sai nhiều lần. Hãy tiếp tục luyện tập!")

    @classmethod
    def _generate_demo_spoken_text(cls, sample_text: str) -> str:
        """Tương thích ngược: tạo câu đọc mẫu kịch bản 1 (~85 điểm)"""
        return cls._generate_scenario_spoken_text(sample_text, 1)

    @staticmethod
    def _generate_scenario_spoken_text(sample_text: str, scenario_idx: int) -> str:
        """Tạo câu đọc giả lập theo 3 kịch bản: ~85 điểm, ~55 điểm, 100 điểm"""
        words = sample_text.split()
        if not words:
            return sample_text

        if scenario_idx == 1:
            # Kịch bản 1: Đọc sai 1-2 từ (~85 điểm)
            demo_words = list(words)
            if len(demo_words) >= 4:
                if "wake" in demo_words:
                    demo_words[demo_words.index("wake")] = "walk"
                elif "went" in demo_words:
                    demo_words[demo_words.index("went")] = "go"
                elif "transforming" in demo_words:
                    demo_words[demo_words.index("transforming")] = "transfer"
                else:
                    demo_words[2] = demo_words[2] + "s"
                for art in ["at", "the", "a", "to"]:
                    if art in demo_words:
                        demo_words.remove(art)
                        break
            return " ".join(demo_words)

        elif scenario_idx == 2:
            # Kịch bản 2: Đọc sai & bỏ sót nhiều từ (~55 điểm)
            demo_words = [w for i, w in enumerate(words) if i % 2 == 0]
            if demo_words:
                demo_words[0] = demo_words[0] + "ed"
            return " ".join(demo_words)

        else:
            # Kịch bản 3: Đọc chuẩn 100% (100 điểm)
            return sample_text
