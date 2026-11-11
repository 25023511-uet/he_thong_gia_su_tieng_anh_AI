"""
Speaking Service Module (Module II - AI Core)
Quản lý các nghiệp vụ Trợ lý Luyện Nói AI (Speaking Coach):
1. Đánh giá phát âm câu mẫu (Read-Aloud) qua STT và thuật toán so khớp cục bộ
2. Phân tích phiên âm IPA và hướng dẫn khẩu hình qua LLM Sư phạm
3. Tự động ghi nhật ký tương tác AI (AI Usage Log)
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional

from ai.adapters import (
    LLMApiAdapter,
    SpeechAdapterFactory,
    SpeechAdapterInterface,
    get_llm_adapter,
)
from ai.pronunciation_matcher import PronunciationMatcher
from ai.prompt_builder import PromptBuilder
from ai.validator import AIResponseValidator
from models.dto import (
    NaturalExpressionImprovementDTO,
    SpeakingEvaluationResult,
    WordPronunciationDTO,
)
from models.enums import (
    AIInteractionType,
    SpeakingPracticeMode,
    ValidationStatus,
    WordPronunciationStatus,
)
from models.quiz_models import AIInteractionLog


class SpeakingService:
    """
    Dịch vụ Gia sư Luyện Nói AI (Speaking Coach).
    Điều phối luồng tiếp nhận âm thanh, gỡ băng STT, so khớp phát âm và phân tích sư phạm qua LLM.
    """

    def __init__(
        self,
        speech_adapter: Optional[SpeechAdapterInterface] = None,
        llm_adapter: Optional[LLMApiAdapter] = None,
        ai_log_repo: Optional[Any] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        validator: Optional[AIResponseValidator] = None,
    ):
        self._speech_adapter: SpeechAdapterInterface = speech_adapter or SpeechAdapterFactory.get_adapter()
        self._llm_adapter: LLMApiAdapter = llm_adapter or get_llm_adapter()
        self._ai_log_repo = ai_log_repo
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._validator = validator or AIResponseValidator()
        self._session_history: List[SpeakingEvaluationResult] = []

    @staticmethod
    def _generate_log_code() -> str:
        """Sinh mã nhật ký duy nhất dạng SPK-YYYYMMDD-XXXX"""
        date_str = time.strftime("%Y%m%d")
        rand_suffix = uuid.uuid4().hex[:6].upper()
        return f"SPK-{date_str}-{rand_suffix}"

    def evaluate_read_aloud(
        self,
        user_id: int,
        prompt_id: str,
        sample_text: str,
        audio_bytes: bytes,
        filename: str = "audio.wav",
    ) -> SpeakingEvaluationResult:
        """
        Đánh giá bài đọc câu mẫu theo chế độ Read-Aloud:
        1. Gỡ băng STT từ giọng nói của học sinh.
        2. Dùng thuật toán so khớp cục bộ PronunciationMatcher để chấm độ chính xác phát âm.
        3. Phân tích các từ phát âm chưa chuẩn / bỏ sót qua LLM để lấy ký hiệu IPA và mẹo khẩu hình.
        4. Ghi log tương tác AI và trả về SpeakingEvaluationResult.
        """
        start_time = time.perf_counter()
        session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
        log_code = self._generate_log_code()

        # 1. Kiểm tra tính hợp lệ của dữ liệu âm thanh
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeakingEvaluationResult(
                session_id=session_id,
                user_id=user_id,
                mode=SpeakingPracticeMode.READ_ALOUD,
                transcript_text="",
                overall_score=0.0,
                pronunciation_score=0.0,
                fluency_score=0.0,
                naturalness_score=0.0,
                word_breakdown=[],
                general_actionable_tips=["Dữ liệu âm thanh rỗng hoặc quá ngắn (< 2 giây). Vui lòng thu âm lại."],
                latency_ms=int((time.perf_counter() - start_time) * 1000),
                speech_model="none",
                llm_model="none",
                log_code=log_code,
            )

        # 2. Bước 1: Gỡ băng âm thanh qua STT Adapter
        speech_result = self._speech_adapter.transcribe(audio_bytes, filename=filename)

        if not speech_result.is_success or not speech_result.transcript:
            return SpeakingEvaluationResult(
                session_id=session_id,
                user_id=user_id,
                mode=SpeakingPracticeMode.READ_ALOUD,
                transcript_text="",
                overall_score=0.0,
                pronunciation_score=0.0,
                fluency_score=0.0,
                naturalness_score=0.0,
                word_breakdown=[],
                general_actionable_tips=[speech_result.error_message or "Không thể gỡ băng âm thanh. Vui lòng kiểm tra lại micro."],
                latency_ms=speech_result.latency_ms,
                speech_model=type(self._speech_adapter).__name__,
                llm_model="none",
                log_code=log_code,
            )

        transcript = speech_result.transcript

        # 3. Bước 2: So khớp chuỗi từ cục bộ (PronunciationMatcher)
        accuracy_score, word_breakdown = PronunciationMatcher.align_and_score(
            expected_text=sample_text,
            spoken_text=transcript,
        )

        # 4. Bước 3: Tìm các từ đọc chưa chuẩn hoặc bỏ sót để yêu cầu LLM cung cấp IPA
        problematic_words = [
            {
                "expected_word": w.expected_word,
                "spoken_word": w.word,
                "status": w.status.value,
            }
            for w in word_breakdown
            if w.status != WordPronunciationStatus.CORRECT
        ]

        general_tips: List[str] = []
        llm_model_name = "mock"

        if problematic_words:
            prompt = self._prompt_builder.build_read_aloud_prompt(
                expected_text=sample_text,
                spoken_text=transcript,
                problematic_words=problematic_words,
            )

            try:
                llm_resp = self._llm_adapter.call_api_explain(prompt)
                llm_model_name = getattr(llm_resp, "model_name", "llm")
                feedback_data = self._validator.validate_read_aloud_feedback(llm_resp.raw_text)

                # Ánh xạ phiên âm IPA và tip vào từng từ tương ứng trong word_breakdown
                phonetic_map: Dict[str, Dict[str, str]] = {
                    item["expected_word"]: item
                    for item in feedback_data.get("phonetic_tips", [])
                    if item.get("expected_word")
                }

                for item in word_breakdown:
                    if item.status != WordPronunciationStatus.CORRECT and item.expected_word in phonetic_map:
                        info = phonetic_map[item.expected_word]
                        item.ipa_phonetic = info.get("ipa_phonetic", "")
                        item.tip = info.get("tip", "")

                general_tips = feedback_data.get("general_actionable_tips", [])

                # Ghi nhật ký tương tác AI
                self._record_ai_log(
                    log_code=log_code,
                    user_id=user_id,
                    interaction_type=AIInteractionType.SPEAKING_COACH,
                    model_name=llm_model_name,
                    prompt_text=prompt,
                    raw_response=llm_resp.raw_text,
                    validation_status=ValidationStatus.SUCCESS,
                    latency_ms=getattr(llm_resp, "latency_ms", 0),
                )
            except Exception as e:
                # Fallback an toàn nếu LLM gặp sự cố
                general_tips = ["Hãy chú ý đọc rõ các âm tiết và bật âm đuôi (ending sounds) của câu."]
                self._record_ai_log(
                    log_code=log_code,
                    user_id=user_id,
                    interaction_type=AIInteractionType.SPEAKING_COACH,
                    model_name=llm_model_name,
                    prompt_text=f"Read-aloud evaluation for prompt {prompt_id}",
                    raw_response=str(e),
                    validation_status=ValidationStatus.API_ERROR,
                    latency_ms=0,
                )
        else:
            general_tips = ["Tuyệt vời! Bạn đã phát âm chuẩn xác và đầy đủ toàn bộ các từ trong câu mẫu."]

        # 5. Tính toán các điểm số thành phần
        pronunciation_score = accuracy_score
        fluency_score = min(100.0, accuracy_score + 10.0) if accuracy_score >= 80.0 else accuracy_score
        overall_score = round(0.7 * pronunciation_score + 0.3 * fluency_score, 1)

        total_latency = int((time.perf_counter() - start_time) * 1000)

        result = SpeakingEvaluationResult(
            session_id=session_id,
            user_id=user_id,
            mode=SpeakingPracticeMode.READ_ALOUD,
            transcript_text=transcript,
            overall_score=overall_score,
            pronunciation_score=pronunciation_score,
            fluency_score=fluency_score,
            naturalness_score=100.0,
            word_breakdown=word_breakdown,
            expression_improvements=[],
            native_full_response_rephrasing=sample_text,
            general_actionable_tips=general_tips,
            latency_ms=total_latency,
            speech_model=type(self._speech_adapter).__name__,
            llm_model=llm_model_name,
            log_code=log_code,
        )

        self._session_history.append(result)
        return result

    def _record_ai_log(
        self,
        log_code: str,
        user_id: int,
        interaction_type: AIInteractionType,
        model_name: str,
        prompt_text: str,
        raw_response: str,
        validation_status: ValidationStatus,
        latency_ms: int,
    ) -> None:
        """Ghi nhận nhật ký tương tác AI một cách an toàn."""
        if not self._ai_log_repo:
            return

        try:
            log_entry = AIInteractionLog(
                log_code=log_code,
                user_id=user_id,
                interaction_type=interaction_type,
                model_name=model_name,
                prompt_text=prompt_text,
                raw_response=raw_response,
                validation_status=validation_status,
                latency_ms=latency_ms,
            )
            self._ai_log_repo.save(log_entry)
        except Exception:
            pass
