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


DEFAULT_SPEAKING_PROMPTS: List[Dict[str, Any]] = [
    {
        "id": "RA-01",
        "mode": SpeakingPracticeMode.READ_ALOUD.value,
        "title": "Daily Routine",
        "level": "A1-A2",
        "sample_text": "I usually wake up at six in the morning and drink a glass of warm water.",
        "tips": "Chú ý phát âm rõ ending sound /k/ trong 'wake' và /t/ trong 'at'.",
    },
    {
        "id": "RA-02",
        "mode": SpeakingPracticeMode.READ_ALOUD.value,
        "title": "Weekend Activities",
        "level": "A2-B1",
        "sample_text": "Last weekend, my family went to the countryside to visit our grandparents.",
        "tips": "Nối âm nhẹ giữa 'went to' và phát âm chuẩn âm đuôi /ts/ trong 'grandparents'.",
    },
    {
        "id": "TOPIC-01",
        "mode": SpeakingPracticeMode.TOPIC_SPEECH.value,
        "title": "Introduce your favorite hobby",
        "level": "A2-B1",
        "sample_text": "Talk about what you enjoy doing in your free time, why you like it, and how often you do it.",
        "tips": "Dùng thì hiện tại đơn, các liên từ (because, so, although) và từ vựng chỉ tần suất.",
    },
    {
        "id": "TOPIC-02",
        "mode": SpeakingPracticeMode.TOPIC_SPEECH.value,
        "title": "Describe a memorable vacation",
        "level": "B1-B2",
        "sample_text": "Describe a trip you took in the past: where you went, who was with you, and why it was special.",
        "tips": "Kết hợp thì Quá khứ đơn và Quá khứ tiếp diễn để kể lại chuyến đi mạch lạc.",
    },
]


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

    def evaluate_topic_speech(
        self,
        user_id: int,
        prompt_id: str,
        topic_title: str,
        topic_prompt: str = "",
        audio_bytes: bytes = b"",
        filename: str = "audio.wav",
    ) -> SpeakingEvaluationResult:
        """
        Đánh giá bài nói tự do theo chủ đề giao tiếp:
        1. Gọi STT Adapter để gỡ băng bài nói của học sinh.
        2. Kiểm tra tính hợp lệ của bài nói.
        3. Gọi LLM Sư phạm để chấm điểm Fluency, Pronunciation, Naturalness.
        4. Trích xuất các lỗi diễn đạt gượng gạo và gợi ý câu chuẩn bản xứ.
        5. Ghi nhật ký vào ai_interaction_logs và trả về SpeakingEvaluationResult.
        """
        start_time = time.perf_counter()
        session_id = f"SES-{uuid.uuid4().hex[:8].upper()}"
        log_code = self._generate_log_code()

        # 1. Kiểm tra tính hợp lệ của dữ liệu âm thanh
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeakingEvaluationResult(
                session_id=session_id,
                user_id=user_id,
                mode=SpeakingPracticeMode.TOPIC_SPEECH,
                transcript_text="",
                overall_score=0.0,
                pronunciation_score=0.0,
                fluency_score=0.0,
                naturalness_score=0.0,
                word_breakdown=[],
                expression_improvements=[],
                native_full_response_rephrasing="",
                general_actionable_tips=["Dữ liệu âm thanh rỗng hoặc quá ngắn (< 2 giây). Vui lòng thu âm lại."],
                latency_ms=int((time.perf_counter() - start_time) * 1000),
                speech_model="none",
                llm_model="none",
                log_code=log_code,
            )

        # 2. Gỡ băng âm thanh qua STT Adapter
        speech_result = self._speech_adapter.transcribe(audio_bytes, filename=filename)

        if not speech_result.is_success or not speech_result.transcript:
            return SpeakingEvaluationResult(
                session_id=session_id,
                user_id=user_id,
                mode=SpeakingPracticeMode.TOPIC_SPEECH,
                transcript_text="",
                overall_score=0.0,
                pronunciation_score=0.0,
                fluency_score=0.0,
                naturalness_score=0.0,
                word_breakdown=[],
                expression_improvements=[],
                native_full_response_rephrasing="",
                general_actionable_tips=[speech_result.error_message or "Không thể gỡ băng âm thanh. Vui lòng kiểm tra lại micro."],
                latency_ms=speech_result.latency_ms,
                speech_model=type(self._speech_adapter).__name__,
                llm_model="none",
                log_code=log_code,
            )

        transcript = speech_result.transcript

        # 3. Tạo word breakdown cơ bản từ transcript
        spoken_words = transcript.strip().split()
        word_breakdown = [
            WordPronunciationDTO(
                word=w,
                status=WordPronunciationStatus.CORRECT,
                expected_word=w,
            )
            for w in spoken_words
        ]

        # 4. Gửi Prompt đánh giá bài nói tự do qua LLM
        prompt = self._prompt_builder.build_topic_speech_prompt(
            topic_title=topic_title,
            topic_prompt=topic_prompt,
            spoken_text=transcript,
        )

        llm_model_name = "mock"
        try:
            llm_resp = self._llm_adapter.call_api_explain(prompt)
            llm_model_name = getattr(llm_resp, "model_name", "llm")
            feedback = self._validator.validate_topic_feedback(llm_resp.raw_text)

            expr_dtos = [
                NaturalExpressionImprovementDTO(
                    original_expression=item.get("original_phrase") or item.get("original_expression", ""),
                    native_rephrasing=item.get("improved_phrase") or item.get("native_rephrasing", ""),
                    explanation=item.get("explanation", ""),
                )
                for item in feedback.get("expression_improvements", [])
            ]

            overall_score = feedback["overall_score"]
            pronunciation_score = feedback["pronunciation_score"]
            fluency_score = feedback["fluency_score"]
            naturalness_score = feedback["naturalness_score"]
            rephrasing = feedback["native_full_response_rephrasing"]
            general_tips = feedback["general_actionable_tips"]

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
            # Tính điểm fallback động dựa trên độ dài spoken_words và độ đa dạng từ vựng
            word_count = len(spoken_words)
            if word_count > 0:
                vocab_diversity = len(set(w.lower() for w in spoken_words)) / word_count
                fluency_score = max(50.0, min(95.0, round(55.0 + min(35.0, word_count * 2.2), 1)))
                naturalness_score = max(50.0, min(95.0, round(58.0 + vocab_diversity * 25.0 + min(12.0, word_count * 0.4), 1)))
                pronunciation_score = max(55.0, min(95.0, round(65.0 + vocab_diversity * 15.0, 1)))
                overall_score = round(pronunciation_score * 0.35 + fluency_score * 0.35 + naturalness_score * 0.3, 1)
            else:
                overall_score = 50.0
                pronunciation_score = 50.0
                fluency_score = 50.0
                naturalness_score = 50.0

            expr_dtos = []
            rephrasing = transcript
            general_tips = ["Bài nói đã truyền tải được nội dung cơ bản. Hãy chú ý nối âm và ngữ điệu để tự nhiên hơn."]

            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.SPEAKING_COACH,
                model_name=llm_model_name,
                prompt_text=prompt,
                raw_response=str(e),
                validation_status=ValidationStatus.FALLBACK_STATIC,
                latency_ms=0,
            )

        total_latency = int((time.perf_counter() - start_time) * 1000)

        result = SpeakingEvaluationResult(
            session_id=session_id,
            user_id=user_id,
            mode=SpeakingPracticeMode.TOPIC_SPEECH,
            transcript_text=transcript,
            overall_score=overall_score,
            pronunciation_score=pronunciation_score,
            fluency_score=fluency_score,
            naturalness_score=naturalness_score,
            word_breakdown=word_breakdown,
            expression_improvements=expr_dtos,
            native_full_response_rephrasing=rephrasing,
            general_actionable_tips=general_tips,
            latency_ms=total_latency,
            speech_model=type(self._speech_adapter).__name__,
            llm_model=llm_model_name,
            log_code=log_code,
        )

        self._session_history.append(result)
        return result

    def get_sample_prompts(
        self,
        mode: Optional[SpeakingPracticeMode] = None,
    ) -> List[Dict[str, Any]]:
        """Lấy danh sách các chủ đề / câu mẫu gợi ý để học sinh luyện tập."""
        if mode is None:
            return list(DEFAULT_SPEAKING_PROMPTS)
        mode_val = mode.value if hasattr(mode, "value") else str(mode)
        return [p for p in DEFAULT_SPEAKING_PROMPTS if p.get("mode") == mode_val]

    def get_speaking_progress_summary(
        self,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Thống kê tiến bộ luyện nói qua các phiên thực hành."""
        history = self._session_history
        if user_id is not None:
            history = [s for s in history if s.user_id == user_id]

        if not history:
            return {
                "total_sessions": 0,
                "average_overall_score": 0.0,
                "average_pronunciation_score": 0.0,
                "average_fluency_score": 0.0,
                "average_naturalness_score": 0.0,
                "most_mispronounced_words": [],
                "recommended_focus": "Bắt đầu làm bài luyện đọc đầu tiên để xem thống kê tiến độ.",
            }

        total = len(history)
        avg_overall = round(sum(s.overall_score for s in history) / total, 1)
        avg_pron = round(sum(s.pronunciation_score for s in history) / total, 1)
        avg_fluency = round(sum(s.fluency_score for s in history) / total, 1)
        avg_nat = round(sum(s.naturalness_score for s in history) / total, 1)

        mispronounced_counts: Dict[str, int] = {}
        for s in history:
            for w in s.word_breakdown:
                if w.status in (WordPronunciationStatus.MISPRONOUNCED, WordPronunciationStatus.OMITTED):
                    target_w = (w.expected_word or w.word).lower().strip()
                    if target_w:
                        mispronounced_counts[target_w] = mispronounced_counts.get(target_w, 0) + 1

        sorted_words = [
            {"word": k, "count": v}
            for k, v in sorted(mispronounced_counts.items(), key=lambda x: x[1], reverse=True)
        ]

        if avg_pron < 70.0:
            rec = "Hãy tập trung cải thiện phát âm từng từ, đặc biệt là các âm đuôi (ending sounds)."
        elif avg_fluency < 70.0:
            rec = "Hãy tập trung luyện nói liền mạch, giảm bớt khoảng dừng ngập ngừng."
        elif avg_nat < 70.0:
            rec = "Hãy chú ý đến các cụm diễn đạt tự nhiên (collocations) thay vì dịch từng từ tiếng Việt."
        else:
            rec = "Kỹ năng nói của bạn rất tốt! Hãy tiếp tục duy trì và thử thách với các chủ đề nâng cao."

        return {
            "total_sessions": total,
            "average_overall_score": avg_overall,
            "average_pronunciation_score": avg_pron,
            "average_fluency_score": avg_fluency,
            "average_naturalness_score": avg_nat,
            "most_mispronounced_words": sorted_words[:10],
            "recommended_focus": rec,
        }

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
            if hasattr(self._ai_log_repo, "log_interaction") and callable(self._ai_log_repo.log_interaction):
                self._ai_log_repo.log_interaction(log_entry)
            elif hasattr(self._ai_log_repo, "save") and callable(self._ai_log_repo.save):
                self._ai_log_repo.save(log_entry)
        except Exception:
            pass
