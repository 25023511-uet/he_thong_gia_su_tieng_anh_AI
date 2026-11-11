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
        mock_log_repo.save.assert_called_once()
        saved_log = mock_log_repo.save.call_args[0][0]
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


if __name__ == "__main__":
    unittest.main()
