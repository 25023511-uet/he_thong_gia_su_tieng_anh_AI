"""
LLM API Adapters Module
Áp dụng mẫu thiết kế Adapter Pattern và Factory Pattern để trừu tượng hóa
toàn bộ giao tiếp với các nhà cung cấp LLM API (Google Gemini, OpenAI, Mock).
"""

from __future__ import annotations

import os
import io
import json
import random
import time
import uuid
try:
    import requests
except ImportError:
    requests = None
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from config.settings import AIConfig, settings
from models.dto import ChatResponseDTO, LLMResponse, SpeechTranscriptionResult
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

    def call_api_chat(self, query: str, conversation_id: str = "", user_id: str = "student_01") -> ChatResponseDTO:
        conv_id = conversation_id or f"mock-conv-{int(time.time())}"
        answer = (
            f"Chào bạn ({user_id})! Gia sư AI đã nhận được câu hỏi: '{query}'.\n\n"
            f"Để làm chủ điểm ngữ pháp này, bạn hãy chú ý xác định chủ ngữ, thì động từ tương ứng "
            f"và kiểm tra kỹ các từ chỉ dấu hiệu thời gian trong câu nhé!"
        )
        return ChatResponseDTO(
            answer=answer,
            conversation_id=conv_id,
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
        self._chat_histories: Dict[str, List[Dict[str, str]]] = {}

    def _init_gemini_client(self):
        """Khởi tạo client từ thư viện khả dụng"""
        try:
            # Thử thư viện thế hệ mới chính thức: google-genai (dùng v1beta để hỗ trợ các model mới nhất)
            from google import genai
            return genai.Client(api_key=self.api_key, http_options={"api_version": "v1beta"})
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

    def _expand_explain_prompt(self, prompt: str) -> str:
        """Nếu prompt là chuỗi JSON 4 biến của Dify, tự động chuyển thành prompt chi tiết cho Gemini."""
        try:
            data = json.loads(prompt)
            if isinstance(data, dict) and "question_content" in data:
                return (
                    "Bạn là Gia sư Tiếng Anh AI chuyên nghiệp của hệ thống PrepAI.\n"
                    "Hãy phân tích lỗi sai của học sinh bằng tiếng Việt dễ hiểu.\n"
                    f"- Chủ đề ngữ pháp: {data.get('node_name', 'Ngữ pháp tiếng Anh')}\n"
                    f"- Câu hỏi: {data.get('question_content', '')}\n"
                    f"- Học sinh chọn sai: {data.get('wrong_answer', '')}\n"
                    f"- Đáp án đúng: {data.get('correct_answer', '')}\n\n"
                    "Trả về duy nhất 1 JSON object hợp lệ (không bọc markdown) với 3 trường:\n"
                    '{"error_type": "Tên loại lỗi ngữ pháp ngắn gọn", '
                    '"explanation": "Giải thích chi tiết vì sao lựa chọn của học sinh sai và vì sao đáp án đúng chính xác", '
                    '"advice": "Mẹo ghi nhớ nhanh hoặc công thức cốt lõi"}'
                )
        except (json.JSONDecodeError, TypeError):
            pass
        return prompt

    def _expand_quiz_prompt(self, prompt: str) -> str:
        """Nếu prompt là chuỗi JSON 4 biến của Dify, tự động chuyển thành prompt sinh đề JSON chuẩn cho Gemini."""
        try:
            data = json.loads(prompt)
            if isinstance(data, dict) and ("node_id" in data or "node_name" in data):
                node_id = data.get("node_id", "N1")
                node_name = data.get("node_name", "Ngữ pháp tiếng Anh")
                count = data.get("count", "5")
                weakness = data.get("weakness_score", "5.0")
                exclude_list = data.get("exclude_questions", [])

                themes = [
                    "Công nghệ & Đời sống hiện đại",
                    "Du lịch & Khám phá văn hóa",
                    "Thể thao & Sức khỏe",
                    "Môi trường & Thiên nhiên",
                    "Ẩm thực & Mua sắm",
                    "Học đường & Công việc văn phòng",
                    "Âm nhạc, Phim ảnh & Nghệ thuật",
                    "Khoa học & Vũ trụ",
                ]
                chosen_theme = random.choice(themes)
                seed_code = uuid.uuid4().hex[:6]

                exclude_block = ""
                if exclude_list:
                    joined = "\n".join(f"- {q}" for q in exclude_list)
                    exclude_block = (
                        "\nQUAN TRỌNG - TUYỆT ĐỐI KHÔNG ĐƯỢC lặp lại hoặc viết na ná các câu đã làm sau đây:\n"
                        f"{joined}\n"
                    )

                return (
                    f"Bạn là chuyên gia ra đề thi tiếng Anh.\n"
                    f"Hãy tạo đúng {count} câu hỏi trắc nghiệm tiếng Anh HOÀN TOÀN MỚI, sáng tạo, đa dạng ngữ cảnh "
                    f"(Ưu tiên chủ đề ngữ cảnh: '{chosen_theme}', Mã phiên ngẫu nhiên: {seed_code}) "
                    f"cho chuyên đề ngữ pháp: '{node_name}' (mã {node_id}), phù hợp với học sinh có điểm yếu {weakness}/10.0.\n"
                    f"{exclude_block}\n"
                    "BẮT BUỘC trả về duy nhất một mảng JSON (JSON array) gồm các object có đúng cấu trúc sau:\n"
                    '[\n'
                    '  {\n'
                    '    "content": "Nội dung câu hỏi điền từ hoặc chọn đáp án...",\n'
                    '    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},\n'
                    '    "correct_option": "A",\n'
                    '    "difficulty": 1,\n'
                    '    "explanation": "Giải thích ngắn gọn bằng tiếng Việt vì sao đáp án này đúng"\n'
                    '  }\n'
                    ']\n'
                    "Lưu ý: correct_option chỉ được là 'A', 'B', 'C' hoặc 'D'; difficulty là số nguyên 1, 2 hoặc 3."
                )
        except (json.JSONDecodeError, TypeError):
            pass
        return prompt

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        final_prompt = self._expand_explain_prompt(prompt)

        def _call() -> str:
            # Nếu là client của google-genai mới
            if hasattr(self._client, "models"):
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=final_prompt,
                )
                return response.text
            # Nếu là client của google.generativeai
            response = self._client.generate_content(final_prompt)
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
        final_prompt = self._expand_quiz_prompt(prompt)
        quiz_temp = max(float(self.temperature or 0.4), 0.85)

        def _call() -> str:
            if hasattr(self._client, "models"):
                # google-genai SDK mới hỗ trợ config mime-type
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=final_prompt,
                    config={"response_mime_type": "application/json", "temperature": quiz_temp},
                )
                return response.text

            # google-generativeai SDK legacy
            generation_config = {"response_mime_type": "application/json", "temperature": quiz_temp}
            response = self._client.generate_content(final_prompt, generation_config=generation_config)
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

    def call_api_chat(
        self,
        query: str = "",
        conversation_id: str = "",
        user_id: str = "student_01",
        **kwargs,
    ) -> ChatResponseDTO:
        """
        Trò chuyện hỏi đáp 1-1 đa lượt với Google Gemini API.
        Tự động lưu và nối tiếp lịch sử hội thoại theo conversation_id.
        """
        start_time = time.perf_counter()
        actual_query = (query or kwargs.get("user_message") or "").strip()
        conv_id = conversation_id or f"gemini-conv-{uuid.uuid4().hex[:12]}"

        history = self._chat_histories.setdefault(conv_id, [])
        history_text = ""
        if history:
            recent = history[-8:]  # Giữ 4 cặp hội thoại gần nhất để tiết kiệm token
            history_lines = [f"{'Học sinh' if m['role'] == 'user' else 'Gia sư'}: {m['text']}" for m in recent]
            history_text = "Lịch sử trò chuyện gần đây:\n" + "\n".join(history_lines) + "\n\n"

        full_prompt = (
            "Bạn là Gia sư Tiếng Anh AI (PrepAI English) thân thiện, tận tâm và giàu kinh nghiệm sư phạm.\n"
            "Hãy trả lời câu hỏi của học sinh bằng tiếng Việt rõ ràng, dễ hiểu, kèm ví dụ minh họa và công thức ngắn gọn nếu có.\n\n"
            f"{history_text}"
            f"Câu hỏi hiện tại của học sinh ({user_id}): {actual_query}"
        )

        def _call() -> str:
            if hasattr(self._client, "models"):
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=full_prompt,
                    config={"temperature": self.temperature},
                )
                return response.text
            response = self._client.generate_content(full_prompt)
            return response.text

        try:
            reply_text = self._execute_with_retry(_call) or ""
            history.append({"role": "user", "text": actual_query})
            history.append({"role": "model", "text": reply_text})
            latency = int((time.perf_counter() - start_time) * 1000)

            return ChatResponseDTO(
                answer=reply_text.strip(),
                conversation_id=conv_id,
                latency_ms=latency,
                success=True,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi API Gemini Chat: {str(exc)}") from exc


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
        self.base_url = os.getenv('DIFY_API_URL', 'https://api.dify.ai/v1').rstrip('/')
        self.api_key = os.getenv('DIFY_API_KEY', '')
        self.timeout_sec = 30

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()

        if requests is None:
            raise AIServiceUnavailableError("Thư viện 'requests' chưa được cài đặt. Hãy chạy: pip install requests")

        # 1. Bóc tách chuỗi JSON prompt từ PromptBuilder
        try:
            inputs = json.loads(prompt)
        except json.JSONDecodeError:
            inputs = {"query": prompt}

        # 2. Lấy API Key ĐỘC LẬP của app Error Explainer (hỗ trợ cả DIFY_EXPLAIN_ERROR_API_KEY, DIFY_EXPLAIN_API_KEY và DIFY_API_KEY)
        api_key = os.getenv("DIFY_EXPLAIN_ERROR_API_KEY") or os.getenv("DIFY_EXPLAIN_API_KEY") or self.api_key
        if not api_key:
            raise AIServiceUnavailableError("Chưa cấu hình DIFY_EXPLAIN_ERROR_API_KEY hoặc DIFY_API_KEY trong file .env.")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        # 3. Payload chuẩn của Dify Text Generator (inputs chứa 4 biến của ta)
        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": "system_user",
        }

        # 4. Gửi Request và xử lý kết quả
        try:
            url = os.getenv("DIFY_EXPLAIN_API_URL") or f"{self.base_url}/completion-messages"
            response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
            if response.status_code != 200:
                print(f"[DEBUG DIFY EXPLAIN ERROR]: {response.text}")
            response.raise_for_status()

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

        if requests is None:
            raise AIServiceUnavailableError("Thư viện 'requests' chưa được cài đặt. Hãy chạy: pip install requests")

        try:
            inputs = json.loads(prompt)
        except json.JSONDecodeError:
            raise AIServiceError("Prompt truyền vào không phải là JSON hợp lệ.")

        # Lấy API Key ĐỘC LẬP của app GenTest (hỗ trợ cả DIFY_GEN_TEST_API_KEY và DIFY_API_KEY)
        api_key = os.getenv("DIFY_GEN_TEST_API_KEY") or self.api_key
        if not api_key:
            raise AIServiceUnavailableError("Chưa cấu hình DIFY_GEN_TEST_API_KEY hoặc DIFY_API_KEY trong file .env.")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": "system_user",
        }

        try:
            url = os.getenv("DIFY_QUIZ_API_URL") or f"{self.base_url}/completion-messages"
            response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)
            if response.status_code != 200:
                print(f"[DEBUG DIFY QUIZ ERROR]: {response.text}")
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
def get_llm_adapter(config: Optional['AIConfig'] = None) -> LLMApiAdapter:
    # Lấy provider từ .env luôn cho đồng bộ (kiểm tra cả AI_PROVIDER và LLM_PROVIDER)
    provider = (os.getenv('AI_PROVIDER') or os.getenv('LLM_PROVIDER') or 'mock').lower().strip()

    if provider == "mock":
        return MockLLMAdapter()
    if provider == "gemini":
        return GeminiAdapter(config)
    if provider == "openai":
        return OpenAIAdapter(config)
    if provider == "dify":
        return DifyAdapter(config)

    return MockLLMAdapter()


# ==============================================================================
# SPEECH-TO-TEXT (STT) ADAPTERS (Module 2 - Speaking Coach)
# ==============================================================================


class SpeechAdapterInterface(ABC):
    """
    Interface trừu tượng cho mọi bộ chuyển đổi Speech-to-Text (STT) trong hệ thống.
    Cho phép thay đổi nhà cung cấp STT mà không ảnh hưởng tới tầng Service.
    """

    @abstractmethod
    def transcribe(self, audio_bytes: bytes, filename: str = "recording.wav") -> SpeechTranscriptionResult:
        """
        Nhận mảng byte âm thanh thô và gỡ băng thành văn bản tiếng Anh.

        Args:
            audio_bytes: Dữ liệu âm thanh thô dạng nhị phân (WAV, MP3, WebM, M4A).
            filename: Tên tệp âm thanh giả định kèm phần mở rộng.

        Returns:
            SpeechTranscriptionResult chứa văn bản gỡ băng, độ trễ và trạng thái.
        """
        pass


class OpenAIWhisperAdapter(SpeechAdapterInterface):
    """
    Triển khai Speech-to-Text sử dụng OpenAI Whisper Cloud API (`whisper-1`).
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "whisper-1", timeout_sec: int = 30):
        if api_key is not None:
            self.api_key = api_key.strip()
        else:
            self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.model = model or os.getenv("WHISPER_MODEL", "whisper-1")
        self.timeout_sec = timeout_sec

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.wav") -> SpeechTranscriptionResult:
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Dữ liệu âm thanh rỗng hoặc quá ngắn.",
                latency_ms=0,
            )

        if not self.api_key:
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Thiếu OPENAI_API_KEY trong cấu hình hệ thống.",
                latency_ms=0,
            )

        start_time = time.time()
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key, timeout=self.timeout_sec)

            # Đóng gói audio bytes vào in-memory file object có tên
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = filename

            response = client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                language="en",
            )
            latency_ms = int((time.time() - start_time) * 1000)
            transcript_text = getattr(response, "text", "") or ""

            return SpeechTranscriptionResult(
                transcript=transcript_text.strip(),
                language="en",
                duration_seconds=0.0,
                latency_ms=latency_ms,
                is_success=True,
                error_message=None,
            )
        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message=f"Lỗi gọi OpenAI Whisper API: {str(e)}",
                latency_ms=latency_ms,
            )


class MockSpeechAdapter(SpeechAdapterInterface):
    """
    Adapter giả lập phục vụ kiểm thử tự động offline (CI/CD) và chạy không cần micro/API key.
    """

    def __init__(self, default_transcript: str = "She has lived in London for five years"):
        self.default_transcript = default_transcript

    def set_mock_transcript(self, transcript: str) -> None:
        """Thiết lập văn bản gỡ băng mong đợi cho lượt test tiếp theo."""
        self.default_transcript = transcript

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.wav") -> SpeechTranscriptionResult:
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Dữ liệu âm thanh rỗng hoặc không hợp lệ.",
                latency_ms=5,
            )

        return SpeechTranscriptionResult(
            transcript=self.default_transcript,
            language="en",
            duration_seconds=3.5,
            latency_ms=45,
            is_success=True,
            error_message=None,
        )


class SpeechAdapterFactory:
    """
    Factory khởi tạo bộ chuyển đổi giọng nói phù hợp dựa trên cấu hình môi trường (.env).
    """

    @staticmethod
    def get_adapter(provider: Optional[str] = None) -> SpeechAdapterInterface:
        resolved_provider = (provider or os.getenv("SPEECH_PROVIDER", "MOCK")).strip().upper()

        if resolved_provider in ("OPENAI_WHISPER", "WHISPER"):
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            if api_key:
                return OpenAIWhisperAdapter(api_key=api_key)
            # Fallback an toàn nếu chưa cấu hình API key
            return MockSpeechAdapter()

        return MockSpeechAdapter()


def get_speech_adapter(provider: Optional[str] = None) -> SpeechAdapterInterface:
    """Hàm tiện ích tương tự get_llm_adapter() để lấy SpeechAdapter."""
    return SpeechAdapterFactory.get_adapter(provider)
