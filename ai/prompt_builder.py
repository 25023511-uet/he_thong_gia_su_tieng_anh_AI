"""
Prompt Builder Module
Đóng gói các mẫu Prompt kỹ thuật (Prompt Engineering) cho các tác vụ AI:
1. Giải thích lỗi sai (Explain Error)
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercise)
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional
from models.quiz_models import Question


class PromptBuilder:
    """
    Xây dựng các câu nhắc (Prompts) chuẩn hóa, có cấu trúc chặt chẽ
    để tương tác hiệu quả với các Mô hình Ngôn ngữ Lớn (LLM) và Dify.
    """

    @staticmethod
    def build_explain_error_prompt(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> str:
        """
        Tạo prompt yêu cầu Gia sư AI phân tích nguyên nhân học sinh chọn đáp án sai (dạng văn bản cho Gemini/OpenAI).
        """
        wrong_opt = selected_wrong_option.strip().upper()
        correct_opt = question.correct_option.strip().upper()
        wrong_text = question.options.get(wrong_opt, "")
        correct_text = question.options.get(correct_opt, "")
        topic_info = f" (Chủ đề ngữ pháp: {node_name})" if node_name else ""

        prompt = f"""Bạn là một Gia sư Tiếng Anh AI thông minh, tận tâm và giàu kinh nghiệm sư phạm.
Một học sinh vừa làm bài trắc nghiệm tiếng Anh{topic_info} và chọn đáp án SAI. Hãy phân tích lỗi sai và hướng dẫn học sinh bằng tiếng Việt dễ hiểu.

### THÔNG TIN CÂU HỎI:
- **Câu hỏi**: {question.content}
- **Các lựa chọn**:
  A. {question.options.get('A', '')}
  B. {question.options.get('B', '')}
  C. {question.options.get('C', '')}
  D. {question.options.get('D', '')}
- **Đáp án đúng của đề bài**: {correct_opt} ({correct_text})
- **Phương án học sinh đã chọn (SAI)**: {wrong_opt} ({wrong_text})

### YÊU CẦU PHẢN HỒI (Trình bày bằng Markdown rõ ràng, súc tích):
1. **Tại sao bạn chọn sai**: Phân tích ngắn gọn vì sao phương án [{wrong_opt}] chưa đúng về mặt ngữ pháp, cấu trúc câu hoặc ngữ cảnh.
2. **Tại sao đáp án đúng là [{correct_opt}]**: Giải thích cấu trúc hoặc quy tắc ngữ pháp làm cho [{correct_opt}] là đáp án chính xác.
3. **Mẹo ghi nhớ / Công thức cốt lõi**: Nêu 1 công thức ngắn gọn hoặc mẹo nhận biết dấu hiệu để học sinh không lặp lại lỗi này khi gặp câu tương tự.

Hãy phản hồi trực tiếp, thân thiện, mang tính khích lệ và không thêm các câu chào hỏi rườm rà.
"""
        return prompt.strip()

    @staticmethod
    def build_explain_error_inputs(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> Dict[str, str]:
        """
        Bóc tách chính xác 4 thuộc tính cốt lõi phục vụ Dify Workflow / Chatbot Inputs:
        1. question_content: Nội dung câu hỏi
        2. wrong_answer: Phương án học sinh chọn sai kèm nội dung (VD: '[A] go')
        3. correct_answer: Phương án đúng của câu hỏi kèm nội dung (VD: '[B] goes')
        4. node_name: Chủ điểm ngữ pháp
        """
        wrong_opt = selected_wrong_option.strip().upper()
        correct_opt = question.correct_option.strip().upper()
        wrong_text = question.options.get(wrong_opt, "")
        correct_text = question.options.get(correct_opt, "")

        return {
            "question_content": question.content,
            "wrong_answer": f"[{wrong_opt}] {wrong_text}".strip() if wrong_text else f"[{wrong_opt}]",
            "correct_answer": f"[{correct_opt}] {correct_text}".strip() if correct_text else f"[{correct_opt}]",
            "node_name": node_name or "Ngữ pháp tiếng Anh",
        }

    @staticmethod
    def build_dify_explain_prompt(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> str:
        """
        Đóng gói 4 thuộc tính bóc tách thành chuỗi JSON phục vụ DifyAdapter.
        """
        inputs_dict = PromptBuilder.build_explain_error_inputs(
            question=question,
            selected_wrong_option=selected_wrong_option,
            node_name=node_name,
        )
        return json.dumps(inputs_dict, ensure_ascii=False)

    @staticmethod
    def build_generate_quiz_prompt(
        node_id: str,
        node_name: str,
        count: int = 5,
        weakness_score: float = 5.0,
    ) -> str:
        """
        Gom các biến đầu vào thành chuỗi JSON cho DifyAdapter.
        Ép kiểu count và weakness_score sang string để tránh lỗi type 'text-input' của Dify.
        """
        inputs_dict = {
            "node_id": node_id,
            "node_name": node_name,
            "weakness_score": str(weakness_score), # Đã thêm str()
            "count": str(count)                    # Đã thêm str()
        }
        return json.dumps(inputs_dict, ensure_ascii=False)

    @staticmethod
    def build_chat_system_prompt(
        focus_node_name: Optional[str] = None,
        target_node_name: Optional[str] = None,
        weakness_score: Optional[float] = None,
    ) -> str:
        """
        Xây dựng system prompt ngữ cảnh cho AI Chatbot tư vấn hỗ trợ.

        Lưu ý: Với DifyAdapter, system prompt được cấu hình trực tiếp trên Dify UI
        (trong phần "Instructions" của Chatbot app). Hàm này sinh ra một đoạn văn bản
        ngữ cảnh học tập để gắn vào đầu tin nhắn đầu tiên của user (khi conversation_id=None),
        giúp AI hiểu trạng thái hiện tại của học sinh.

        Args:
            focus_node_name: Tên nút kiến thức học sinh đang tập trung ôn (focus_node).
            target_node_name: Tên nút kiến thức học sinh muốn chinh phục (target_node).
            weakness_score: Điểm yếu hiện tại tại focus_node (thang 0.0–10.0).

        Returns:
            Chuỗi ngữ cảnh học tập để gắn kèm vào tin nhắn đầu tiên.
            Trả về chuỗi rỗng nếu không có thông tin ngữ cảnh nào.
        """
        context_parts = []

        if focus_node_name:
            context_parts.append(f"Chủ đề đang ôn tập: {focus_node_name}")
        if target_node_name:
            context_parts.append(f"Mục tiêu học tập: {target_node_name}")
        if weakness_score is not None:
            level = (
                "Yếu" if weakness_score > 6.0
                else "Trung bình" if weakness_score > 3.5
                else "Khá tốt"
            )
            context_parts.append(
                f"Mức độ hiện tại tại chủ đề đang ôn: {weakness_score:.1f}/10 ({level})"
            )

        if not context_parts:
            return ""

        context_block = "\n".join(f"- {p}" for p in context_parts)
        return (
            f"[Thông tin học tập của tôi]\n{context_block}\n\n"
        )

    @staticmethod
    def build_read_aloud_prompt(
        expected_text: str,
        spoken_text: str,
        problematic_words: list[dict[str, str]],
    ) -> str:
        """
        Xây dựng prompt yêu cầu LLM phân tích phiên âm IPA và hướng dẫn phát âm
        cho các từ phát âm chưa chuẩn hoặc bị bỏ sót trong chế độ Luyện đọc câu mẫu (Read-Aloud).
        """
        words_desc = []
        for idx, item in enumerate(problematic_words, start=1):
            exp = item.get("expected_word", "")
            spk = item.get("spoken_word", "")
            status = item.get("status", "MISPRONOUNCED")
            if status == "OMITTED":
                words_desc.append(f"{idx}. Từ bị bỏ sót không đọc: '{exp}'")
            elif status == "INSERTED":
                words_desc.append(f"{idx}. Từ nói thừa: '{spk}' (không có trong câu mẫu)")
            else:
                words_desc.append(f"{idx}. Từ phát âm chưa chuẩn: mẫu là '{exp}', nhưng học sinh phát âm thành '{spk}'")

        words_list_str = "\n".join(words_desc) if words_desc else "Học sinh phát âm chuẩn xác toàn bộ các từ."

        return f"""Bạn là một Chuyên gia Luyện ngữ âm Tiếng Anh (English Phonetics & Pronunciation Coach).
Học sinh vừa thực hiện bài tập luyện đọc câu mẫu (Read-Aloud):
- **Câu mẫu chuẩn**: "{expected_text}"
- **Câu gỡ băng được từ lời đọc của học sinh**: "{spoken_text}"
- **Danh sách các từ cần lưu ý**:
{words_list_str}

### YÊU CẦU:
Hãy phân tích phiên âm quốc tế chuẩn (IPA) và đưa ra mẹo phát âm khẩu hình cụ thể cho từng từ bị phát âm chưa chuẩn hoặc bị bỏ sót.
BẮT BUỘC trả về duy nhất một khối JSON hợp lệ theo cấu trúc sau (không kèm markdown ngoài khối json):

```json
{{
  "phonetic_tips": [
    {{
      "expected_word": "từ mẫu chuẩn",
      "spoken_word": "từ học sinh đọc hoặc rỗng",
      "ipa_phonetic": "ký hiệu IPA chuẩn (ví dụ: /ˈlɪvd/)",
      "tip": "Mẹo đặt vị trí lưỡi, môi, hoặc bật âm đuôi (ending sound) bằng tiếng Việt ngắn gọn, dễ hiểu"
    }}
  ],
  "general_actionable_tips": [
    "Lời khuyên ngắn gọn về ngữ điệu, nối âm hoặc trọng âm của câu này"
  ]
}}
```"""

    @staticmethod
    def build_topic_speech_prompt(
        topic_title: str,
        topic_prompt: str,
        spoken_text: str,
    ) -> str:
        """
        Tạo prompt yêu cầu Gia sư AI chấm điểm và sửa lỗi diễn đạt cho chế độ Luyện nói theo Chủ đề (Topic Speech).
        """
        prompt_guideline = topic_prompt if topic_prompt else topic_title

        return f"""Bạn là một Giám khảo & Gia sư Luyện Nói Tiếng Anh (English Speaking Coach).
Học sinh vừa thực hiện bài nói tự do theo chủ đề giao tiếp:
- **Chủ đề**: {topic_title}
- **Yêu cầu gợi ý**: {prompt_guideline}
- **Văn bản gỡ băng từ bài nói của học sinh**: "{spoken_text}"

### YÊU CẦU ĐÁNH GIÁ:
Hãy đánh giá bài nói của học sinh theo các tiêu chí trên thang điểm 0.0 - 100.0 (chấm điểm khách quan dựa trên dữ liệu thực tế, KHÔNG copy điểm mẫu):
1. **Pronunciation (Phát âm)**: Dựa trên độ chính xác ngữ âm, việc dùng đúng từ vựng và ít bị vấp.
2. **Fluency (Độ trôi chảy)**: Đánh giá dựa trên độ dài và số lượng từ trong bài nói thực tế.
   - Dưới 10 từ: tối đa 60.0 điểm.
   - Từ 10 - 25 từ: 65.0 - 80.0 điểm.
   - Từ 25 - 50 từ: 80.0 - 92.0 điểm.
   - Trên 50 từ và mạch lạc: 93.0 - 100.0 điểm.
3. **Naturalness (Độ tự nhiên & Ngữ pháp)**: Đánh giá cấu trúc câu và phát hiện các lối diễn đạt gượng gạo (Vinglish). Mỗi lỗi ngữ pháp/Vinglish trừ 3 - 5 điểm.
4. **Overall Score**: Điểm tổng hợp tính theo trọng số = (Pronunciation * 0.35) + (Fluency * 0.35) + (Naturalness * 0.3).

BẮT BUỘC trả về duy nhất một khối JSON hợp lệ theo cấu trúc sau (không kèm markdown ngoài khối json):
```json
{{
  "overall_score": 0.0,
  "pronunciation_score": 0.0,
  "fluency_score": 0.0,
  "naturalness_score": 0.0,
  "expression_improvements": [
    {{
      "original_phrase": "cụm từ học sinh dùng chưa tự nhiên",
      "improved_phrase": "cách diễn đạt tự nhiên hơn của người bản xứ",
      "explanation": "giải thích ngắn gọn bằng tiếng Việt vì sao nên nói như vậy"
    }}
  ],
  "native_full_response_rephrasing": "Toàn bộ bài nói được viết lại một cách trôi chảy, tự nhiên và chuẩn văn phong bản xứ",
  "general_actionable_tips": [
    "Lời khuyên cụ thể để học sinh cải thiện ngữ điệu, từ vựng hoặc cấu trúc câu"
  ]
}}
```"""
