"""
LLM API Adapters Module
Áp dụng mẫu thiết kế Adapter Pattern và Factory Pattern để trừu tượng hóa
toàn bộ giao tiếp với các nhà cung cấp LLM API (Google Gemini, OpenAI, Mock).
"""

from __future__ import annotations

import os
import io
import json
import logging
from pathlib import Path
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

logger = logging.getLogger("PrepAI.AIAdapters")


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

    @abstractmethod
    def call_api_chat(
        self,
        query: str = "",
        conversation_id: str = "",
        user_id: str = "student_01",
        user_message: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> ChatResponseDTO:
        """
        Gửi tin nhắn hội thoại 1-1 với Gia sư AI và nhận phản hồi đa lượt.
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
        query: str = "",
        conversation_id: str = "",
        user_id: str = "student_01",
        user_message: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> ChatResponseDTO:
        time.sleep(self.latency_ms / 1000.0)
        msg = (user_message or query or "").strip()
        conv_id = conversation_id or f"mock-conv-{int(time.time())}"
        low = msg.lower()

        if "suggest" in low:
            answer = (
                "Chào bạn! Về cấu trúc với **suggest** trong tiếng Anh:\n\n"
                "1. **`suggest + V-ing`**: Dùng khi bạn đề xuất một hành động chung chung mà bản thân có thể cùng tham gia.\n"
                "   - *Ví dụ:* He suggested having dinner at an Italian restaurant.\n\n"
                "2. **`suggest (that) + S + (should) + V-bare`**: Cấu trúc giả định thức (Subjunctive), dùng khi đề xuất ai đó nên làm gì. Động từ ở mệnh đề sau luôn ở dạng nguyên thể không chia!\n"
                "   - *Ví dụ 1:* I suggest that she **take** a rest before continuing.\n"
                "   - *Ví dụ 2:* The teacher suggested that they **study** more vocabulary every day."
            )
        elif "since" in low or "for" in low:
            answer = (
                "Chào bạn! Phân biệt **Since** và **For** trong thì Hiện tại hoàn thành:\n\n"
                "- **`Since` + Mốc thời gian cụ thể** (bắt đầu từ thời điểm nào trong quá khứ):\n"
                "  *Ví dụ:* since 2018, since yesterday, since last Monday.\n"
                "- **`For` + Khoảng thời gian** (kéo dài trong bao lâu):\n"
                "  *Ví dụ:* for 3 years, for two months, for a long time."
            )
        elif "bị động" in low or "passive" in low:
            answer = (
                "Chào bạn! Quy tắc cốt lõi của câu **Bị động (Passive Voice)**:\n\n"
                "- **Công thức tổng quát:** `S + be + V3/V-ed (+ by O)`\n"
                "- Động từ 'to be' được chia theo đúng thì của câu chủ động ban đầu và hòa hợp với chủ ngữ mới.\n"
                "  *Ví dụ:* English is spoken all over the world by millions of people."
            )
        elif "quá khứ" in low or "past" in low:
            answer = (
                "Chào bạn! Về thì **Quá khứ đơn (Past Simple)**:\n\n"
                "- **Công thức:** `S + V2/V-ed` (Khẳng định) | `S + didn't + V-inf` (Phủ định) | `Did + S + V-inf?` (Nghi vấn)\n"
                "- **Dấu hiệu nhận biết:** *yesterday, last night/week/month, ago, in + năm quá khứ*.\n"
                "- Dùng để diễn tả một hành động đã xảy ra và chấm dứt hoàn toàn trong quá khứ."
            )
        else:
            answer = (
                f"Chào bạn ({user_id})! Gia sư AI đã nhận được câu hỏi: '{msg}'.\n\n"
                "Trong ngữ pháp tiếng Anh, bạn hãy chú ý 3 bước cốt lõi:\n"
                "1. **Xác định chủ ngữ**: Số ít hay số nhiều để hòa hợp với động từ.\n"
                "2. **Tìm trạng từ chỉ thời gian**: Nhận diện thì chính xác qua các dấu hiệu (keywords).\n"
                "3. **Kiểm tra ngoại lệ**: Bảng động từ bất quy tắc hoặc các cấu trúc đặc biệt."
            )

        return ChatResponseDTO(
            answer=answer,
            conversation_id=conv_id,
            latency_ms=self.latency_ms,
            model_name="mock-chatbot",
            success=True,
            error_message=conv_id,
        )

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        time.sleep(self.latency_ms / 1000.0)

        # Nhận diện node_id từ prompt
        target_node = "N1"
        try:
            p_data = json.loads(prompt)
            target_node = str(p_data.get("node_id", "N1")).strip().upper()
        except Exception:
            import re
            match = re.search(r"N[1-8]", prompt, re.IGNORECASE)
            if match:
                target_node = match.group(0).upper()

        # Ngân hàng đề Mock thông minh phân bổ theo đúng chuyên đề N1..N8
        node_bank = {
            "N1": [
                {
                    "content": "She ___ a very dedicated English teacher at our school.",
                    "options": {"A": "is", "B": "are", "C": "am", "D": "be"},
                    "correct_option": "A",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ số ít 'She' đi với động từ to be 'is' ở hiện tại."
                },
                {
                    "content": "They ___ at home yesterday evening watching movies.",
                    "options": {"A": "was", "B": "were", "C": "are", "D": "been"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Dấu hiệu 'yesterday evening' chỉ quá khứ, chủ ngữ số nhiều 'They' đi với 'were'."
                },
                {
                    "content": "I ___ ready for the speaking test now.",
                    "options": {"A": "am", "B": "is", "C": "are", "D": "be"},
                    "correct_option": "A",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ ngôi thứ nhất 'I' đi với 'am' ở thì hiện tại."
                },
                {
                    "content": "The weather ___ unusually cold last weekend.",
                    "options": {"A": "is", "B": "was", "C": "were", "D": "been"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Chủ ngữ không đếm được 'The weather' đi với 'was' trong quá khứ."
                },
                {
                    "content": "We ___ proud of your continuous learning progress.",
                    "options": {"A": "is", "B": "are", "C": "am", "D": "was"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ số nhiều 'We' đi với 'are' ở hiện tại."
                }
            ],
            "N2": [
                {
                    "content": "She ___ not like spicy food at all.",
                    "options": {"A": "do", "B": "does", "C": "did", "D": "is"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Thì hiện tại đơn, chủ ngữ ngôi thứ ba số ít 'She' dùng trợ động từ 'does'."
                },
                {
                    "content": "___ you finish your homework yesterday afternoon?",
                    "options": {"A": "Do", "B": "Does", "C": "Did", "D": "Are"},
                    "correct_option": "C",
                    "difficulty": 1,
                    "explanation": "Dấu hiệu 'yesterday' câu hỏi quá khứ dùng trợ động từ 'Did'."
                },
                {
                    "content": "They ___ not have enough time to prepare for the test.",
                    "options": {"A": "do", "B": "does", "C": "did", "D": "is"},
                    "correct_option": "A",
                    "difficulty": 1,
                    "explanation": "Hiện tại đơn, chủ ngữ số nhiều 'They' dùng trợ động từ 'do'."
                },
                {
                    "content": "Where ___ your elder brother work right now?",
                    "options": {"A": "do", "B": "does", "C": "is", "D": "are"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Chủ ngữ ngôi thứ 3 số ít 'your elder brother' dùng trợ động từ 'does'."
                },
                {
                    "content": "What ___ you do during last summer holiday?",
                    "options": {"A": "do", "B": "does", "C": "did", "D": "done"},
                    "correct_option": "C",
                    "difficulty": 2,
                    "explanation": "Có 'last summer holiday', câu hỏi quá khứ đơn dùng trợ động từ 'did'."
                }
            ],
            "N3": [
                {
                    "content": "He has ___ this famous English novel three times.",
                    "options": {"A": "read", "B": "reads", "C": "reading", "D": "readed"},
                    "correct_option": "A",
                    "difficulty": 1,
                    "explanation": "Động từ 'read' có dạng quá khứ và phân từ 2 giữ nguyên cách viết (read - read - read)."
                },
                {
                    "content": "The window was ___ by the strong storm yesterday.",
                    "options": {"A": "break", "B": "broke", "C": "broken", "D": "breaking"},
                    "correct_option": "C",
                    "difficulty": 2,
                    "explanation": "Phân từ 2 (V3) của động từ bất quy tắc 'break' là 'broken'."
                },
                {
                    "content": "She has ___ in this peaceful town since she was born.",
                    "options": {"A": "live", "B": "lived", "C": "living", "D": "lives"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Dạng phân từ 2 của động từ có quy tắc 'live' thêm -d thành 'lived'."
                },
                {
                    "content": "Have you ever ___ to a native English speaker before?",
                    "options": {"A": "spoke", "B": "spoken", "C": "speak", "D": "speaking"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Sau 'Have you ever' dùng phân từ 2 (V3) của 'speak' là 'spoken'."
                },
                {
                    "content": "The important email had been ___ before he left the office.",
                    "options": {"A": "write", "B": "wrote", "C": "written", "D": "writing"},
                    "correct_option": "C",
                    "difficulty": 2,
                    "explanation": "Phân từ 2 (V3) của động từ 'write' là 'written'."
                }
            ],
            "N4": [
                {
                    "content": "She usually ___ to the library on Saturday mornings.",
                    "options": {"A": "go", "B": "goes", "C": "went", "D": "going"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ 'She' là ngôi thứ ba số ít, diễn tả thói quen (có 'usually') nên động từ 'go' thêm '-es' thành 'goes'."
                },
                {
                    "content": "Water ___ at 100 degrees Celsius under normal pressure.",
                    "options": {"A": "boil", "B": "boils", "C": "boiled", "D": "boiling"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Diễn tả chân lý, sự thật hiển nhiên dùng thì hiện tại đơn, danh từ không đếm được 'Water' thêm 's'."
                },
                {
                    "content": "The train to London ___ at 8:30 AM every morning.",
                    "options": {"A": "leave", "B": "leaves", "C": "left", "D": "leaving"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Thì hiện tại đơn diễn tả lịch trình tàu xe cố định, 'The train' là số ít nên dùng 'leaves'."
                },
                {
                    "content": "He never ___ coffee in the evening because it keeps him awake.",
                    "options": {"A": "drink", "B": "drinks", "C": "drank", "D": "drinking"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ 'He' ngôi thứ ba số ít, diễn tả thói quen có 'never' nên động từ thêm 's'."
                },
                {
                    "content": "My parents ___ in a peaceful village in the countryside.",
                    "options": {"A": "lives", "B": "live", "C": "living", "D": "lived"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Chủ ngữ số nhiều 'My parents' dùng động từ nguyên thể 'live'."
                }
            ],
            "N5": [
                {
                    "content": "Look! The children ___ football in the school yard.",
                    "options": {"A": "play", "B": "are playing", "C": "is playing", "D": "played"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Có dấu hiệu 'Look!' báo hiệu hành động đang diễn ra. Chủ ngữ 'The children' số nhiều nên dùng 'are playing'."
                },
                {
                    "content": "Listen! Someone ___ at the front door.",
                    "options": {"A": "knock", "B": "is knocking", "C": "are knocking", "D": "knocked"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Dấu hiệu 'Listen!' diễn tả hành động đang xảy ra, đại từ bất định 'Someone' dùng số ít 'is knocking'."
                },
                {
                    "content": "At the moment, our teacher ___ the grammar lesson to the class.",
                    "options": {"A": "explains", "B": "is explaining", "C": "was explaining", "D": "explain"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Dấu hiệu 'At the moment' dùng thì Hiện tại tiếp diễn: is explaining."
                },
                {
                    "content": "Why ___ you ___ your winter coat? It is warm outside.",
                    "options": {"A": "are - wearing", "B": "do - wear", "C": "did - wear", "D": "is - wearing"},
                    "correct_option": "A",
                    "difficulty": 2,
                    "explanation": "Hành động đang diễn ra tại thời điểm nói với chủ ngữ 'you': are you wearing."
                },
                {
                    "content": "The students ___ hard for their upcoming mid-term exam right now.",
                    "options": {"A": "studies", "B": "are studying", "C": "study", "D": "were studying"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Dấu hiệu 'right now', chủ ngữ số nhiều 'The students' dùng 'are studying'."
                }
            ],
            "N6": [
                {
                    "content": "They ___ not watch TV last night because they had to study.",
                    "options": {"A": "do", "B": "does", "C": "did", "D": "are"},
                    "correct_option": "C",
                    "difficulty": 1,
                    "explanation": "Có trạng từ 'last night' chỉ thời gian quá khứ, câu phủ định dùng trợ động từ 'did' + not + V(nguyên thể)."
                },
                {
                    "content": "We ___ our grandparents in Da Nang two weeks ago.",
                    "options": {"A": "visit", "B": "visited", "C": "visiting", "D": "visits"},
                    "correct_option": "B",
                    "difficulty": 1,
                    "explanation": "Dấu hiệu 'two weeks ago' chỉ quá khứ đơn, động từ có quy tắc thêm -ed: visited."
                },
                {
                    "content": "When ___ you buy this modern smartphone?",
                    "options": {"A": "do", "B": "did", "C": "does", "D": "have"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Hỏi thời điểm một hành động đã diễn ra trong quá khứ dùng 'When did you...'."
                },
                {
                    "content": "Last Sunday, Nam ___ his bicycle around the West Lake.",
                    "options": {"A": "rode", "B": "ride", "C": "ridden", "D": "riding"},
                    "correct_option": "A",
                    "difficulty": 2,
                    "explanation": "Dấu hiệu 'Last Sunday' dùng dạng quá khứ V2 của động từ bất quy tắc 'ride' là 'rode'."
                },
                {
                    "content": "She ___ very exhausted after finishing the marathon yesterday.",
                    "options": {"A": "feels", "B": "felt", "C": "feeling", "D": "is feeling"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Dấu hiệu 'yesterday', dạng quá khứ của 'feel' là 'felt'."
                }
            ],
            "N7": [
                {
                    "content": "He has lived in this city ___ five years.",
                    "options": {"A": "since", "B": "for", "C": "in", "D": "at"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Trong thì Hiện tại hoàn thành, dùng 'for' đi kèm với một khoảng thời gian ('five years')."
                },
                {
                    "content": "I have not seen my best friend ___ last month.",
                    "options": {"A": "for", "B": "since", "C": "during", "D": "from"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Trong thì Hiện tại hoàn thành, dùng 'since' đi kèm với một mốc thời gian ('last month')."
                },
                {
                    "content": "She has ___ finished all her homework, so she can relax now.",
                    "options": {"A": "yet", "B": "already", "C": "still", "D": "ever"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "'Already' dùng trong câu khẳng định thì Hiện tại hoàn thành, đứng giữa have/has và V3."
                },
                {
                    "content": "Have you ___ visited an ancient castle in Europe?",
                    "options": {"A": "never", "B": "ever", "C": "yet", "D": "already"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "'Ever' dùng trong câu hỏi nghi vấn thì Hiện tại hoàn thành để hỏi về trải nghiệm."
                },
                {
                    "content": "We haven't received any confirmation email ___.",
                    "options": {"A": "already", "B": "yet", "C": "since", "D": "for"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "'Yet' đứng cuối câu phủ định hoặc câu hỏi trong thì Hiện tại hoàn thành."
                }
            ],
            "N8": [
                {
                    "content": "English ___ all over the world by millions of people.",
                    "options": {"A": "is spoken", "B": "spoke", "C": "speaks", "D": "is speaking"},
                    "correct_option": "A",
                    "difficulty": 2,
                    "explanation": "Câu bị động ở thì hiện tại đơn với chủ ngữ chỉ vật 'English' (số ít): S + is + V3/V-ed (is spoken)."
                },
                {
                    "content": "The famous novel ___ by Charles Dickens in the 19th century.",
                    "options": {"A": "is written", "B": "was written", "C": "wrote", "D": "has written"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Câu bị động ở thì quá khứ đơn với mốc thời gian 'in the 19th century': S + was + V3 (was written)."
                },
                {
                    "content": "These delicious cakes ___ freshly every morning by the local baker.",
                    "options": {"A": "are made", "B": "is made", "C": "made", "D": "make"},
                    "correct_option": "A",
                    "difficulty": 2,
                    "explanation": "Chủ ngữ số nhiều 'These delicious cakes' dùng bị động hiện tại đơn: are + V3 (are made)."
                },
                {
                    "content": "A new modern hospital ___ in this district next year.",
                    "options": {"A": "will build", "B": "will be built", "C": "is built", "D": "was built"},
                    "correct_option": "B",
                    "difficulty": 2,
                    "explanation": "Câu bị động ở thì tương lai đơn có dấu hiệu 'next year': will be + V3 (will be built)."
                },
                {
                    "content": "The urgent report ___ sent to all department managers yet.",
                    "options": {"A": "has not been", "B": "have not been", "C": "was not", "D": "is not"},
                    "correct_option": "A",
                    "difficulty": 3,
                    "explanation": "Bị động thì Hiện tại hoàn thành với dấu hiệu 'yet' và chủ ngữ số ít: has not been + V3."
                }
            ]
        }

        mock_questions = node_bank.get(target_node, node_bank["N1"])

        return LLMResponse(
            raw_text=json.dumps(mock_questions, ensure_ascii=False, indent=2),
            model_name="mock-llm-engine",
            latency_ms=self.latency_ms,
            success=True,
        )


_SHARED_GEMINI_CLIENTS: Dict[str, Any] = {}


class GeminiAdapter(LLMApiAdapter):
    """
    Bộ chuyển đổi kết nối chính thức tốc độ cao với Google Gemini API.
    Đã tối ưu HTTP Keep-Alive, bóc tách prompt Dify và loại bỏ hoàn toàn bẫy gọi API kép.
    """

    def __init__(self, config: Optional[AIConfig] = None):
        self.config: AIConfig = config or settings.ai
        self.api_key: str = (self.config.gemini_api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        raw_model: str = (
            os.getenv("GEMINI_MODEL", "").strip()
            or os.getenv("LLM_MODEL_NAME", "").strip()
            or self.config.model_name
            or "gemini-3.8-flash"
        )
        self.model_name: str = raw_model
        self.timeout_sec: int = self.config.timeout_sec
        self.max_retries: int = 1  # Fail-fast để không kéo dài độ trễ
        self.temperature: float = self.config.temperature

        # Kiểm tra API Key
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise AIServiceUnavailableError(
                "Chưa cấu hình GEMINI_API_KEY trong file .env. Vui lòng cung cấp API key hoặc chuyển sang MOCK mode."
            )

        # Khởi tạo hoặc tái sử dụng client kết nối (giữ HTTP Keep-Alive)
        self._client = self._init_gemini_client()
        self._chat_histories: Dict[str, List[Dict[str, str]]] = {}

    def _init_gemini_client(self):
        """Khởi tạo hoặc tái sử dụng client kết nối có sẵn (HTTP Keep-Alive)"""
        if self.api_key in _SHARED_GEMINI_CLIENTS:
            return _SHARED_GEMINI_CLIENTS[self.api_key]

        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            _SHARED_GEMINI_CLIENTS[self.api_key] = client
            return client
        except ImportError:
            pass

        try:
            import google.generativeai as genai_legacy
            genai_legacy.configure(api_key=self.api_key)
            client = genai_legacy.GenerativeModel(self.model_name)
            _SHARED_GEMINI_CLIENTS[self.api_key] = client
            return client
        except ImportError:
            raise AIServiceUnavailableError(
                "Chưa cài đặt thư viện Google GenAI. Hãy chạy lệnh: pip install google-genai (hoặc google-generativeai)"
            )

    @staticmethod
    def _build_fast_config(
        model_name: str,
        temperature: float,
        max_output_tokens: int = 2048,
        response_mime_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Cấu hình chuẩn cho Gemini 3.8 Flash / 3.5 Flash-Lite: không bị cắt rỗng response.text"""
        cfg: Dict[str, Any] = {
            "max_output_tokens": max_output_tokens,
        }
        if response_mime_type:
            cfg["response_mime_type"] = response_mime_type

        if "3.8-flash" in model_name:
            # Gemini 3.8 Flash hỗ trợ LOW / MEDIUM / HIGH (mức thấp nhất là LOW)
            cfg["thinking_config"] = {"thinking_level": "LOW"}
        elif "3.5-flash-lite" in model_name or "3.6-flash" in model_name:
            cfg["thinking_config"] = {"thinking_level": "MINIMAL"}
        elif "gemini-2.5" in model_name:
            cfg["thinking_config"] = {"thinking_budget": 0}
        return cfg

    def _execute_with_retry(self, call_fn) -> tuple[str, str]:
        """
        Thực thi gọi API với cơ chế fail-fast và chuyển đổi model dự phòng:
        - Không retry với lỗi xác thực (401, 403, api_key_invalid).
        - Nếu model gặp lỗi 404 (model ngừng cấp) hoặc 400 (tham số không hỗ trợ),
          chuyển ngay sang model khả dụng kế tiếp mà không sleep.
        - Retry 1 lần nếu gặp lỗi mạng tạm thời hoặc 503.
        """
        candidate_models = [self.model_name]
        for m in ["gemini-3.8-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"]:
            if m not in candidate_models:
                candidate_models.append(m)

        last_exception: Optional[Exception] = None

        for current_model in candidate_models:
            for attempt in range(self.max_retries + 1):
                try:
                    result_text = call_fn(current_model)
                    return result_text, current_model
                except Exception as exc:
                    last_exception = exc
                    err_str = str(exc).lower()

                    # 1. Lỗi xác thực hoặc quyền -> dừng ngay
                    if "401" in err_str or "403" in err_str or "api_key_invalid" in err_str or "permission_denied" in err_str:
                        raise AIServiceUnavailableError(f"Lỗi xác thực Gemini API: {str(exc)}") from exc

                    # 2. Lỗi 404 / 400: chuyển model ngay lập tức, không sleep
                    if "404" in err_str or "not_found" in err_str or "no longer available" in err_str or "400" in err_str or "invalid" in err_str:
                        break

                    # 3. Lỗi 503 (quá tải) hoặc 429 (rate limit): sleep ngắn rồi thử lại
                    if "503" in err_str or "high demand" in err_str or "unavailable" in err_str or "429" in err_str:
                        if attempt < self.max_retries:
                            time.sleep(0.5)
                            continue
                        break

                    # 4. Lỗi mạng / timeout tạm thời
                    if attempt < self.max_retries:
                        time.sleep(0.5)
                        continue

        raise AIServiceUnavailableError(
            f"Không thể kết nối tới Google Gemini API sau khi thử các model: {str(last_exception)}"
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
                    "Trả về duy nhất 1 JSON object hợp lệ (không bọc markdown) với 3 trường ngắn gọn:\n"
                    '{"error_type": "Tên loại lỗi ngữ pháp ngắn gọn", '
                    '"explanation": "Giải thích chi tiết ngắn gọn vì sao lựa chọn của học sinh sai và vì sao đáp án đúng chính xác", '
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

                exclude_block = ""
                if exclude_list:
                    joined = "\n".join(f"- {q}" for q in exclude_list)
                    exclude_block = (
                        "\nQUAN TRỌNG - TUYỆT ĐỐI KHÔNG ĐƯỢC lặp lại các câu sau:\n"
                        f"{joined}\n"
                    )

                return (
                    f"Bạn là chuyên gia ra đề thi tiếng Anh.\n"
                    f"Hãy tạo đúng {count} câu hỏi trắc nghiệm tiếng Anh cho chuyên đề: '{node_name}' (mã {node_id}), "
                    f"phù hợp với học sinh có điểm yếu {weakness}/10.0.\n"
                    f"{exclude_block}\n"
                    "BẮT BUỘC trả về duy nhất một mảng JSON (JSON array) gồm các object có đúng cấu trúc sau:\n"
                    '[\n'
                    '  {\n'
                    '    "content": "Nội dung câu hỏi điền từ có chỗ trống ___",\n'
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

        def _call(model_to_use: str) -> str:
            if hasattr(self._client, "models"):
                config = self._build_fast_config(
                    model_name=model_to_use,
                    temperature=self.temperature,
                    max_output_tokens=450,
                    response_mime_type="application/json",
                )
                response = self._client.models.generate_content(
                    model=model_to_use,
                    contents=final_prompt,
                    config=config,
                )
                return getattr(response, "text", "") or ""

            response = self._client.generate_content(final_prompt)
            return getattr(response, "text", "") or ""

        try:
            text_response, used_model = self._execute_with_retry(_call)
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=text_response,
                model_name=used_model,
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
        quiz_temp = max(float(self.temperature or 0.4), 0.7)

        def _call(model_to_use: str) -> str:
            if hasattr(self._client, "models"):
                config = self._build_fast_config(
                    model_name=model_to_use,
                    temperature=quiz_temp,
                    max_output_tokens=4096,
                    response_mime_type="application/json",
                )
                response = self._client.models.generate_content(
                    model=model_to_use,
                    contents=final_prompt,
                    config=config,
                )
                return getattr(response, "text", "") or ""

            generation_config = {"response_mime_type": "application/json", "temperature": quiz_temp}
            response = self._client.generate_content(final_prompt, generation_config=generation_config)
            return getattr(response, "text", "") or ""

        try:
            text_response, used_model = self._execute_with_retry(_call)
            latency = int((time.perf_counter() - start_time) * 1000)
            return LLMResponse(
                raw_text=text_response,
                model_name=used_model,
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
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        user_message: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> ChatResponseDTO:
        """
        Trò chuyện hỏi đáp 1-1 đa lượt với Google Gemini API.
        Tự động lưu và nối tiếp lịch sử hội thoại theo conversation_id.
        """
        start_time = time.perf_counter()
        actual_query = (user_message or kwargs.get("user_message") or query or "").strip()
        conv_id = conversation_id or f"gemini-conv-{uuid.uuid4().hex[:12]}"
        uid = user_id or "student_01"

        history = self._chat_histories.setdefault(conv_id, [])
        history_text = ""
        if history:
            recent = history[-6:]  # Giữ 3 cặp hội thoại gần nhất để tiết kiệm token
            history_lines = [f"{'Học sinh' if m['role'] == 'user' else 'Gia sư'}: {m['text']}" for m in recent]
            history_text = "Lịch sử trò chuyện gần đây:\n" + "\n".join(history_lines) + "\n\n"

        sys_instruction = system_prompt or kwargs.get("system_prompt") or (
            "Bạn là Gia sư Tiếng Anh AI (PrepAI English) thân thiện, súc tích và giàu kinh nghiệm sư phạm.\n"
            "Hãy trả lời câu hỏi của học sinh bằng tiếng Việt ngắn gọn, đi thẳng vào trọng tâm, kèm ví dụ ngắn trong 2-3 câu."
        )

        full_prompt = (
            f"{sys_instruction}\n\n"
            f"{history_text}"
            f"Câu hỏi của học sinh ({uid}): {actual_query}"
        )

        def _call(model_to_use: str) -> str:
            if hasattr(self._client, "models"):
                config = self._build_fast_config(
                    model_name=model_to_use,
                    temperature=self.temperature,
                    max_output_tokens=int(kwargs.get("max_output_tokens") or 512),
                )
                response = self._client.models.generate_content(
                    model=model_to_use,
                    contents=full_prompt,
                    config=config,
                )
                return getattr(response, "text", "") or ""

            response = self._client.generate_content(full_prompt)
            return getattr(response, "text", "") or ""

        try:
            reply_text, used_model = self._execute_with_retry(_call)
            reply_text = (reply_text or "").strip()
            history.append({"role": "user", "text": actual_query})
            history.append({"role": "model", "text": reply_text})
            latency = int((time.perf_counter() - start_time) * 1000)

            return ChatResponseDTO(
                answer=reply_text,
                conversation_id=conv_id,
                latency_ms=latency,
                model_name=used_model,
                success=True,
                error_message=conv_id,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi API Gemini Chat: {str(exc)}") from exc


class OpenAIAdapter(LLMApiAdapter):
    """
    Bộ chuyển đổi kết nối với OpenAI API (Model: gpt-4o-mini hoặc tùy chỉnh).
    Hỗ trợ cả OpenAI chính thức và OpenAI-compatible proxies qua OPENAI_BASE_URL.
    """

    ENGLISH_ONLY_SYSTEM_INSTRUCTION = (
        "Bạn là một Gia sư Tiếng Anh AI thông minh, tận tâm và giàu kinh nghiệm sư phạm của PrepAI.\n"
        "Quy tắc quan trọng:\n"
        "1. CHỈ hỗ trợ giải đáp các thắc mắc liên quan đến việc học Tiếng Anh (Ngữ pháp, Từ vựng, Phát âm, Luyện thi, Kỹ năng Nghe-Nói-Đọc-Viết).\n"
        "2. Nếu học sinh hỏi về các chủ đề không liên quan đến học tiếng Anh (toán học, viết code, thời sự, giải trí,...), hãy lịch sự từ chối và hướng học sinh quay lại nội dung học tiếng Anh.\n"
        "3. Trả lời bằng tiếng Việt thân thiện, súc tích, giải thích rõ ràng kèm ví dụ tiếng Anh cụ thể trong 2-3 câu."
    )

    def __init__(self, config: Optional[AIConfig] = None):
        self.config: AIConfig = config or settings.ai
        raw_key = os.getenv("OPENAI_API_KEY", "") or getattr(self.config, "openai_api_key", "") or ""
        self.api_key: str = raw_key.strip().strip('"').strip("'")

        # Ưu tiên lấy model từ OPENAI_MODEL, nếu không có mới dùng config hoặc mặc định gpt-4o-mini
        raw_model = (
            os.getenv("OPENAI_MODEL")
            or os.getenv("OPENAI_MODEL_NAME")
            or self.config.model_name
            or "gpt-4o-mini"
        ).strip().strip('"').strip("'")
        if "gemini" in raw_model.lower():
            raw_model = "gpt-4o-mini"
        self.model_name: str = raw_model

        # Hỗ trợ Base URL tùy chỉnh nếu dùng proxy hoặc gateway bên thứ 3
        raw_base_url = (
            os.getenv("OPENAI_BASE_URL")
            or os.getenv("OPENAI_API_BASE")
            or ""
        ).strip().strip('"').strip("'")
        self.base_url: Optional[str] = raw_base_url if raw_base_url else None

        self.timeout_sec: int = int(os.getenv("LLM_TIMEOUT_SEC", str(getattr(self.config, "timeout_sec", 20) or 20)))
        self.max_retries: int = getattr(self.config, "max_retries", 2)
        self.temperature: float = getattr(self.config, "temperature", 0.4)
        self._chat_histories: Dict[str, List[Dict[str, str]]] = {}

        if not self.api_key or self.api_key == "your_openai_api_key_here":
            raise AIServiceUnavailableError("Chưa cấu hình OPENAI_API_KEY trong file .env.")

        try:
            from openai import OpenAI
            client_kwargs = {"api_key": self.api_key, "timeout": self.timeout_sec}
            if self.base_url:
                client_kwargs["base_url"] = self.base_url
            self._client = OpenAI(**client_kwargs)
        except ImportError:
            raise AIServiceUnavailableError("Chưa cài đặt thư viện openai. Hãy chạy: pip install openai")

    def _expand_explain_prompt(self, prompt: str) -> tuple[str, bool]:
        """
        Nếu prompt là chuỗi JSON 4 biến của Dify (từ build_dify_explain_prompt),
        tự động chuyển thành prompt yêu cầu trả về JSON 3 trường (error_type, explanation, advice).
        Trả về (formatted_prompt, is_json_mode).
        """
        try:
            data = json.loads(prompt)
            if isinstance(data, dict) and "question_content" in data:
                expanded = (
                    "Bạn là Gia sư Tiếng Anh AI chuyên nghiệp của PrepAI.\n"
                    "Hãy phân tích lỗi sai của học sinh bằng tiếng Việt dễ hiểu.\n"
                    f"- Chủ đề ngữ pháp: {data.get('node_name', 'Ngữ pháp tiếng Anh')}\n"
                    f"- Câu hỏi: {data.get('question_content', '')}\n"
                    f"- Học sinh chọn sai: {data.get('wrong_answer', '')}\n"
                    f"- Đáp án đúng: {data.get('correct_answer', '')}\n\n"
                    "BẮT BUỘC trả về duy nhất 1 JSON object hợp lệ có đúng 3 trường sau:\n"
                    "{\n"
                    '  "error_type": "Tên loại lỗi ngữ pháp ngắn gọn",\n'
                    '  "explanation": "Giải thích chi tiết ngắn gọn vì sao lựa chọn của học sinh sai và vì sao đáp án đúng chính xác",\n'
                    '  "advice": "Mẹo ghi nhớ nhanh hoặc công thức cốt lõi"\n'
                    "}"
                )
                return expanded, True
        except (json.JSONDecodeError, TypeError):
            pass
        return prompt, False

    def call_api_explain(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        formatted_prompt, is_json = self._expand_explain_prompt(prompt)

        try:
            kwargs: Dict[str, Any] = {
                "model": self.model_name,
                "messages": [
                    {"role": "system", "content": "You are an expert English tutor. Always respond clearly."},
                    {"role": "user", "content": formatted_prompt},
                ],
                "temperature": self.temperature,
            }
            if is_json:
                kwargs["response_format"] = {"type": "json_object"}

            response = self._client.chat.completions.create(**kwargs)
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

    def _expand_quiz_prompt(self, prompt: str) -> str:
        """Nếu prompt là chuỗi JSON từ build_generate_quiz_prompt, tự động chuyển thành prompt sinh đề JSON Object chuẩn."""
        try:
            data = json.loads(prompt)
            if isinstance(data, dict) and ("node_id" in data or "node_name" in data):
                node_id = data.get("node_id", "N1")
                node_name = data.get("node_name", "Ngữ pháp tiếng Anh")
                count = data.get("count", 5)
                weakness = data.get("weakness_score", 5.0)
                exclude_list = data.get("exclude_questions", [])

                exclude_block = ""
                if exclude_list:
                    joined = "\n".join(f"- {q}" for q in exclude_list)
                    exclude_block = (
                        "\nQUAN TRỌNG - TUYỆT ĐỐI KHÔNG ĐƯỢC lặp lại các câu sau:\n"
                        f"{joined}\n"
                    )

                return (
                    f"Bạn là chuyên gia khảo thí Tiếng Anh. Hãy sinh đúng {count} câu hỏi trắc nghiệm khách quan 4 lựa chọn (A, B, C, D) "
                    f"cho chủ điểm ngữ pháp: '{node_name}' (Mã: {node_id}), độ yếu học sinh: {weakness}/10.0.\n"
                    f"{exclude_block}\n"
                    "BẮT BUỘC trả về duy nhất 1 JSON object chuẩn có khóa 'questions' chứa danh sách các câu hỏi như sau:\n"
                    "{\n"
                    '  "questions": [\n'
                    "    {\n"
                    '      "content": "Câu hỏi tiếng Anh có chỗ trống ___.",\n'
                    '      "options": {"A": "...", "B": "...", "C": "...", "D": "..."},\n'
                    '      "correct_option": "A",\n'
                    '      "difficulty": 1,\n'
                    '      "explanation": "Giải thích ngắn gọn bằng tiếng Việt vì sao đáp án này đúng."\n'
                    "    }\n"
                    "  ]\n"
                    "}\n"
                    "Lưu ý: correct_option chỉ được là 'A', 'B', 'C' hoặc 'D'; difficulty là số nguyên 1, 2 hoặc 3."
                )
        except (json.JSONDecodeError, TypeError):
            pass
        return prompt

    def call_api_generate_quiz(self, prompt: str) -> LLMResponse:
        start_time = time.perf_counter()
        formatted_prompt = self._expand_quiz_prompt(prompt)

        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a professional test creator. Always respond in valid JSON format."},
                    {"role": "user", "content": formatted_prompt},
                ],
                temperature=max(float(self.temperature or 0.4), 0.7),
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

    @staticmethod
    def _is_obvious_off_topic(text: str) -> bool:
        """Kiểm tra nhanh xem câu hỏi có hoàn toàn lạc đề (toán học, lập trình, giải trí ngoài lề) không."""
        lowered = text.lower()
        off_topic_keywords = [
            "giải phương trình", "tính đạo hàm", "tính tích phân", "viết code", "viết chương trình",
            "nấu ăn", "cách luộc", "lập trình python", "lập trình java", "c++",
            "thời tiết hôm nay", "giá vàng", "chứng khoán", "tỷ số bóng đá"
        ]
        return any(kw in lowered for kw in off_topic_keywords)

    def call_api_chat(
        self,
        query: str = "",
        conversation_id: str = "",
        user_id: str = "student_01",
        user_message: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> ChatResponseDTO:
        start_time = time.perf_counter()
        prompt_text = (user_message or query or "").strip()
        conv_id = conversation_id or f"openai-conv-{int(time.time())}"

        if self._is_obvious_off_topic(prompt_text):
            off_topic_msg = (
                "Xin chào! Mình là Gia sư Tiếng Anh của PrepAI. "
                "Mình chỉ có thể hỗ trợ bạn các vấn đề liên quan đến học Tiếng Anh "
                "(ngữ pháp, từ vựng, phát âm, bài tập). "
                "Bạn có câu hỏi nào về tiếng Anh cần mình giải đáp không?"
            )
            return ChatResponseDTO(
                answer=off_topic_msg,
                conversation_id=conv_id,
                latency_ms=10,
                model_name=self.model_name,
                success=True,
                error_message=conv_id,
            )

        sys_content = system_prompt or self.ENGLISH_ONLY_SYSTEM_INSTRUCTION

        # Lấy lịch sử hội thoại gần nhất
        history = self._chat_histories.setdefault(conv_id, [])
        messages: List[Dict[str, str]] = [{"role": "system", "content": sys_content}]
        for item in history[-8:]:
            messages.append({"role": item["role"], "content": item["content"]})
        messages.append({"role": "user", "content": prompt_text})

        try:
            response = self._client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature,
            )
            raw_text = (response.choices[0].message.content or "").strip()
            latency = int((time.perf_counter() - start_time) * 1000)

            # Lưu vào lịch sử hội thoại
            history.append({"role": "user", "content": prompt_text})
            history.append({"role": "assistant", "content": raw_text})

            return ChatResponseDTO(
                answer=raw_text,
                conversation_id=conv_id,
                latency_ms=latency,
                model_name=self.model_name,
                success=True,
                error_message=conv_id,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi OpenAI Chatbot: {str(exc)}") from exc

class DifyAdapter(LLMApiAdapter):
    def __init__(self, config: Optional['AIConfig'] = None):
        # Thiết lập Base URL gốc và thời gian chờ
        raw_url = os.getenv('DIFY_API_URL', 'https://api.dify.ai/v1') or 'https://api.dify.ai/v1'
        self.base_url = raw_url.strip().strip('"').strip("'").rstrip('/')
        self.api_key = (os.getenv('DIFY_API_KEY', '') or '').strip().strip('"').strip("'")
        raw_timeout = os.getenv("DIFY_TIMEOUT_SEC") or os.getenv("LLM_TIMEOUT_SEC")
        self.timeout_sec = int(raw_timeout) if raw_timeout else 60
        self.max_retries = int(os.getenv("LLM_MAX_RETRIES", "2"))

    def _execute_dify_request(
        self,
        url: str,
        payload: dict,
        headers: dict,
        is_chat: bool = False,
    ):
        """
        Thực hiện HTTP POST tới Dify API với cơ chế tự phục hồi toàn diện:
        1. Tự động thử lại khi Timeout hoặc mất kết nối mạng.
        2. Tự động reset conversation_id khi gặp lỗi 404 (Not Found) hoặc 400 (UUID không tồn tại/hết hạn trên Dify).
        3. Tự động retry khi mô hình phía sau Dify (Gemini) bị quá tải tạm thời (high demand / spikes in demand).
        4. Tự động retry khi gặp HTTP 429 hoặc 5xx.
        """
        last_exception = None
        max_attempts = max(1, self.max_retries + 1)

        for attempt in range(max_attempts):
            try:
                response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)

                # Trường hợp 1: conversation_id không tồn tại (404) hoặc không hợp lệ (400)
                if is_chat and payload.get("conversation_id"):
                    err_text = response.text.lower()
                    if response.status_code == 404 or (
                        response.status_code == 400
                        and any(k in err_text for k in ("conversation", "not found", "not exist", "invalid_param"))
                    ):
                        logger.warning(
                            f"Reset conversation_id '{payload.get('conversation_id')}' về rỗng do Dify trả về HTTP {response.status_code}."
                        )
                        payload["conversation_id"] = ""
                        response = requests.post(url, json=payload, headers=headers, timeout=self.timeout_sec)

                # Trường hợp 2: Mô hình AI phía sau Dify bị quá tải tạm thời (Gemini spikes / high demand)
                if response.status_code in (400, 429, 500, 502, 503, 504):
                    err_text = response.text.lower()
                    is_transient = (
                        any(
                            k in err_text
                            for k in (
                                "high demand",
                                "spikes in demand",
                                "try again later",
                                "temporarily",
                                "overloaded",
                                "rate limit",
                            )
                        )
                        or response.status_code in (429, 502, 503, 504)
                    )
                    if is_transient and attempt < max_attempts - 1:
                        sleep_s = 2.0 * (attempt + 1)
                        logger.warning(
                            f"Dify trả về lỗi tạm thời HTTP {response.status_code}. Thử lại lần {attempt + 2}/{max_attempts} sau {sleep_s}s."
                        )
                        time.sleep(sleep_s)
                        continue

                if response.status_code != 200:
                    logger.warning(f"Dify API error {response.status_code}: {response.text[:300]}")
                response.raise_for_status()
                return response

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
                last_exception = exc
                if attempt < max_attempts - 1:
                    sleep_s = 2.0 * (attempt + 1)
                    logger.warning(
                        f"Timeout/mất kết nối Dify ({self.timeout_sec}s): {exc}. Thử lại sau {sleep_s}s."
                    )
                    time.sleep(sleep_s)
                    continue
                raise AIServiceUnavailableError(
                    f"Kết nối tới Dify API bị quá thời gian ({self.timeout_sec}s) hoặc mất mạng sau {max_attempts} lần thử: {str(exc)}"
                ) from exc
            except requests.exceptions.HTTPError as exc:
                last_exception = exc
                raise

        if last_exception:
            raise last_exception
        raise AIServiceUnavailableError("Không nhận được phản hồi hợp lệ từ Dify API.")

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
        raw_key = os.getenv("DIFY_EXPLAIN_ERROR_API_KEY") or os.getenv("DIFY_EXPLAIN_API_KEY") or self.api_key or ""
        api_key = raw_key.strip().strip('"').strip("'")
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
            raw_target_url = os.getenv("DIFY_EXPLAIN_API_URL") or f"{self.base_url}/completion-messages"
            url = raw_target_url.strip().strip('"').strip("'")
            response = self._execute_dify_request(url, payload, headers, is_chat=False)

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
        raw_key = os.getenv("DIFY_GEN_TEST_API_KEY") or self.api_key or ""
        api_key = raw_key.strip().strip('"').strip("'")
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
            raw_target_url = os.getenv("DIFY_QUIZ_API_URL") or f"{self.base_url}/completion-messages"
            url = raw_target_url.strip().strip('"').strip("'")
            response = self._execute_dify_request(url, payload, headers, is_chat=False)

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
        query: str = "",
        conversation_id: str = "",
        user_id: str = "student_01",
        user_message: Optional[str] = None,
        system_prompt: Optional[str] = None,
        **kwargs,
    ) -> ChatResponseDTO:
        start_time = time.perf_counter()

        if requests is None:
            raise AIServiceUnavailableError("Thư viện 'requests' chưa được cài đặt. Hãy chạy: pip install requests")

        prompt_text = (user_message or query or "").strip()
        if not prompt_text:
            raise AIServiceError("Tin nhắn người dùng không được để trống.")

        raw_key = (
            os.getenv("DIFY_CHATBOT_API_KEY")
            or os.getenv("DIFY_CHAT_API_KEY")
            or self.api_key
            or ""
        )
        api_key = raw_key.strip().strip('"').strip("'")
        if not api_key:
            raise AIServiceUnavailableError(
                "Chưa cấu hình DIFY_CHATBOT_API_KEY hoặc DIFY_API_KEY trong file .env."
            )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        raw_target_url = os.getenv("DIFY_CHAT_API_URL") or os.getenv("DIFY_CHATBOT_API_URL") or f"{self.base_url}/chat-messages"
        url = raw_target_url.strip().strip('"').strip("'")

        # Dify yêu cầu conversation_id phải là UUID hợp lệ hoặc chuỗi rỗng
        clean_conv_id = ""
        if conversation_id:
            try:
                import uuid
                uuid.UUID(str(conversation_id).strip())
                clean_conv_id = str(conversation_id).strip()
            except (ValueError, AttributeError, TypeError):
                clean_conv_id = ""

        payload = {
            "inputs": {},
            "query": prompt_text,
            "response_mode": "blocking",
            "conversation_id": clean_conv_id,
            "user": user_id or "student_01",
        }

        try:
            response = self._execute_dify_request(url, payload, headers, is_chat=True)

            res_data = response.json()
            answer = res_data.get("answer", "")
            returned_conv_id = res_data.get("conversation_id", conversation_id or "")
            msg_id = res_data.get("id") or res_data.get("message_id")
            latency = int((time.perf_counter() - start_time) * 1000)

            return ChatResponseDTO(
                answer=answer,
                conversation_id=returned_conv_id,
                latency_ms=latency,
                message_id=msg_id,
                model_name="dify-chatbot",
                success=True,
                error_message=returned_conv_id,
            )
        except Exception as exc:
            raise AIServiceUnavailableError(f"Lỗi gọi API Dify Chatbot: {str(exc)}") from exc
def get_llm_adapter(config: Optional['AIConfig'] = None) -> LLMApiAdapter:
    """Factory khởi tạo LLM Adapter dựa trên biến môi trường AI_PROVIDER hoặc LLM_PROVIDER."""
    if not os.getenv("AI_PROVIDER") and not os.getenv("LLM_PROVIDER") and not os.getenv("GEMINI_API_KEY"):
        try:
            from dotenv import load_dotenv
            _env_path = Path(__file__).resolve().parent.parent / ".env"
            if _env_path.exists():
                load_dotenv(_env_path, override=True)
            else:
                load_dotenv(override=True)
        except Exception:
            pass

    resolved_config = config or settings.ai
    provider = (
        os.getenv("AI_PROVIDER", "").strip()
        or os.getenv("LLM_PROVIDER", "").strip()
        or resolved_config.provider
        or "mock"
    ).lower()

    if provider == "gemini":
        return GeminiAdapter(resolved_config)
    if provider == "openai":
        return OpenAIAdapter(resolved_config)
    if provider == "dify":
        return DifyAdapter(resolved_config)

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
        self.mock_override_transcript: Optional[str] = None

    def set_mock_transcript(self, transcript: str) -> None:
        """Thiết lập văn bản gỡ băng giả lập cho chế độ Demo / Test."""
        self.mock_override_transcript = transcript

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.wav") -> SpeechTranscriptionResult:
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Dữ liệu âm thanh rỗng hoặc quá ngắn.",
                latency_ms=0,
            )

        # Hỗ trợ Demo Mode: Nếu là audio giả lập của Demo Mode
        if audio_bytes.startswith(b"RIFF____WAVEfmt ") and len(audio_bytes) <= 128:
            override_text = self.mock_override_transcript or "She has lived in London for five years"
            return SpeechTranscriptionResult(
                transcript=override_text,
                language="en",
                duration_seconds=3.0,
                latency_ms=10,
                is_success=True,
                error_message=None,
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


class GeminiSpeechAdapter(SpeechAdapterInterface):
    """
    Triển khai Speech-to-Text sử dụng Gemini Multimodal Audio API qua google-genai.
    Sử dụng chính GEMINI_API_KEY để gỡ băng giọng nói trực tiếp từ Micro/File.
    """

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        if api_key is not None:
            self.api_key = api_key.strip()
        else:
            self.api_key = (os.getenv("GEMINI_API_KEY") or getattr(settings.ai, "gemini_api_key", "")).strip()
        self.model = (model or os.getenv("GEMINI_MODEL", "gemini-3.8-flash") or "gemini-3.8-flash").strip()
        self.mock_override_transcript: Optional[str] = None

    def set_mock_transcript(self, transcript: str) -> None:
        """Thiết lập văn bản gỡ băng giả lập cho chế độ Demo / Test."""
        self.mock_override_transcript = transcript

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.wav") -> SpeechTranscriptionResult:
        if not audio_bytes or len(audio_bytes) < 10:
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Dữ liệu âm thanh rỗng hoặc quá ngắn.",
                latency_ms=0,
            )

        # Kiểm tra nếu audio_bytes chỉ là chuỗi byte giả lập của Demo Mode
        if audio_bytes.startswith(b"RIFF____WAVEfmt ") and len(audio_bytes) <= 128:
            override_text = self.mock_override_transcript or "She has lived in London for five years"
            return SpeechTranscriptionResult(
                transcript=override_text,
                language="en",
                duration_seconds=3.0,
                latency_ms=10,
                is_success=True,
                error_message=None,
            )

        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            return SpeechTranscriptionResult(
                transcript="",
                is_success=False,
                error_message="Thiếu GEMINI_API_KEY trong cấu hình hệ thống.",
                latency_ms=0,
            )

        start_time = time.time()
        try:
            from google import genai
            from google.genai import types

            lower_fn = (filename or "").lower()
            if lower_fn.endswith(".mp3"):
                mime_type = "audio/mp3"
            elif lower_fn.endswith(".m4a") or lower_fn.endswith(".mp4"):
                mime_type = "audio/mp4"
            elif lower_fn.endswith(".ogg") or lower_fn.endswith(".opus"):
                mime_type = "audio/ogg"
            elif lower_fn.endswith(".webm"):
                mime_type = "audio/webm"
            else:
                mime_type = "audio/wav"

            client = genai.Client(api_key=self.api_key)
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
            prompt_instruction = (
                "Transcribe the spoken English in this audio accurately word-for-word. "
                "Return ONLY the raw English transcript text, without quotation marks or extra commentary. "
                "If no speech is audible, return an empty string."
            )

            candidate_models = [self.model]
            for m in ["gemini-3.8-flash", "gemini-2.5-flash"]:
                if m not in candidate_models:
                    candidate_models.append(m)

            response = None
            last_err = None
            for model_to_try in candidate_models:
                try:
                    response = client.models.generate_content(
                        model=model_to_try,
                        contents=[
                            prompt_instruction,
                            audio_part,
                        ],
                    )
                    break
                except Exception as exc:
                    last_err = exc
                    err_msg = str(exc)
                    if "404" in err_msg or "NOT_FOUND" in err_msg:
                        logger.warning("Gemini model %s not found (404), falling back...", model_to_try)
                        continue
                    raise exc

            if response is None:
                raise last_err or RuntimeError("All candidate models failed")

            latency_ms = int((time.time() - start_time) * 1000)
            raw_text = getattr(response, "text", "") or ""
            transcript_text = raw_text.strip().strip('"').strip("'")

            return SpeechTranscriptionResult(
                transcript=transcript_text,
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
                error_message=f"Lỗi gọi Gemini Speech API: {str(e)}",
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
        import sys

        # Nếu đang chạy trong môi trường unit test (pytest) và provider không được truyền tường minh:
        if provider is None and ("PYTEST_CURRENT_TEST" in os.environ or "pytest" in sys.modules):
            env_provider = os.getenv("SPEECH_PROVIDER", "").strip().upper()
            if env_provider in ("OPENAI_WHISPER", "WHISPER"):
                api_key = os.getenv("OPENAI_API_KEY", "").strip()
                if api_key:
                    return OpenAIWhisperAdapter(api_key=api_key)
            return MockSpeechAdapter()

        # Nếu truyền provider="MOCK" tường minh:
        if provider is not None and provider.strip().upper() == "MOCK":
            return MockSpeechAdapter()

        resolved_provider = (provider or os.getenv("SPEECH_PROVIDER", "MOCK")).strip().upper()

        if resolved_provider in ("OPENAI_WHISPER", "WHISPER"):
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            if api_key:
                return OpenAIWhisperAdapter(api_key=api_key)
            return MockSpeechAdapter()

        gemini_key = (os.getenv("GEMINI_API_KEY") or getattr(settings.ai, "gemini_api_key", "")).strip()
        has_valid_gemini = bool(gemini_key and gemini_key != "your_gemini_api_key_here")

        if resolved_provider in ("GEMINI", "GEMINI_STT"):
            if has_valid_gemini:
                return GeminiSpeechAdapter(api_key=gemini_key)
            return MockSpeechAdapter()

        # Khi resolved_provider == "MOCK" nhưng trong .env có AI_PROVIDER và có API KEY hợp lệ:
        ai_provider = (os.getenv("AI_PROVIDER") or getattr(settings.ai, "provider", "")).strip().lower()
        if (resolved_provider == "MOCK" or not resolved_provider) and ai_provider == "gemini" and has_valid_gemini:
            return GeminiSpeechAdapter(api_key=gemini_key)

        openai_key = (os.getenv("OPENAI_API_KEY") or getattr(settings.ai, "openai_api_key", "")).strip()
        has_valid_openai = bool(openai_key and openai_key != "your_openai_api_key_here")
        if (resolved_provider == "MOCK" or not resolved_provider) and ai_provider == "openai" and has_valid_openai:
            return OpenAIWhisperAdapter(api_key=openai_key)

        return MockSpeechAdapter()


def get_speech_adapter(provider: Optional[str] = None) -> SpeechAdapterInterface:
    """Hàm tiện ích tương tự get_llm_adapter() để lấy SpeechAdapter."""
    return SpeechAdapterFactory.get_adapter(provider)
