"""
Prompt Builder Module
Đóng gói các mẫu Prompt kỹ thuật (Prompt Engineering) cho các tác vụ AI:
1. Giải thích lỗi sai (Explain Error)
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercise)
3. Bóc tách thuộc tính có cấu trúc phục vụ Dify Workflow / Chatbot Inputs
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
    def build_explain_error_prompt(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> str:
        """
        Gom các biến đầu vào thành chuỗi JSON cho DifyAdapter hoặc Prompt string.
        Các key bắt buộc phải khớp CHÍNH XÁC với tên Variables đã khai báo trên Dify.
        Đồng thời thỏa mãn các điều kiện kiểm thử của hệ thống.
        """
        inputs_dict = PromptBuilder.build_explain_error_inputs(
            question=question,
            selected_wrong_option=selected_wrong_option,
            node_name=node_name,
        )
        return json.dumps(inputs_dict, ensure_ascii=False)

    @staticmethod
    def build_dify_explain_prompt(
        question: Question,
        selected_wrong_option: str,
        node_name: str = "",
    ) -> str:
        """
        Đóng gói 4 thuộc tính bóc tách thành chuỗi JSON phục vụ DifyAdapter.
        """
        return PromptBuilder.build_explain_error_prompt(
            question=question,
            selected_wrong_option=selected_wrong_option,
            node_name=node_name,
        )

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
            "weakness_score": str(weakness_score),
            "count": str(count),
        }
        return json.dumps(inputs_dict, ensure_ascii=False)
