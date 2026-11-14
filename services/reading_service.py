"""
Reading Comprehension Service Module (Module Reading)
Cung cấp nghiệp vụ đọc hiểu tiếng Anh:
1. Nạp và quản lý 3 bài đọc mẫu dự phòng (IELTS Reading Fallback Bank).
2. Gọi LLM Adapter sinh câu hỏi đọc hiểu tự động từ đoạn văn bản tùy chọn (Custom Passage).
3. Chấm điểm bài đọc hiểu và giải thích chi tiết trích dẫn từ bài đọc.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Dict, List, Optional

from ai.adapters import LLMApiAdapter, get_llm_adapter
from models.reading_models import (
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestion,
    ReadingQuestionResult,
    ReadingQuestionType,
)
from utils.exceptions import AIServiceError, AIServiceUnavailableError

logger = logging.getLogger("PrepAI.ReadingService")


class ReadingService:
    """
    Dịch vụ quản lý Đọc hiểu (Reading Comprehension Service).
    Hỗ trợ chế độ Offline (3 bài đọc IELTS chuẩn) và chế độ AI sinh bài từ văn bản tùy chọn.
    """

    def __init__(
        self,
        llm_adapter: Optional[LLMApiAdapter] = None,
        bank_file_path: Optional[str] = None,
    ):
        self._adapter: LLMApiAdapter = llm_adapter or get_llm_adapter()
        self._bank_file_path = bank_file_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data",
            "reading_bank.json",
        )
        self._fallback_passages: List[ReadingPassage] = []
        self._load_fallback_bank()

    def _load_fallback_bank(self) -> None:
        """Nạp dữ liệu 3 bài đọc mẫu từ file JSON dự phòng."""
        if not os.path.exists(self._bank_file_path):
            logger.warning(f"Không tìm thấy file ngân hàng bài đọc: {self._bank_file_path}")
            return

        try:
            with open(self._bank_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._fallback_passages = [ReadingPassage.from_dict(item) for item in data]
                logger.info(f"Đã nạp {len(self._fallback_passages)} bài đọc IELTS dự phòng.")
        except Exception as exc:
            logger.error(f"Lỗi khi đọc file reading_bank.json: {exc}")

    def get_all_fallback_passages(self) -> List[ReadingPassage]:
        """Lấy danh sách tất cả các bài đọc mẫu có sẵn trong ngân hàng dự phòng."""
        return self._fallback_passages

    def get_passage_by_id(self, passage_id: str) -> Optional[ReadingPassage]:
        """Tìm bài đọc mẫu theo ID."""
        for p in self._fallback_passages:
            if p.id == passage_id:
                return p
        return None

    def generate_reading_exercise(
        self,
        passage_text: str,
        question_type: str = "MATCHING_HEADINGS",
        count: int = 5,
        level: str = "IELTS 6.5",
    ) -> ReadingPassage:
        """
        Sinh bài tập đọc hiểu tự động từ đoạn văn bản người dùng cung cấp qua LLM.
        Nếu mất mạng hoặc AI lỗi, tự động bốc 1 bài fallback tương ứng trong ngân hàng dự phòng.
        """
        clean_passage = passage_text.strip()
        if not clean_passage:
            # Nếu người dùng chưa nhập văn bản, trả về bài đọc đầu tiên trong ngân hàng
            return self._fallback_passages[0] if self._fallback_passages else ReadingPassage(
                id="empty",
                title="Vui lòng nhập đoạn văn",
                topic="Chung",
                level="Cơ bản",
                passage="",
            )

        prompt = self._build_reading_prompt(
            passage_text=clean_passage,
            question_type=question_type,
            count=count,
            level=level,
        )

        try:
            llm_response = self._adapter.call_api_generate_quiz(prompt)
            if not llm_response.success or not llm_response.raw_text:
                raise AIServiceUnavailableError("LLM không phản hồi nội dung bài đọc.")

            passage_obj = self._parse_ai_reading_response(
                raw_text=llm_response.raw_text,
                original_passage=clean_passage,
                question_type=question_type,
                level=level,
            )
            return passage_obj

        except Exception as exc:
            logger.warning(f"Lỗi sinh bài đọc từ AI ({type(exc).__name__}: {exc}). Kích hoạt Fallback.")
            # Tìm bài đọc dự phòng có dạng câu hỏi phù hợp nhất
            for p in self._fallback_passages:
                if question_type in p.supported_types:
                    return p
            return self._fallback_passages[0] if self._fallback_passages else ReadingPassage(
                id="fallback_default",
                title="Bài đọc dự phòng",
                topic="Tổng hợp",
                level=level,
                passage=clean_passage,
            )

    def _build_reading_prompt(
        self,
        passage_text: str,
        question_type: str,
        count: int,
        level: str,
    ) -> str:
        """Tạo prompt chuẩn hóa ép LLM trả về cấu trúc JSON câu hỏi đọc hiểu."""
        type_instructions = {
            "MATCHING_HEADINGS": (
                "Yêu cầu tạo dạng MATCHING HEADINGS: Nếu đoạn văn chưa chia đoạn A, B, C, hãy chia theo đoạn. "
                "Mỗi câu hỏi hỏi tiêu đề phù hợp cho một Paragraph cụ thể. "
                "options phải gồm 4 phương án tiêu đề A, B, C, D (ví dụ: 'i - ...', 'ii - ...')."
            ),
            "TRUE_FALSE_NOT_GIVEN": (
                "Yêu cầu tạo dạng TRUE / FALSE / NOT GIVEN: Mỗi câu hỏi đưa ra một mệnh đề khẳng định dựa trên bài đọc. "
                "options BẮT BUỘC chỉ có 3 phương án: {'A': 'TRUE', 'B': 'FALSE', 'C': 'NOT GIVEN'}. "
                "Đảm bảo có ít nhất 1 câu TRUE, 1 câu FALSE và 1 câu NOT GIVEN."
            ),
            "MULTIPLE_CHOICE": (
                "Yêu cầu tạo dạng MULTIPLE CHOICE 4 lựa chọn: Hỏi về Ý chính (Main Idea), Chi tiết (Detail), hoặc Từ vựng theo ngữ cảnh. "
                "options gồm 4 lựa chọn A, B, C, D."
            ),
            "MATCHING_INFORMATION": (
                "Yêu cầu tạo dạng MATCHING INFORMATION: Hỏi xem thông tin cụ thể nằm ở đoạn văn nào (Paragraph A, B, C, D...)."
            ),
        }

        specific_inst = type_instructions.get(
            question_type,
            "Tạo câu hỏi trắc nghiệm 4 lựa chọn A, B, C, D.",
        )

        return f"""Bạn là một Chuyên gia Khảo thí Tiếng Anh và Giảng viên IELTS Reading cao cấp.
Nhiệm vụ của bạn: Đọc kỹ đoạn văn bản dưới đây và tạo ra {count} câu hỏi đọc hiểu chuẩn khảo thí.

[THÔNG TIN BÀI ĐỌC]:
- Trình độ mục tiêu: {level}
- Dạng câu hỏi chính: {question_type}
- Hướng dẫn đặc thù cho dạng này: {specific_inst}

[NỘI DUNG ĐOẠN VĂN]:
{passage_text}

[QUY TẮC BẮT BUỘC]:
1. CHỈ TRẢ VỀ DUY NHẤT một chuỗi JSON hợp lệ (không kèm lời dẫn, không bọc markdown ```json nếu có thể).
2. 'correct_option' phải là một chữ cái in hoa ('A', 'B', 'C', hoặc 'D').
3. 'explanation' phải viết bằng tiếng Việt ngắn gọn, giải thích rõ ràng và TRÍCH DẪN câu chứa manh mối trong bài đọc chứng minh vì sao đáp án đó đúng.

[SCHEMA JSON]:
{{
  "title": "Tiêu đề tiếng Anh phù hợp cho bài đọc",
  "topic": "Chủ đề học thuật ngắn gọn",
  "questions": [
    {{
      "id": "q1",
      "type": "{question_type}",
      "stem": "Nội dung câu hỏi tiếng Anh...",
      "options": {{
        "A": "Phương án A",
        "B": "Phương án B",
        "C": "Phương án C",
        "D": "Phương án D"
      }},
      "correct_option": "A",
      "explanation": "Lời giải thích bằng tiếng Việt kèm trích dẫn câu trong bài đọc."
    }}
  ]
}}
"""

    def _parse_ai_reading_response(
        self,
        raw_text: str,
        original_passage: str,
        question_type: str,
        level: str,
    ) -> ReadingPassage:
        """Bóc tách và kiểm chứng phản hồi JSON từ LLM."""
        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE).strip()

        start_idx = cleaned.find("{")
        end_idx = cleaned.rfind("}")
        if start_idx != -1 and end_idx != -1:
            cleaned = cleaned[start_idx : end_idx + 1]

        data = json.loads(cleaned)
        title = data.get("title") or "Custom Reading Comprehension Passage"
        topic = data.get("topic") or "General Reading"
        questions_raw = data.get("questions") or []

        parsed_questions: List[ReadingQuestion] = []
        for idx, q_data in enumerate(questions_raw, start=1):
            qid = str(q_data.get("id") or f"ai_q_{idx}")
            q_stem = str(q_data.get("stem") or f"Question {idx}")
            raw_opts = q_data.get("options") or {}
            opts = {k.upper(): str(v) for k, v in raw_opts.items()}
            corr = str(q_data.get("correct_option") or "A").upper().strip()
            if corr not in opts and opts:
                corr = list(opts.keys())[0]

            expl = str(q_data.get("explanation") or "Dựa trên nội dung trong đoạn văn bản.")
            parsed_questions.append(
                ReadingQuestion(
                    id=qid,
                    type=question_type,
                    stem=q_stem,
                    options=opts,
                    correct_option=corr,
                    explanation=expl,
                )
            )

        if not parsed_questions:
            raise AIServiceError("LLM không sinh ra bất kỳ câu hỏi hợp lệ nào.")

        return ReadingPassage(
            id=f"ai_gen_{abs(hash(original_passage)) % 100000}",
            title=title,
            topic=topic,
            level=level,
            passage=original_passage,
            questions=parsed_questions,
            supported_types=[question_type],
            is_ai_generated=True,
        )

    def grade_reading(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
    ) -> ReadingGradingResult:
        """Chấm điểm bài đọc hiểu và tổng hợp kết quả chi tiết."""
        total = len(passage.questions)
        if total == 0:
            return ReadingGradingResult(
                passage_id=passage.id,
                passage_title=passage.title,
                total_questions=0,
                correct_count=0,
                score_10=0.0,
                percentage=0.0,
                details=[],
            )

        correct_count = 0
        details: List[ReadingQuestionResult] = []

        for q in passage.questions:
            user_ans = str(user_answers.get(q.id, "")).upper().strip()
            is_correct = user_ans == q.correct_option.upper().strip()
            if is_correct:
                correct_count += 1

            details.append(
                ReadingQuestionResult(
                    question_id=q.id,
                    stem=q.stem,
                    user_answer=user_ans or "Chưa trả lời",
                    correct_answer=q.correct_option,
                    is_correct=is_correct,
                    options=q.options,
                    explanation=q.explanation,
                )
            )

        percentage = round((correct_count / total) * 100, 1)
        score_10 = round((correct_count / total) * 10.0, 1)

        return ReadingGradingResult(
            passage_id=passage.id,
            passage_title=passage.title,
            total_questions=total,
            correct_count=correct_count,
            score_10=score_10,
            percentage=percentage,
            details=details,
        )
