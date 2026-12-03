"""
Shared UI Helpers for IELTS Reading & Listening Modules (Presentation Layer)
Chứa các thành phần giao diện dùng chung: kiểm tra ngữ cảnh Streamlit, định dạng Markdown chống XSS,
điều khiển rerun toàn trang từ trong @st.fragment, đồng hồ đếm ngược, huy hiệu tag và bảng điểm Band Score.
"""

from __future__ import annotations

import html
import inspect
import json
import re
from typing import Iterable, Optional

import streamlit as st


def has_streamlit_context() -> bool:
    """Kiểm tra đang chạy trong phiên ScriptRunContext thực của Streamlit hay không."""
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx

        return get_script_run_ctx() is not None
    except Exception:
        return False


def trigger_full_rerun() -> None:
    """Kích hoạt rerun toàn ứng dụng (hỗ trợ thoát @st.fragment sạch sẽ trên Streamlit >= 1.37)."""
    rerun_fn = st.rerun
    try:
        sig = inspect.signature(rerun_fn)
        if "scope" in sig.parameters:
            rerun_fn(scope="app")
            return
    except (ValueError, TypeError):
        pass
    rerun_fn()


def format_duration(seconds: Optional[int]) -> str:
    """Định dạng thời gian làm bài sang tiếng Việt dễ đọc."""
    total_sec = max(0, int(seconds or 0))
    mins, secs = divmod(total_sec, 60)
    if mins == 0:
        return f"{secs} giây"
    return f"{mins} phút {secs:02d} giây"


def format_safe_markdown(text: str) -> str:
    """Escape HTML chống XSS trước khi chuyển đổi Markdown cơ bản sang HTML an toàn."""
    safe = html.escape(str(text or "").strip())
    if not safe:
        return ""
    safe = re.sub(r"^###?\s*(.+)$", r"<strong>\1</strong>", safe, flags=re.MULTILINE)
    safe = re.sub(r"^\s*[-*]\s+", "• ", safe, flags=re.MULTILINE)
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", safe)
    return safe.replace("\n", "<br/>")


def render_tag_badges_html(tags: Iterable[str]) -> str:
    """Tạo chuỗi HTML các huy hiệu .badge-tag chuẩn thiết kế IELTS của PrepAI."""
    return " ".join(
        f"<span class='badge-tag'>{html.escape(str(tag))}</span>"
        for tag in tags
        if str(tag).strip()
    )


def render_countdown_badge(
    remaining_sec: int,
    prefix_label: str = "⏳ Thời gian còn lại:",
    warn_threshold_sec: int = 180,
) -> None:
    """Render huy hiệu đồng hồ đếm ngược (chuyển đỏ cảnh báo khi gần hết giờ)."""
    clamped = max(0, int(remaining_sec))
    mins, secs = divmod(clamped, 60)
    is_urgent = clamped <= warn_threshold_sec

    bg = "#FEF2F2" if is_urgent else "#EFF6FF"
    border = "#FCA5A5" if is_urgent else "#BFDBFE"
    color = "#B91C1C" if is_urgent else "#1D4ED8"

    st.markdown(
        f"""
        <div style="display: inline-flex; align-items: center; gap: 8px; background: {bg}; border: 1px solid {border}; border-radius: 20px; padding: 4px 14px; font-size: 0.85rem; font-weight: 700; color: {color}; margin-bottom: 10px;">
            <span>{html.escape(prefix_label)}</span>
            <span style="font-family: monospace; font-size: 0.96rem;">{mins:02d}:{secs:02d}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_elapsed_badge(
    elapsed_sec: int,
    prefix_label: str = "⏱️ Thời gian hoàn thành:",
) -> None:
    """Render huy hiệu thời gian hoàn thành bài thi."""
    clamped = max(0, int(elapsed_sec))
    mins, secs = divmod(clamped, 60)
    st.markdown(
        f"""
        <div style="display: inline-flex; align-items: center; gap: 8px; background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 20px; padding: 4px 14px; font-size: 0.85rem; font-weight: 700; color: #1D4ED8; margin-bottom: 10px;">
            <span>{html.escape(prefix_label)}</span>
            <span style="font-family: monospace; font-size: 0.95rem;">{mins:02d}:{secs:02d}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overall_score_banner(
    title: str,
    band_score: Optional[float],
    score_10: float,
    correct_count: int,
    total_questions: int,
    percentage: float,
    time_taken_seconds: Optional[int],
    summary_feedback: str,
    auto_submitted: bool = False,
) -> None:
    """Hiển thị Banner Tổng kết Điểm số & IELTS Band Score nền tối #1E293B chữ Cyan #38BDF8."""
    safe_title = html.escape(title)
    safe_feedback = html.escape(summary_feedback or "")

    band_block = ""
    if band_score is not None:
        band_block = (
            f'<div style="font-size: 2.35rem; font-weight: 800; color: #38BDF8; margin: 4px 0;">'
            f'IELTS Band {band_score:.1f}</div>'
            f'<div style="font-size: 0.95rem; color: #E2E8F0; font-weight: 600;">'
            f'Thang điểm 10: <b>{score_10} / 10</b></div>'
        )
    else:
        band_block = (
            f'<div style="font-size: 2.2rem; font-weight: 800; color: #38BDF8; margin: 4px 0;">'
            f'{score_10} / 10</div>'
        )

    time_line = ""
    if time_taken_seconds is not None:
        formatted_time = html.escape(format_duration(time_taken_seconds))
        time_line = (
            f'<div style="font-size: 0.85rem; color: #38BDF8; font-weight: 600; margin-top: 6px;">'
            f'⏱️ Thời gian hoàn thành: {formatted_time}</div>'
        )

    auto_line = ""
    if auto_submitted:
        auto_line = (
            '<div style="display:inline-block; background:#7C2D12; color:#FED7AA; '
            'border-radius:999px; padding:2px 10px; font-size:0.76rem; font-weight:600; margin-top:8px;">'
            '⏰ Hết giờ làm bài — Hệ thống đã tự động nộp bài</div>'
        )

    banner_parts = [
        '<div style="background: #1E293B; color: #FFFFFF; border-radius: 12px; padding: 18px 22px; margin-bottom: 18px; text-align: center;">',
        f'<div style="font-size: 0.82rem; color: #94A3B8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">{safe_title}</div>',
        band_block,
        f'<div style="font-size: 0.95rem; color: #E2E8F0; margin-top: 4px;">Số câu đúng: <b>{correct_count} / {total_questions}</b> ({percentage}%)</div>',
    ]
    if time_line:
        banner_parts.append(time_line)
    if auto_line:
        banner_parts.append(auto_line)
    if safe_feedback:
        banner_parts.append(
            f'<div style="font-size: 0.86rem; color: #CBD5E1; margin-top: 10px; font-style: italic;">{safe_feedback}</div>'
        )
    banner_parts.append("</div>")

    st.markdown("".join(banner_parts), unsafe_allow_html=True)


def render_tts_button(
    text: str,
    widget_id: str,
    play_label: str = "🔊 Nghe đọc mẫu chuẩn",
    lang: str = "en-GB",
    include_pause: bool = False,
) -> None:
    """Render trình phát giọng nói trình duyệt (Web Speech API) an toàn XSS dùng chung cho Speaking & Listening."""
    if not has_streamlit_context() or not hasattr(st, "components") or not hasattr(st.components, "v1"):
        return

    safe_id = re.sub(r"[^a-zA-Z0-9_]", "_", str(widget_id or "tts"))
    safe_json = json.dumps(str(text or "")).replace("</", "<\\/")
    safe_play = html.escape(play_label)
    safe_lang = json.dumps(lang)

    pause_buttons = ""
    pause_funcs = ""
    if include_pause:
        pause_buttons = (
            f'<button onclick="pauseTts_{safe_id}()" style="background:#FFFFFF; color:#0F172A; border:1px solid #CBD5E1; border-radius:6px; padding:6px 12px; font-weight:600; cursor:pointer;">⏸️ Tạm dừng</button>'
            f'<button onclick="resumeTts_{safe_id}()" style="background:#FFFFFF; color:#0F172A; border:1px solid #CBD5E1; border-radius:6px; padding:6px 12px; font-weight:600; cursor:pointer;">▶️ Tiếp tục</button>'
        )
        pause_funcs = f"""
            function pauseTts_{safe_id}() {{
                if ('speechSynthesis' in window && window.speechSynthesis.speaking && !window.speechSynthesis.paused) {{
                    window.speechSynthesis.pause();
                    document.getElementById('status_{safe_id}').innerText = 'Đã tạm dừng';
                }}
            }}
            function resumeTts_{safe_id}() {{
                if ('speechSynthesis' in window && window.speechSynthesis.paused) {{
                    window.speechSynthesis.resume();
                    document.getElementById('status_{safe_id}').innerText = 'Đang phát tiếp...';
                }}
            }}
        """

    html_player = f"""
    <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; background:#F8FAFC; border:1px solid #CBD5E1; border-radius:8px; padding:8px 12px; font-family:sans-serif;">
        <button onclick="playTts_{safe_id}()" style="background:#2563EB; color:#fff; border:none; border-radius:6px; padding:6px 12px; font-weight:700; cursor:pointer;">{safe_play}</button>
        {pause_buttons}
        <button onclick="stopTts_{safe_id}()" style="background:#FFFFFF; color:#0F172A; border:1px solid #CBD5E1; border-radius:6px; padding:6px 10px; font-weight:600; cursor:pointer;">⏹️ Dừng</button>
        <label style="font-size:12px; color:#334155;">Tốc độ:
            <select id="rate_{safe_id}" style="border-radius:4px; padding:2px 6px;">
                <option value="0.85">0.85x</option>
                <option value="1.0" selected>1.0x</option>
                <option value="1.15">1.15x</option>
            </select>
        </label>
        <span id="status_{safe_id}" style="font-size:12px; color:#64748B;">Sẵn sàng</span>
    </div>
    <script>
        const scriptText_{safe_id} = {safe_json};
        function playTts_{safe_id}() {{
            if (!('speechSynthesis' in window)) {{
                document.getElementById('status_{safe_id}').innerText = 'Trình duyệt không hỗ trợ SpeechSynthesis';
                return;
            }}
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(scriptText_{safe_id});
            utter.lang = {safe_lang};
            utter.rate = parseFloat(document.getElementById('rate_{safe_id}').value || '1.0');
            utter.onend = () => {{ document.getElementById('status_{safe_id}').innerText = 'Đã phát xong'; }};
            document.getElementById('status_{safe_id}').innerText = 'Đang phát...';
            window.speechSynthesis.speak(utter);
        }}
        {pause_funcs}
        function stopTts_{safe_id}() {{
            if ('speechSynthesis' in window) window.speechSynthesis.cancel();
            document.getElementById('status_{safe_id}').innerText = 'Đã dừng';
        }}
    </script>
    """
    st.components.v1.html(html_player, height=62)
