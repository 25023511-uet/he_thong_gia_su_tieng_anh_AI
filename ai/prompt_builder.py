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
        Gom các biến đầu vào thành chuỗi JSON cho DifyAdapter.
        Các key bắt buộc phải khớp CHÍNH XÁC với tên Variables đã khai báo trên Dify.
        """
        wrong_opt = selected_wrong_option.strip().upper()
        correct_opt = question.correct_option.strip().upper()
        wrong_text = question.options.get(wrong_opt, "")
        correct_text = question.options.get(correct_opt, "")

        # Đóng gói dữ liệu vào Dictionary khớp với 4 biến trên Dify
        inputs_dict = {
            "question_content": question.content,
            "wrong_answer": f"{wrong_opt}. {wrong_text}",
            "correct_answer": f"{correct_opt}. {correct_text}",
            "node_name": node_name
        }
        
        # Trả về chuỗi JSON để Adapter bên ngoài tải vào payload gửi đi
        return json.dumps(inputs_dict, ensure_ascii=False)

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
