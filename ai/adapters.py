"""
LLM API Adapters Module
Áp dụng mẫu thiết kế Adapter Pattern và Factory Pattern để trừu tượng hóa
toàn bộ giao tiếp với các nhà cung cấp LLM API (Google Gemini, OpenAI, Mock).
"""

from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from typing import Optional

from config.settings import AIConfig, settings
from models.dto import LLMResponse
from utils.exceptions import (
    AIRateLimitError,
    AIServiceError,
    AIServiceUnavailableError,
)


class LLMApiAdapter(ABC):
    """
    Interface trừu tượng cho mọi bộ chuyển đổi LLM API trong hệ thống.
    Đảm bảo tính đa hình (Polymorphism) và trừu tượng hóa (Abstraction).
    """

    @abstractmethod
    def call_api_explain(self, prompt: str) -> LLMResponse:
        """
        Gửi prompt yêu cầu phân tích và giải thích lỗi sai của học sinh.
        """
        pass

    @abstractmethod
    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        """
        Gửi prompt yêu cầu tự động sinh bài tập trắc nghiệm mới theo chuẩn JSON.
        """
        pass


class MockLLMAdapter(LLMApiAdapter):
    """
    Bộ chuyển đổi giả lập (Mock LLM Adapter).
    Sử dụng cho kiểm thử tự động (Unit Test), chạy offline khi không có Internet,
    hoặc trình diễn demo mà không tiêu tốn hạn ngạch (quota) API.
    """

    def __init__(self, latency_ms: int = 150):
        self.latency_ms = latency_ms

    def call_api_explain(self, prompt: str) -> LLMResponse:
        time.sleep(self.latency_ms / 1000.0)

        mock_explanation = """### 🔍 Phân tích Lỗi sai từ Gia sư AI:

1. **Tại sao bạn chọn sai**:
   - Phương án bạn chọn chưa hòa hợp giữa chủ ngữ và động từ, hoặc chia sai thì của câu trong ngữ cảnh này.
   - Khi chủ ngữ là ngôi thứ ba số ít hoặc hành động đã xảy ra trong quá khứ, động từ cần được biến đổi theo quy tắc tương ứng thay vì giữ nguyên dạng nguyên thể.

2. **Tại sao đáp án đúng là chính xác**:
   - Dựa trên dấu hiệu nhận biết thời gian và cấu trúc câu, đáp án đúng tuân thủ chính xác công thức ngữ pháp của chủ đề.
   - Sự kết hợp giữa chủ ngữ và trợ động từ / dạng phân từ hoàn toàn chính xác theo chuẩn ngữ pháp tiếng Anh.

3. **💡 Mẹo ghi nhớ cốt lõi**:
   - Hãy luôn xác định 2 bước trước khi chọn đáp án: (1) **Xác định Chủ ngữ** (Số ít hay Số nhiều) và (2) **Tìm trạng từ chỉ thời gian** (Dấu hiệu nhận biết thì).
"""
        return LLMResponse(
            raw_text=mock_explanation,
            model_name="mock-llm-engine",
            latency_ms=self.latency_ms,
            success=True,
        )

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        time.sleep(self.latency_ms / 1000.0)

        # Trả về 5 câu hỏi mẫu chuẩn JSON Schema hợp lệ
        mock_questions = [
            {
                "content": "She usually ___ to the library on Saturday mornings.",
                "options": {
                    "A": "go",
                    "B": "goes",
                    "C": "went",
                    "D": "going"
                },
                "correct_option": "B",
                "difficulty": 1,
                "explanation": "Chủ ngữ 'She' là ngôi thứ ba số ít, diễn tả thói quen (có 'usually') nên động từ 'go' thêm '-es' thành 'goes'."
            },
            {
                "content": "They ___ not watch TV last night because they had to study.",
                "options": {
                    "A": "do",
                    "B": "does",
                    "C": "did",
                    "D": "are"
                },
                "correct_option": "C",
                "difficulty": 1,
                "explanation": "Có trạng từ 'last night' chỉ thời gian quá khứ, câu phủ định dùng trợ động từ 'did' + not + V(nguyên thể)."
            },
            {
                "content": "Look! The children ___ football in the school yard.",
                "options": {
                    "A": "play",
                    "B": "are playing",
                    "C": "is playing",
                    "D": "played"
                },
                "correct_option": "B",
                "difficulty": 2,
                "explanation": "Có dấu hiệu 'Look!' báo hiệu hành động đang diễn ra tại thời điểm nói. Chủ ngữ 'The children' là danh từ số nhiều nên dùng 'are playing'."
            },
            {
                "content": "English ___ all over the world by millions of people.",
                "options": {
                    "A": "is spoken",
                    "B": "spoke",
                    "C": "speaks",
                    "D": "is speaking"
                },
                "correct_option": "A",
                "difficulty": 2,
                "explanation": "Câu bị động ở thì hiện tại đơn với chủ ngữ chỉ vật 'English' (số ít): S + is + V3/V-ed (is spoken)."
            },
            {
                "content": "He has lived in this city ___ five years.",
                "options": {
                    "A": "since",
                    "B": "for",
                    "C": "in",
                    "D": "at"
                },
                "correct_option": "B",
                "difficulty": 2,
                "explanation": "Trong thì Hiện tại hoàn thành, dùng 'for' đi kèm với một khoảng thời gian ('five years')."
            }
        ]

        return LLMResponse(
            raw_text=json.dumps(mock_questions, ensure_ascii=False, indent=2),
            model_name="mock-llm-engine",
            latency_ms=self.latency_ms,
            success=True,
        )


class GeminiAdapter(LLMApiAdapter):
    """
    Bộ chuyển đổi kết nối chính thức với Google Gemini API (Model: gemini-2.5-flash).
    Tự động tương thích cả 2 chuẩn SDK: `google-genai` (chuẩn mới) và `google-generativeai`.
    """

    def __init__(self, config: Optional[AIConfig] = None):
        self.config: AIConfig = config or settings.ai
        self.api_key: str = self.config.gemini_api_key
        self.model_name: str = self.config.model_name or "gemini-2.5-flash"
        self.timeout_sec: int = self.config.timeout_sec
        self.max_retries: int = self.config.max_retries
        self.temperature: float = self.config.temperature

        # Kiểm tra API Key
        if not self.api_key:
            raise AIServiceUnavailableError(
                "Chưa cấu hình GEMINI_API_KEY trong file .env. Vui lòng cung cấp API key hoặc chuyển sang MOCK mode."
            )

        # Khởi tạo client kết nối (hỗ trợ SDK mới google.genai hoặc google.generativeai)
        self._client = self._init_gemini_client()

    def _init_gemini_client(self):
        """Khởi tạo client từ thư viện khả dụng"""
        try:
            # Thử thư viện thế hệ mới chính thức: google-genai
            from google import genai
            return genai.Client(api_key=self.api_key)
        except ImportError:
            pass

        try:
            # Thử thư viện google-generativeai (legacy)
            import google.generativeai as genai_legacy
            genai_legacy.configure(api_key=self.api_key)
            return genai_legacy.GenerativeModel(self.model_name)
        except ImportError:
            raise AIServiceUnavailableError(
                "Chưa cài đặt thư viện Google GenAI. Hãy chạy lệnh: pip install google-genai (hoặc google-generativeai)"
            )

    def _execute_with_retry(self, call_fn) -> str:
        """Hàm bọc cơ chế retry tự động với Exponential Backoff khi gặp sự cố mạng"""
        last_exception: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                return call_fn()
            except Exception as exc:
                last_exception = exc
                err_str = str(exc).lower()

                # Bắt lỗi Rate Limit HTTP 429
                if "429" in err_str or "quota" in err_str or "rate limit" in err_str:
                    if attempt < self.max_retries:
                        time.sleep(2.0 * (attempt + 1))
                        continue
                    raise AIRateLimitError(
                        f"Đã vượt quá hạn ngạch (Rate Limit 429) của Gemini API: {str(exc)}"
                    ) from exc

                # Lỗi mạng / timeout tạm thời
                if attempt < self.max_retries:
                    time.sleep(1.0 * (attempt + 1))
                    continue

        raise AIServiceUnavailableError(
            f"Không thể kết nối tới Google Gemini API sau {self.max_retries + 1} lần thử: {str(last_exception)}"
        ) from last_exception

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()

        def _call() -> str:
            # Nếu là client của google-genai mới
            if hasattr(self._client, "models"):
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                )
                return response.text
            # Nếu là client của google.generativeai
            response = self._client.generate_content(prompt)
            return response.text

        try:
            text_response = self._execute_with_retry(_call)
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=text_response,
                model_name=self.model_name,
                latency_ms=latency,
                success=True,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi không xác định khi gọi Gemini Explain: {str(exc)}") from exc

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()

        def _call() -> str:
            if hasattr(self._client, "models"):
                # google-genai SDK mới hỗ trợ config mime-type
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json", "temperature": self.temperature},
                )
                return response.text

            # google-generativeai SDK legacy
            generation_config = {"response_mime_type": "application/json", "temperature": self.temperature}
            response = self._client.generate_content(prompt, generation_config=generation_config)
            return response.text

        try:
            text_response = self._execute_with_retry(_call)
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=text_response,
                model_name=self.model_name,
                latency_ms=latency,
                success=True,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi không xác định khi gọi Gemini Generate Quiz: {str(exc)}") from exc


class OpenAIAdapter(LLMApiAdapter):
    """
    Bộ chuyển đổi tùy chọn kết nối với OpenAI API (Model: gpt-4o-mini).
    """

    def __init__(self, config: Optional[AIConfig] = None):
        self.config: AIConfig = config or settings.ai
        self.api_key: str = self.config.openai_api_key
        self.model_name: str = self.config.model_name or "gpt-4o-mini"
        self.timeout_sec: int = self.config.timeout_sec
        self.max_retries: int = self.config.max_retries
        self.temperature: float = self.config.temperature

        if not self.api_key:
            raise AIServiceUnavailableError("Chưa cấu hình OPENAI_API_KEY trong file .env.")

        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.api_key, timeout=self.timeout_sec)
        except ImportError:
            raise AIServiceUnavailableError("Chưa cài đặt thư viện openai. Hãy chạy: pip install openai")

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are an expert English tutor."},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
            )
            raw_text = response.choices[0].message.content or ""
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=raw_text,
                model_name=self.model_name,
                latency_ms=latency,
                success=True,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi kết nối tới OpenAI API: {str(exc)}") from exc

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a professional test creator. Always respond in valid JSON format."},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"},
            )
            raw_text = response.choices[0].message.content or ""
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=raw_text,
                model_name=self.model_name,
                latency_ms=latency,
                success=True,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi kết nối OpenAI Generate Quiz: {str(exc)}") from exc


def get_llm_adapter(config: Optional[AIConfig] = None) -> LLMApiAdapter:
    """
    Factory Function: Khởi tạo và trả về Adapter phù hợp dựa trên cấu hình hệ thống.
    Áp dụng Factory Pattern (REQ-11).
    """
    cfg = config or settings.ai
    provider = cfg.provider.lower().strip()

    # 1. Chế độ Mock rõ ràng hoặc khi chưa có API Key
    if provider == "mock" or cfg.is_mock:
        return MockLLMAdapter()

    # 2. Nhà cung cấp Gemini
    if provider == "gemini":
        try:
            return GeminiAdapter(cfg)
        except AIServiceError:
            # Nếu khởi tạo Gemini thất bại do thiếu thư viện/key, tự động fallback sang Mock
            return MockLLMAdapter()

    # 3. Nhà cung cấp OpenAI
    if provider == "openai":
        try:
            return OpenAIAdapter(cfg)
        except AIServiceError:
            return MockLLMAdapter()

    # Mặc định an toàn: trả về Mock Adapter
    return MockLLMAdapter()

