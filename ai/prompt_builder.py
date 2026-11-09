"""
Prompt Builder Module
Đóng gói các mẫu Prompt kỹ thuật (Prompt Engineering) cho các tác vụ AI:
1. Giải thích lỗi sai (Explain Error)
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercise)
3. Hội thoại tư vấn hỗ trợ học tiếng Anh (Chatbot System Prompt)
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
            "weakness_score": str(weakness_score),  # Đã thêm str()
            "count": str(count)                     # Đã thêm str()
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
