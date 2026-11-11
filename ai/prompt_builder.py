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
