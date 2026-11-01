"""
Prompt Builder Module
Đóng gói các mẫu Prompt kỹ thuật (Prompt Engineering) cho các tác vụ AI:
1. Giải thích lỗi sai (Explain Error)
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercise)
"""

from typing import Optional
from models.quiz_models import Question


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
    def build_generate_quiz_prompt(
        node_id: str,
        node_name: str,
        count: int = 5,
        weakness_score: float = 5.0,
    ) -> str:
        """
        Tạo prompt yêu cầu LLM sinh ra `count` câu hỏi trắc nghiệm tiếng Anh
        theo chuẩn JSON Schema nghiêm ngặt cho một chủ đề kiến thức cụ thể.
        """
        # Điều chỉnh độ khó theo mức độ hổng kiến thức (weakness_score thang 0 - 10)
        if weakness_score >= 7.0:
            difficulty_note = "Học sinh đang bị hổng kiến thức nặng (điểm yếu cao). Hãy ưu tiên các câu hỏi ở mức độ Nhận biết và Thông hiểu cơ bản (Difficulty 1), câu văn rõ ràng, có dấu hiệu nhận biết trực quan."
        elif weakness_score <= 3.5:
            difficulty_note = "Học sinh đã nắm khá vững kiến thức cơ bản. Hãy đưa ra các câu hỏi ở mức Vận dụng (Difficulty 2 và 3), có thể kết hợp các trường hợp ngoại lệ hoặc ngữ cảnh nâng cao nhẹ."
        else:
            difficulty_note = "Học sinh đang ở mức trung bình (Difficulty 1 và 2). Hãy cân bằng giữa câu nhận biết cấu trúc và câu áp dụng trong ngữ cảnh thực tế."

        prompt = f"""Bạn là một chuyên gia khảo thí và biên soạn đề thi tiếng Anh chuẩn quốc tế.
Nhiệm vụ của bạn là biên soạn chính xác {count} câu hỏi trắc nghiệm tiếng Anh 4 lựa chọn (A, B, C, D) cho chủ đề ngữ pháp sau:
- **Mã chủ đề**: {node_id}
- **Tên chủ đề**: {node_name}
- **Định hướng độ khó**: {difficulty_note}

### QUY TẮC BẮT BUỘC VỀ NỘI DUNG:
1. Mỗi câu hỏi phải có chỗ trống '___' hoặc yêu cầu chọn từ/cụm từ đúng để hoàn chỉnh câu.
2. Phải có ĐỦ 4 lựa chọn A, B, C, D riêng biệt, không trùng lặp, trong đó duy nhất 1 lựa chọn là đúng.
3. Các phương án nhiễu (distractors) phải hợp lý, phản ánh đúng các lỗi sai phổ biến mà người học tiếng Anh hay mắc phải.
4. Lời giải thích (explanation) phải viết bằng tiếng Việt rõ ràng, ngắn gọn, nêu rõ lý do chọn đáp án đúng.

### ĐỊNH DẠNG ĐẦU RA BẮT BUỘC:
Bạn PHẢI trả về duy nhất một mảng JSON (JSON array) hợp lệ, TUYỆT ĐỐI KHÔNG kèm theo lời giải thích, không có thẻ markdown ngoài json.
Cấu trúc JSON Schema cho từng câu hỏi:
[
  {{
    "content": "Nội dung câu hỏi tiếng Anh với chỗ trống ___",
    "options": {{
      "A": "Nội dung phương án A",
      "B": "Nội dung phương án B",
      "C": "Nội dung phương án C",
      "D": "Nội dung phương án D"
    }},
    "correct_option": "A",
    "difficulty": 1,
    "explanation": "Giải thích ngắn gọn bằng tiếng Việt vì sao phương án đó đúng."
  }}
]
"""
        return prompt.strip()

