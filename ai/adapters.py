"""
LLM API Adapters Module
Áp dụng mẫu thiết kế Adapter Pattern và Factory Pattern để trừu tượng hóa
toàn bộ giao tiếp với các nhà cung cấp LLM API (Google Gemini, OpenAI, Mock).
"""

from __future__ import annotations

import os
import json
import time
try:
    import requests
except ImportError:
    requests = None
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

    def call_api_chat(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> LLMResponse:
        """
        Gửi tin nhắn hội thoại tự do tới AI Chatbot (multi-turn).
        Mặc định raise NotImplementedError — chỉ DifyAdapter cài đặt đầy đủ.
        Các adapter khác (Gemini, OpenAI) có thể override nếu cần.

        Args:
            user_message: Nội dung tin nhắn của học sinh.
            conversation_id: ID phiên hội thoại Dify (None = bắt đầu hội thoại mới).
            system_prompt: System prompt tùy chỉnh ngữ cảnh cho chatbot.

        Returns:
            LLMResponse với raw_text là phản hồi văn bản và
            error_message chứa conversation_id Dify (nếu có) để tiếp tục hội thoại.
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} chưa hỗ trợ call_api_chat(). "
            "Vui lòng dùng DifyAdapter hoặc GeminiAdapter."
        )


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

    def call_api_chat(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> LLMResponse:
        time.sleep(self.latency_ms / 1000.0)
        mock_reply = (
            "Xin chào! Tôi là Gia sư AI (chế độ Mock). "
            f"Bạn hỏi: \"{user_message}\"\n\n"
            "Đây là phản hồi mẫu dùng cho kiểm thử offline. "
            "Hãy cấu hình `AI_PROVIDER=dify` và `DIFY_CHATBOT_API_KEY` để dùng chatbot thực tế."
        )
        return LLMResponse(
            raw_text=mock_reply,
            model_name="mock-chatbot",
            latency_ms=self.latency_ms,
            success=True,
            # Dùng error_message để truyền conversation_id Dify (tái sử dụng field có sẵn)
            error_message=conversation_id or "mock-conv-001",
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

class DifyAdapter(LLMApiAdapter):
    def __init__(self, config: Optional['AIConfig'] = None):
        # Thiết lập Base URL gốc và thời gian chờ
        self.base_url = os.getenv('DIFY_API_URL', 'https://api.dify.ai/v1')
        self.timeout_sec = 60

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        
        # 1. Bóc tách chuỗi JSON prompt từ PromptBuilder
        try:
            inputs = json.loads(prompt)
        except json.JSONDecodeError:
            raise AIServiceError("Prompt truyền vào không phải là JSON hợp lệ.")

        # 2. Lấy API Key ĐỘC LẬP của app Error Explainer
        api_key = os.getenv("DIFY_EXPLAIN_ERROR_API_KEY")
        if not api_key:
            raise AIServiceUnavailableError("Chưa cấu hình DIFY_EXPLAIN_ERROR_API_KEY trong file .env.")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # 3. Payload chuẩn của Dify Text Generator (inputs chứa 4 biến của ta)
        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": "system_user"
        }

        # 4. Gửi Request và xử lý kết quả
        try:
            url = f"{self.base_url}/completion-messages" 
            response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
            
            if response.status_code != 200:
                print(f"[DEBUG DIFY ERROR EXPLAIN]: {response.text}")
            response.raise_for_status()
            
            # Lấy chuỗi JSON phân tích lỗi mà AI trả về nằm trong key "answer"
            raw_text = response.json().get("answer", "")
            latency = int((time.perf_counter() - start_time) * 1000)
            
            return LLMResponse(
                raw_text=raw_text,
                model_name="dify-error-explainer",
                latency_ms=latency,
                success=True,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi API Dify Error Explainer: {str(exc)}") from exc

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        
        try:
            inputs = json.loads(prompt)
        except json.JSONDecodeError:
            raise AIServiceError("Prompt truyền vào không phải là JSON hợp lệ.")

        # Lấy API Key ĐỘC LẬP của app GenTest
        api_key = os.getenv("DIFY_GEN_TEST_API_KEY")
        if not api_key:
            raise AIServiceUnavailableError("Chưa cấu hình DIFY_GEN_TEST_API_KEY trong file .env.")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": "system_user"
        }

        try:
            url = f"{self.base_url}/completion-messages" 
            response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
            if response.status_code != 200:
                print(f"[DEBUG DIFY ERROR QUIZ]: {response.text}")
            response.raise_for_status()
            
            raw_text = response.json().get("answer", "")
            latency = int((time.perf_counter() - start_time) * 1000)
            
            return LLMResponse(
                raw_text=raw_text,
                model_name="dify-quiz-generator",
                latency_ms=latency,
                success=True,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi API Dify Quiz Generator: {str(exc)}") from exc

    def call_api_chat(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> LLMResponse:
        """
        Gọi Dify Chatbot API (endpoint /chat-messages) để hội thoại đa lượt.

        Args:
            user_message: Câu hỏi / tin nhắn của học sinh.
            conversation_id: ID phiên hội thoại Dify — None để bắt đầu hội thoại mới,
                             truyền giá trị cũ để tiếp tục cùng ngữ cảnh (multi-turn).
            system_prompt: Không dùng trực tiếp với Dify (system prompt cấu hình trên Dify UI),
                           truyền vào chỉ để tương thích interface.

        Returns:
            LLMResponse(
                raw_text   = nội dung phản hồi của AI,
                model_name = "dify-chatbot",
                latency_ms = thời gian phản hồi (ms),
                success    = True/False,
                error_message = conversation_id Dify mới (để tái sử dụng cho lượt hội thoại tiếp theo)
            )
        """
        start_time = time.perf_counter()

        api_key = os.getenv("DIFY_CHATBOT_API_KEY")
        if not api_key:
            raise AIServiceUnavailableError(
                "Chưa cấu hình DIFY_CHATBOT_API_KEY trong file .env."
            )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        # Payload chuẩn của Dify Chatbot (blocking mode)
        payload: dict = {
            "inputs": {},                   # Dify Chatbot không dùng inputs như Text Generator
            "query": user_message,          # Nội dung tin nhắn của người dùng
            "response_mode": "blocking",    # Đợi phản hồi đầy đủ trước khi trả về
            "user": "student_user",         # Định danh người dùng (không nhạy cảm)
        }

        # Nếu có conversation_id → tiếp tục hội thoại cũ (multi-turn)
        if conversation_id:
            payload["conversation_id"] = conversation_id

        # Cơ chế tự động thử lại (Retry) khi model Gemini trên Dify bị nghẽn tải tạm thời (high demand / rate limit)
        max_retries = 3
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                url = f"{self.base_url}/chat-messages"
                response = requests.post(
                    url, json=payload, headers=headers, timeout=self.timeout_sec
                )

                if response.status_code != 200:
                    err_body = response.text
                    print(f"[DEBUG DIFY CHATBOT ERROR] (Lần thử {attempt + 1}/{max_retries + 1}): {err_body}")
                    # Nếu Dify báo model đang bị high demand hoặc rate limit, thử lại sau 3s-6s
                    if "high demand" in err_body.lower() or "too many requests" in err_body.lower() or response.status_code == 429:
                        if attempt < max_retries:
                            sleep_sec = 3 * (attempt + 1)
                            print(f"[INFO] Model đang bận tạm thời, chờ {sleep_sec}s rồi thử lại...")
                            time.sleep(sleep_sec)
                            continue

                response.raise_for_status()

                resp_json = response.json()
                reply_text = resp_json.get("answer", "").strip()
                new_conv_id = resp_json.get("conversation_id", "")
                latency = int((time.perf_counter() - start_time) * 1000)

                return LLMResponse(
                    raw_text=reply_text,
                    model_name="dify-chatbot",
                    latency_ms=latency,
                    success=True,
                    error_message=new_conv_id,
                )

            except Exception as exc:
                last_error = exc
                if attempt < max_retries and ("high demand" in str(exc).lower() or "503" in str(exc) or "429" in str(exc)):
                    time.sleep(3 * (attempt + 1))
                    continue
                break

        raise AIServiceUnavailableError(
            f"Lỗi gọi API Dify Chatbot: {str(last_error)}"
        ) from last_error
def get_llm_adapter(config: Optional['AIConfig'] = None) -> LLMApiAdapter:
    # Lấy provider từ .env luôn cho đồng bộ
    provider = os.getenv('AI_PROVIDER', 'mock').lower().strip()

    if provider == "mock":
        return MockLLMAdapter()
    if provider == "gemini":
        return GeminiAdapter(config)
    if provider == "openai":
        return OpenAIAdapter(config)
    if provider == "dify":
        return DifyAdapter(config)

    return MockLLMAdapter()