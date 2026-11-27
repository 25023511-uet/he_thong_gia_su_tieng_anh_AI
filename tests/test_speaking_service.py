"""
Unit and Integration tests for SpeakingService (Module II - Speaking Coach)
Kiểm thử toàn diện luồng Luyện đọc câu mẫu (Read-Aloud - US1 MVP) với Mock Adapters.
"""

import json
import unittest
from unittest.mock import MagicMock

from ai.adapters import MockLLMAdapter, MockSpeechAdapter
from models.dto import LLMResponse, SpeakingEvaluationResult
from models.enums import (
    AIInteractionType,
    SpeakingPracticeMode,
    WordPronunciationStatus,
)
from services.speaking_service import SpeakingService


class TestSpeakingServiceReadAloud(unittest.TestCase):
    """Kiểm thử nghiệp vụ Luyện đọc câu mẫu Read-Aloud trong SpeakingService."""

    def test_evaluate_read_aloud_empty_audio_returns_zero(self):
        """Kiểm tra âm thanh rỗng bị từ chối an toàn."""
        service = SpeakingService(
            speech_adapter=MockSpeechAdapter(),
            llm_adapter=MockLLMAdapter(),
        )

        result = service.evaluate_read_aloud(
            user_id=1,
            prompt_id="PR_001",
            sample_text="She has lived in London for five years.",
            audio_bytes=b"",
        )

        self.assertIsInstance(result, SpeakingEvaluationResult)
        self.assertEqual(result.overall_score, 0.0)
        self.assertEqual(result.transcript_text, "")
        self.assertIn("rỗng", result.general_actionable_tips[0].lower())

    def test_evaluate_read_aloud_exact_match(self):
        """Học sinh đọc chuẩn xác 100% câu mẫu."""
        sample_text = "She has lived in London for five years."
        speech_adapter = MockSpeechAdapter(default_transcript="She has lived in London for five years")
        llm_adapter = MockLLMAdapter()

        service = SpeakingService(
            speech_adapter=speech_adapter,
            llm_adapter=llm_adapter,
        )

        result = service.evaluate_read_aloud(
            user_id=1,
            prompt_id="PR_001",
            sample_text=sample_text,
            audio_bytes=b"dummy_valid_wav_audio_bytes_123456",
        )

        self.assertEqual(result.overall_score, 100.0)
        self.assertEqual(result.pronunciation_score, 100.0)
        self.assertEqual(result.mode, SpeakingPracticeMode.READ_ALOUD)
        self.assertEqual(len(result.word_breakdown), 8)

        # Toàn bộ từ phải là CORRECT
        for w in result.word_breakdown:
            self.assertEqual(w.status, WordPronunciationStatus.CORRECT)

    def test_evaluate_read_aloud_with_mispronounced_and_omitted_words(self):
        """Học sinh nuốt từ 'has' và phát âm sai 'lived' thành 'live'."""
        sample_text = "She has lived in London for five years."
        speech_adapter = MockSpeechAdapter(default_transcript="She live in London for five years")

        # Mock LLM trả về JSON phân tích IPA
        mock_llm = MagicMock()
        mock_llm.model_name = "mock-llm-phonetic"
        mock_llm_json = json.dumps({
            "phonetic_tips": [
                {
                    "expected_word": "lived",
                    "spoken_word": "live",
                    "ipa_phonetic": "/lɪvd/",
                    "tip": "Bật âm đuôi /d/ rõ ràng ở cuối từ 'lived'.",
                },
                {
                    "expected_word": "has",
                    "spoken_word": "",
                    "ipa_phonetic": "/hæz/",
                    "tip": "Chú ý phát âm rõ từ 'has'.",
                }
            ],
            "general_actionable_tips": ["Đọc chậm lại một nhịp để không nuốt âm."]
        })
        mock_llm.call_api_explain.return_value = LLMResponse(
            raw_text=mock_llm_json,
            model_name="mock-llm-phonetic",
            latency_ms=120,
            success=True,
        )

        mock_log_repo = MagicMock()

        service = SpeakingService(
            speech_adapter=speech_adapter,
            llm_adapter=mock_llm,
            ai_log_repo=mock_log_repo,
        )

        result = service.evaluate_read_aloud(
            user_id=10,
            prompt_id="PR_002",
            sample_text=sample_text,
            audio_bytes=b"dummy_valid_wav_audio_bytes_123456",
        )

        # 6 từ đúng trên 8 từ mẫu -> 75% accuracy
        self.assertAlmostEqual(result.pronunciation_score, 75.0, places=1)
        self.assertGreater(result.overall_score, 0.0)

        # Kiểm tra chi tiết từ bị lỗi
        word_dict = {w.expected_word: w for w in result.word_breakdown if w.expected_word}

        self.assertIn("lived", word_dict)
        self.assertEqual(word_dict["lived"].status, WordPronunciationStatus.MISPRONOUNCED)
        self.assertEqual(word_dict["lived"].ipa_phonetic, "/lɪvd/")
        self.assertIn("âm đuôi /d/", word_dict["lived"].tip)

        self.assertIn("has", word_dict)
        self.assertEqual(word_dict["has"].status, WordPronunciationStatus.OMITTED)
        self.assertEqual(word_dict["has"].ipa_phonetic, "/hæz/")

        # Kiểm tra ghi log AI
        mock_log_repo.log_interaction.assert_called_once()
        saved_log = mock_log_repo.log_interaction.call_args[0][0]
        self.assertEqual(saved_log.interaction_type, AIInteractionType.SPEAKING_COACH)

    def test_evaluate_read_aloud_llm_failure_fallback(self):
        """Kiểm tra fallback an toàn khi LLM gặp lỗi mạng / exception."""
        sample_text = "She has lived in London."
        speech_adapter = MockSpeechAdapter(default_transcript="She live in London")

        mock_llm = MagicMock()
        mock_llm.call_api_explain.side_effect = Exception("LLM connection timeout")

        service = SpeakingService(
            speech_adapter=speech_adapter,
            llm_adapter=mock_llm,
        )

        # Không được crash ứng dụng, vẫn phải trả kết quả
        result = service.evaluate_read_aloud(
            user_id=1,
            prompt_id="PR_003",
            sample_text=sample_text,
            audio_bytes=b"dummy_valid_wav_audio_bytes_123456",
        )

        self.assertIsInstance(result, SpeakingEvaluationResult)
        self.assertGreater(result.overall_score, 0.0)
        self.assertIn("ending sounds", result.general_actionable_tips[0])


class TestSpeakingServiceTopicSpeech(unittest.TestCase):
    """Kiểm thử nghiệp vụ Luyện nói theo Chủ đề (Topic Speech - US2)."""

    def test_evaluate_topic_speech_empty_audio_returns_zero(self):
        service = SpeakingService(
            speech_adapter=MockSpeechAdapter(),
            llm_adapter=MockLLMAdapter(),
        )
        result = service.evaluate_topic_speech(
            user_id=1,
            prompt_id="TOPIC_001",
            topic_title="Introduce your favorite hobby",
            audio_bytes=b"",
        )
        self.assertEqual(result.overall_score, 0.0)
        self.assertEqual(result.mode, SpeakingPracticeMode.TOPIC_SPEECH)
        self.assertIn("rỗng", result.general_actionable_tips[0].lower())

    def test_evaluate_topic_speech_success_with_improvements(self):
        speech_adapter = MockSpeechAdapter(
            default_transcript="In my free time I very like playing football with my friend."
        )
        mock_llm = MagicMock()
        mock_llm.model_name = "mock-llm-evaluator"
        mock_feedback_json = json.dumps({
            "overall_score": 82.0,
            "pronunciation_score": 80.0,
            "fluency_score": 85.0,
            "naturalness_score": 80.0,
            "expression_improvements": [
                {
                    "original_phrase": "I very like playing",
                    "improved_phrase": "I really enjoy playing",
                    "explanation": "Trong tiếng Anh không dùng 'very like', nên dùng 'really enjoy' hoặc 'like ... very much'.",
                }
            ],
            "native_full_response_rephrasing": "In my spare time, I really enjoy playing football with my friends.",
            "general_actionable_tips": ["Chú ý các cụm từ collocations tự nhiên."],
        })
        mock_llm.call_api_explain.return_value = LLMResponse(
            raw_text=mock_feedback_json,
            model_name="mock-llm-evaluator",
            latency_ms=200,
            success=True,
        )

        service = SpeakingService(
            speech_adapter=speech_adapter,
            llm_adapter=mock_llm,
        )

        result = service.evaluate_topic_speech(
            user_id=2,
            prompt_id="TOPIC_001",
            topic_title="Introduce your favorite hobby",
            topic_prompt="Talk about what you enjoy doing in your free time.",
            audio_bytes=b"valid_dummy_audio_bytes_123456",
        )

        self.assertEqual(result.overall_score, 82.0)
        self.assertEqual(result.mode, SpeakingPracticeMode.TOPIC_SPEECH)
        self.assertEqual(len(result.expression_improvements), 1)
        self.assertEqual(result.expression_improvements[0].improved_phrase, "I really enjoy playing")
        self.assertIn("really enjoy", result.native_full_response_rephrasing)

    def test_evaluate_topic_speech_llm_failure_fallback(self):
        speech_adapter = MockSpeechAdapter(default_transcript="I like reading books.")
        mock_llm = MagicMock()
        mock_llm.call_api_explain.side_effect = Exception("Service error")

        service = SpeakingService(
            speech_adapter=speech_adapter,
            llm_adapter=mock_llm,
        )
        result = service.evaluate_topic_speech(
            user_id=2,
            prompt_id="TOPIC_001",
            topic_title="Reading books",
            audio_bytes=b"valid_dummy_audio_bytes_123456",
        )
        self.assertGreater(result.overall_score, 0.0)
        self.assertEqual(result.transcript_text, "I like reading books.")


class TestSpeakingServiceSamplePromptsAndSummary(unittest.TestCase):
    """Kiểm thử ngân hàng chủ đề và thống kê tiến bộ (US3)."""

    def test_get_sample_prompts_all_and_filtered(self):
        service = SpeakingService(
            speech_adapter=MockSpeechAdapter(),
            llm_adapter=MockLLMAdapter(),
        )

        all_prompts = service.get_sample_prompts()
        self.assertGreaterEqual(len(all_prompts), 4)

        ra_prompts = service.get_sample_prompts(SpeakingPracticeMode.READ_ALOUD)
        self.assertTrue(all(p["mode"] == SpeakingPracticeMode.READ_ALOUD.value for p in ra_prompts))

        topic_prompts = service.get_sample_prompts(SpeakingPracticeMode.TOPIC_SPEECH)
        self.assertTrue(all(p["mode"] == SpeakingPracticeMode.TOPIC_SPEECH.value for p in topic_prompts))

    def test_get_speaking_progress_summary(self):
        service = SpeakingService(
            speech_adapter=MockSpeechAdapter(default_transcript="She live in London"),
            llm_adapter=MockLLMAdapter(),
        )

        # Chưa có lượt nói nào
        empty_summary = service.get_speaking_progress_summary(user_id=99)
        self.assertEqual(empty_summary["total_sessions"], 0)

        # Thực hiện 1 lượt nói Read-Aloud
        service.evaluate_read_aloud(
            user_id=99,
            prompt_id="PR_001",
            sample_text="She has lived in London.",
            audio_bytes=b"valid_dummy_audio_bytes_123456",
        )

        summary = service.get_speaking_progress_summary(user_id=99)
        self.assertEqual(summary["total_sessions"], 1)
        self.assertGreater(summary["average_overall_score"], 0.0)
        self.assertIn("recommended_focus", summary)


if __name__ == "__main__":
    unittest.main()
