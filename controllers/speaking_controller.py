"""
Speaking Controller Module (Application Layer)
Điều phối nghiệp vụ Trợ lý Luyện Nói AI (Speaking Coach) theo chuẩn ServiceResponse.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from controllers.base import BaseController
from models.dto import ServiceResponse, SpeakingEvaluationResult
from services.speaking_service import SpeakingService
from utils.exceptions import ValidationError


class SpeakingController(BaseController):
    """Controller điều phối luyện đọc câu mẫu, nói tự do và thống kê tiến bộ Speaking."""

    def __init__(self, speaking_service: Optional[Any] = None) -> None:
        super().__init__(logger_name="PrepAI.SpeakingController")
        self._speaking_service = speaking_service or SpeakingService()

    def get_sample_prompts(self, mode: Optional[Any] = None) -> ServiceResponse[List[Dict[str, Any]]]:
        """Lấy danh sách câu mẫu hoặc chủ đề luyện nói theo chế độ."""
        return self._safe_execute(
            "get_sample_prompts",
            lambda: self._speaking_service.get_sample_prompts(mode),
        )

    def configure_demo_mode(self, is_demo_mode: bool, demo_transcript: str = "") -> ServiceResponse[bool]:
        """Thiết lập ngữ cảnh gỡ băng giả lập an toàn ở tầng Service khi chạy Demo Mode."""

        def _action() -> bool:
            adapter = getattr(self._speaking_service, "_speech_adapter", None)
            if adapter is None:
                return False
            if is_demo_mode:
                if hasattr(adapter, "set_mock_transcript"):
                    adapter.set_mock_transcript(demo_transcript)
            else:
                if hasattr(adapter, "set_mock_transcript"):
                    adapter.set_mock_transcript("")
                if hasattr(adapter, "mock_override_transcript"):
                    adapter.mock_override_transcript = None
            return True

        return self._safe_execute("configure_demo_mode", _action)

    def evaluate_read_aloud(
        self,
        user_id: int,
        prompt_id: str,
        sample_text: str,
        audio_bytes: bytes,
        filename: str = "audio.wav",
    ) -> ServiceResponse[SpeakingEvaluationResult]:
        """Điều phối đánh giá phát âm câu mẫu (Read-Aloud)."""

        def _action() -> SpeakingEvaluationResult:
            if int(user_id) <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            clean_text = (sample_text or "").strip()
            if not clean_text:
                raise ValidationError("Nội dung câu mẫu không được để trống.", field_name="sample_text")
            if not audio_bytes:
                raise ValidationError("Dữ liệu âm thanh không được để trống.", field_name="audio_bytes")
            return self._speaking_service.evaluate_read_aloud(
                user_id=int(user_id),
                prompt_id=(prompt_id or "RA-01").strip(),
                sample_text=clean_text,
                audio_bytes=audio_bytes,
                filename=filename or "audio.wav",
            )

        return self._safe_execute("evaluate_read_aloud", _action)

    def evaluate_topic_speech(
        self,
        user_id: int,
        prompt_id: str,
        topic_title: str,
        topic_prompt: str,
        audio_bytes: bytes,
        filename: str = "topic.wav",
    ) -> ServiceResponse[SpeakingEvaluationResult]:
        """Điều phối đánh giá bài nói tự do theo chủ đề (Topic Speech)."""

        def _action() -> SpeakingEvaluationResult:
            if int(user_id) <= 0:
                raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            clean_title = (topic_title or "").strip()
            if not clean_title:
                raise ValidationError("Tiêu đề chủ đề nói không được để trống.", field_name="topic_title")
            if not audio_bytes:
                raise ValidationError("Dữ liệu âm thanh không được để trống.", field_name="audio_bytes")
            return self._speaking_service.evaluate_topic_speech(
                user_id=int(user_id),
                prompt_id=(prompt_id or "TOPIC-01").strip(),
                topic_title=clean_title,
                topic_prompt=(topic_prompt or "").strip(),
                audio_bytes=audio_bytes,
                filename=filename or "topic.wav",
            )

        return self._safe_execute("evaluate_topic_speech", _action)

    def get_progress_summary(self, user_id: Optional[int] = None) -> ServiceResponse[Dict[str, Any]]:
        """Thống kê tiến bộ luyện nói của học viên."""

        def _action() -> Dict[str, Any]:
            clean_uid: Optional[int] = None
            if user_id is not None:
                clean_uid = int(user_id)
                if clean_uid <= 0:
                    raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
            return self._speaking_service.get_speaking_progress_summary(user_id=clean_uid)

        return self._safe_execute("get_progress_summary", _action)
