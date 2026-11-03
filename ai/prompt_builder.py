"""
Prompt Builder Module
Đóng gói các mẫu Prompt kỹ thuật (Prompt Engineering) cho các tác vụ AI:
1. Giải thích lỗi sai (Explain Error)
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercise)
"""

from typing import Optional
from models.quiz_models import Question
import json


class PromptBuilder:
    """
    Xây dựng các câu nhắc (Prompts) chuẩn hóa, có cấu trúc chặt chẽ
    để tương tác hiệu quả với các Mô hình Ngôn ngữ Lớn (LLM).
    """

    @staticmethod
    def build_explain_error_prompt(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> str:
        """
        Tạo prompt yêu cầu Gia sư AI phân tích nguyên nhân học sinh chọn đáp án sai.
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
