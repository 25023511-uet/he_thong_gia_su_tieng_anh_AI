"""
Unit tests for Speech Adapter Module (Module II - Speaking Coach)
Kiểm thử offline cho SpeechAdapterInterface, MockSpeechAdapter, OpenAIWhisperAdapter, và SpeechAdapterFactory.
Hỗ trợ chạy trực tiếp qua `unittest` chuẩn của Python và `pytest`.
"""

import os
import unittest
from unittest.mock import MagicMock, patch

from ai.adapters import (
    MockSpeechAdapter,
    OpenAIWhisperAdapter,
    SpeechAdapterFactory,
    SpeechAdapterInterface,
    get_speech_adapter,
)
from models.dto import SpeechTranscriptionResult


class TestMockSpeechAdapter(unittest.TestCase):
    """Kiểm thử hoạt động của MockSpeechAdapter khi offline."""

    def test_mock_transcribe_success(self):
        adapter = MockSpeechAdapter(default_transcript="Hello world")
        dummy_audio = b"RIFF" + b"\x00" * 100

        result = adapter.transcribe(dummy_audio, filename="test.wav")

        self.assertIsInstance(result, SpeechTranscriptionResult)
        self.assertTrue(result.is_success)
        self.assertEqual(result.transcript, "Hello world")
        self.assertEqual(result.language, "en")
        self.assertGreater(result.latency_ms, 0)
        self.assertIsNone(result.error_message)

    def test_mock_transcribe_set_transcript(self):
        adapter = MockSpeechAdapter()
        adapter.set_mock_transcript("She has lived in London for five years")

        result = adapter.transcribe(b"dummy_audio_bytes_1234567890")

        self.assertTrue(result.is_success)
        self.assertEqual(result.transcript, "She has lived in London for five years")

    def test_mock_transcribe_empty_audio_fails(self):
        adapter = MockSpeechAdapter()

        # Dữ liệu âm thanh rỗng
        result_empty = adapter.transcribe(b"")
        self.assertFalse(result_empty.is_success)
        self.assertIn("rỗng", result_empty.error_message)

        # Dữ liệu quá ngắn (< 10 bytes)
        result_short = adapter.transcribe(b"123")
        self.assertFalse(result_short.is_success)


class TestSpeechAdapterFactory(unittest.TestCase):
    """Kiểm thử cơ chế Factory tạo adapter."""

    def setUp(self):
        self.original_provider = os.environ.get("SPEECH_PROVIDER")
        self.original_key = os.environ.get("OPENAI_API_KEY")

    def tearDown(self):
        if self.original_provider is not None:
            os.environ["SPEECH_PROVIDER"] = self.original_provider
        else:
            os.environ.pop("SPEECH_PROVIDER", None)

        if self.original_key is not None:
            os.environ["OPENAI_API_KEY"] = self.original_key
        else:
            os.environ.pop("OPENAI_API_KEY", None)

    def test_factory_returns_mock_by_default(self):
        os.environ.pop("SPEECH_PROVIDER", None)
        os.environ.pop("OPENAI_API_KEY", None)

        adapter = SpeechAdapterFactory.get_adapter()
        self.assertIsInstance(adapter, MockSpeechAdapter)

    def test_factory_explicit_mock(self):
        adapter = SpeechAdapterFactory.get_adapter(provider="MOCK")
        self.assertIsInstance(adapter, MockSpeechAdapter)

    def test_factory_whisper_fallback_without_key(self):
        os.environ["SPEECH_PROVIDER"] = "OPENAI_WHISPER"
        os.environ.pop("OPENAI_API_KEY", None)

        # Không có key -> tự động fallback sang MockSpeechAdapter
        adapter = SpeechAdapterFactory.get_adapter()
        self.assertIsInstance(adapter, MockSpeechAdapter)

    def test_factory_whisper_with_key(self):
        os.environ["SPEECH_PROVIDER"] = "OPENAI_WHISPER"
        os.environ["OPENAI_API_KEY"] = "sk-mock-key-for-test-123"

        adapter = SpeechAdapterFactory.get_adapter()
        self.assertIsInstance(adapter, OpenAIWhisperAdapter)
        self.assertEqual(adapter.api_key, "sk-mock-key-for-test-123")


class TestOpenAIWhisperAdapter(unittest.TestCase):
    """Kiểm thử OpenAIWhisperAdapter với mock API."""

    def test_whisper_empty_audio_fails(self):
        adapter = OpenAIWhisperAdapter(api_key="sk-test")
        result = adapter.transcribe(b"")
        self.assertFalse(result.is_success)
        self.assertIn("rỗng", result.error_message)

    def test_whisper_missing_key_fails(self):
        adapter = OpenAIWhisperAdapter(api_key="")
        result = adapter.transcribe(b"dummy_long_audio_bytes_data_123456789")
        self.assertFalse(result.is_success)
        self.assertIn("Thiếu OPENAI_API_KEY", result.error_message)

    def test_whisper_transcribe_mocked_success(self):
        mock_openai_module = MagicMock()
<<<<<<< HEAD
        mock_openai_class = MagicMock()
=======
>>>>>>> TPhuc
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "She has lived in London for five years"
        mock_client.audio.transcriptions.create.return_value = mock_response
<<<<<<< HEAD
        mock_openai_class.return_value = mock_client
        mock_openai_module.OpenAI = mock_openai_class
=======
        mock_openai_module.OpenAI.return_value = mock_client
>>>>>>> TPhuc

        with patch.dict("sys.modules", {"openai": mock_openai_module}):
            adapter = OpenAIWhisperAdapter(api_key="sk-test-valid")
            dummy_audio = b"dummy_audio_bytes_data_123456789"
            result = adapter.transcribe(dummy_audio, filename="recording.wav")

            self.assertTrue(result.is_success)
            self.assertEqual(result.transcript, "She has lived in London for five years")
            mock_client.audio.transcriptions.create.assert_called_once()


if __name__ == "__main__":
    unittest.main()
