"""
Reading Comprehension Service Module (Module Reading)
Cung cấp nghiệp vụ đọc hiểu tiếng Anh theo phương thức mới:
1. Truy cập và quản lý các bài đọc hiểu IELTS chuẩn hóa có sẵn (Reading Bank).
2. Chấm điểm tự động và tức thì dựa trên bộ đáp án có sẵn (Deterministic Grading).
3. Sử dụng Gia sư AI để phân tích chuyên sâu lỗi sai của học sinh, trích dẫn minh chứng từ bài đọc,
   và mở rộng kiến thức ngữ pháp/từ vựng/kỹ năng làm bài (AI Error Analysis & Knowledge Explanation).
4. Hỗ trợ hỏi đáp tự do 1-1 với Gia sư AI về bài đọc đang học.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

from ai.adapters import LLMApiAdapter, get_llm_adapter
from models.reading_models import (
    ReadingExplanationResult,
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
    Phương thức hoạt động:
    - Học viên làm bài đọc có sẵn trong ngân hàng đề (truy vấn từ MySQL qua ReadingRepository, fallback file JSON).
    - Hệ thống chấm điểm trực tiếp dựa trên đáp án có sẵn.
    - Học viên yêu cầu Gia sư AI phân tích lỗi sai, giải thích dẫn chứng và củng cố kiến thức.
    """

    def __init__(
        self,
        reading_repo: Optional[Any] = None,
        llm_adapter: Optional[LLMApiAdapter] = None,
        bank_file_path: Optional[str] = None,
    ):
        # Tương thích nếu truyền llm_adapter ở vị trí đầu tiên
        if isinstance(reading_repo, LLMApiAdapter) and llm_adapter is None:
            self._reading_repo = None
            self._adapter = reading_repo
        else:
            self._reading_repo = reading_repo
            self._adapter = llm_adapter or get_llm_adapter()

        self._bank_file_path = bank_file_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data",
            "reading_bank.json",
        )
        self._passages: List[ReadingPassage] = []
        self._load_reading_bank()

    def _load_reading_bank(self) -> None:
        """Nạp danh sách các bài đọc IELTS mẫu từ CSDL MySQL (hoặc kho dữ liệu JSON dự phòng)."""
        # 1. Thử nạp từ MySQL thông qua reading_repo
        if self._reading_repo is not None and hasattr(self._reading_repo, "get_all_passages"):
            try:
                db_passages = self._reading_repo.get_all_passages()
                if db_passages:
                    self._passages = db_passages
                    logger.info(f"Đã nạp {len(self._passages)} bài đọc IELTS từ CSDL MySQL.")
                    return
            except Exception as exc:
                logger.warning(f"Không thể truy vấn bài đọc từ MySQL, chuyển sang đọc file JSON: {exc}")

        # 2. Fallback sang file JSON cục bộ
        if not os.path.exists(self._bank_file_path):
            logger.warning(f"Không tìm thấy file ngân hàng bài đọc: {self._bank_file_path}")
            return

        try:
            with open(self._bank_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._passages = [ReadingPassage.from_dict(item) for item in data]
                logger.info(f"Đã nạp {len(self._passages)} bài đọc IELTS vào hệ thống từ JSON.")
        except Exception as exc:
            logger.error(f"Lỗi khi đọc file reading_bank.json: {exc}")

    # =========================================================================
    # 1. TRUY CẬP BÀI ĐỌC HIỂU (PASSAGE RETRIEVAL)
    # =========================================================================

    def get_all_passages(self) -> List[ReadingPassage]:
        """Lấy danh sách tất cả các bài đọc có sẵn trong hệ thống."""
        if self._reading_repo is not None and hasattr(self._reading_repo, "get_all_passages"):
            try:
                db_passages = self._reading_repo.get_all_passages()
                if db_passages:
                    return db_passages
            except Exception as exc:
                logger.warning(f"Lỗi khi lấy danh sách bài đọc từ repo: {exc}")
        return self._passages

    def get_all_fallback_passages(self) -> List[ReadingPassage]:
        """Tương thích ngược: lấy danh sách các bài đọc có sẵn."""
        return self.get_all_passages()

    def get_passage_by_id(self, passage_id: str) -> Optional[ReadingPassage]:
        """Tìm chi tiết một bài đọc và bộ câu hỏi đi kèm theo ID."""
        if self._reading_repo is not None and hasattr(self._reading_repo, "get_passage_by_id"):
            try:
                passage = self._reading_repo.get_passage_by_id(passage_id)
                if passage:
                    return passage
            except Exception as exc:
                logger.warning(f"Lỗi khi lấy chi tiết bài đọc từ repo: {exc}")

        for p in self._passages:
            if p.id == passage_id:
                return p
        return None


    # =========================================================================
    # 2. CHẤM ĐIỂM DỰA TRÊN ĐÁP ÁN CÓ SẴN (DETERMINISTIC GRADING)
    # =========================================================================

    def grade_reading(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
    ) -> ReadingGradingResult:
        """
        Chấm điểm bài đọc hiểu dựa trên bộ đáp án đúng có sẵn của từng câu hỏi.
        - Không phụ thuộc vào AI trong bước chấm điểm (chính xác 100%, tức thì, không độ trễ).
        - Đối chiếu đáp án của học viên với `correct_option`.
        - Tính điểm thang 10, tỷ lệ phần trăm chính xác, tổng hợp chi tiết từng câu và ghi nhận thời gian làm bài.
        """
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
                summary_feedback="Bài đọc hiện chưa có câu hỏi nào để chấm điểm.",
                time_taken_seconds=time_taken_seconds,
            )

        correct_count = 0
        details: List[ReadingQuestionResult] = []

        for q in passage.questions:
            raw_ans = user_answers.get(q.id, "")
            user_ans = str(raw_ans).upper().strip() if raw_ans else ""
            is_correct = bool(user_ans and user_ans == q.correct_option.upper().strip())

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
                    ai_explanation=None,
                )
            )

        percentage = round((correct_count / total) * 100, 1)
        score_10 = round((correct_count / total) * 10.0, 1)

        summary_msg = self._build_quick_summary_feedback(correct_count, total, score_10)

        return ReadingGradingResult(
            passage_id=passage.id,
            passage_title=passage.title,
            total_questions=total,
            correct_count=correct_count,
            score_10=score_10,
            percentage=percentage,
            details=details,
            summary_feedback=summary_msg,
            time_taken_seconds=time_taken_seconds,
        )

    @staticmethod
    def _build_quick_summary_feedback(correct: int, total: int, score_10: float) -> str:
        if score_10 >= 8.5:
            return f"Xuất sắc! Bạn đạt {score_10}/10 ({correct}/{total} câu). Kỹ năng đọc hiểu và phân tích thông tin rất tốt."
        elif score_10 >= 6.5:
            return f"Khá tốt! Bạn đạt {score_10}/10 ({correct}/{total} câu). Hãy xem AI giải thích các câu làm sai để củng cố kỹ năng."
        elif score_10 >= 5.0:
            return f"Bạn đạt {score_10}/10 ({correct}/{total} câu). Bạn cần chú ý kỹ hơn các từ khóa paraphrase và bẫy trong bài đọc."
        else:
            return f"Bạn đạt {score_10}/10 ({correct}/{total} câu). Hãy đọc kỹ bài giải thích chi tiết từ Gia sư AI để nắm vững kiến thức nhé!"

    # =========================================================================
    # 3. GIA SƯ AI GIẢI THÍCH LỖI SAI VÀ MỞ RỘNG KIẾN THỨC
    # =========================================================================

    def explain_question_with_ai(
        self,
        passage: ReadingPassage,
        question_id: str,
        user_answer: str,
        user_id: str = "student_01",
    ) -> ReadingExplanationResult:
        """
        Nhờ Gia sư AI phân tích chuyên sâu cho một câu hỏi cụ thể:
        1. Phân tích lỗi sai: Tại sao học sinh chọn phương án đó là sai (bẫy từ vựng, suy diễn quá đà, bẫy distractor).
        2. Dẫn chứng chính xác: Trích dẫn nguyên văn câu/đoạn văn trong bài chứng minh đáp án đúng.
        3. Kiến thức mở rộng: Từ vựng học thuật quan trọng, cấu trúc ngữ pháp then chốt, và mẹo đọc hiểu (Skimming/Scanning).
        """
        target_q: Optional[ReadingQuestion] = None
        for q in passage.questions:
            if q.id == question_id:
                target_q = q
                break

        if not target_q:
            raise ValueError(f"Không tìm thấy câu hỏi với ID '{question_id}' trong bài đọc '{passage.title}'.")

        clean_user_ans = (user_answer or "Chưa trả lời").upper().strip()
        correct_ans = target_q.correct_option.upper().strip()
        is_correct = clean_user_ans == correct_ans

        # Xây dựng prompt gửi cho Gia sư AI
        system_instruction = (
            "Bạn là Giảng viên IELTS Reading cao cấp và Gia sư Tiếng Anh AI sư phạm của PrepAI.\n"
            "Nhiệm vụ của bạn: Giúp học sinh hiểu sâu sắc bản chất câu hỏi đọc hiểu tiếng Anh, "
            "vạch rõ bẫy đề thi, phân tích vì sao học sinh chọn sai (nếu sai), trích dẫn dẫn chứng trực tiếp từ bài đọc, "
            "và giải thích các kiến thức ngữ pháp/từ vựng học thuật quan trọng.\n"
            "Văn phong: Thân thiện, khích lệ, rõ ràng, sư phạm chuẩn mực bằng tiếng Việt."
        )

        user_prompt = self._build_explanation_prompt(
            passage=passage,
            question=target_q,
            user_answer=clean_user_ans,
            is_correct=is_correct,
        )

        try:
            chat_res = self._adapter.call_api_chat(
                query=user_prompt,
                system_prompt=system_instruction,
                user_id=user_id,
                conversation_id=f"reading_expl_{passage.id}_{question_id}",
            )

            raw_ai_text = chat_res.answer.strip() if chat_res and chat_res.answer else ""
            if not raw_ai_text:
                raise AIServiceUnavailableError("Gia sư AI không trả về nội dung giải thích.")

            # Bóc tách các phần từ phản hồi của AI
            parsed_result = self._parse_ai_explanation(
                ai_text=raw_ai_text,
                question=target_q,
                user_answer=clean_user_ans,
                is_correct=is_correct,
            )
            return parsed_result

        except Exception as exc:
            logger.warning(f"Lỗi khi gọi AI giải thích ({type(exc).__name__}: {exc}). Sử dụng giải thích dự phòng.")
            # Fallback an toàn: Sử dụng lời giải thích & dẫn chứng có sẵn trong ngân hàng đề
            return self._build_fallback_explanation(
                question=target_q,
                user_answer=clean_user_ans,
                is_correct=is_correct,
            )

    def _build_explanation_prompt(
        self,
        passage: ReadingPassage,
        question: ReadingQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> str:
        """Tạo prompt chi tiết yêu cầu AI phân tích lỗi sai và mở rộng kiến thức."""
        options_text = "\n".join([f"  {k}. {v}" for k, v in question.options.items()])

        status_text = (
            f"Học sinh đã chọn ĐÚNG: Phương án {user_answer}"
            if is_correct
            else f"Học sinh đã chọn SAI: Phương án {user_answer} (Đáp án đúng là: {question.correct_option})"
        )

        return f"""[BÀI ĐỌC TIẾNG ANH]:
Tiêu đề: {passage.title}
Chủ đề: {passage.topic} | Trình độ: {passage.level}
Nội dung bài đọc:
\"\"\"
{passage.passage}
\"\"\"

[CÂU HỎI ĐỌC HIỂU]:
- Dạng câu hỏi: {question.type}
- Nội dung câu hỏi (Stem): {question.stem}
- Các phương án lựa chọn:
{options_text}
- Đáp án đúng chuẩn: {question.correct_option}
- Lời giải mẫu có sẵn: {question.explanation}

[KẾT QUẢ CỦA HỌC SINH]:
{status_text}

[YÊU CẦU PHÂN TÍCH TỪ GIA SƯ AI]:
Hãy trình bày lời giải thích theo 3 mục rõ ràng bằng Markdown:
1. **🔍 Phân tích Lỗi sai & Tư duy chọn đáp án**:
   - Nếu học sinh chọn sai: Chỉ rõ bẫy trong phương án học sinh chọn (ví dụ: bẫy từ vựng đồng nghĩa giả, suy diễn ngoài bài, đảo ngược ý nghĩa).
   - Nếu học sinh chọn đúng: Khen ngợi và củng cố tư duy loại trừ/tìm manh mối chính xác.
2. **📌 Trích dẫn Dẫn chứng từ Bài đọc**:
   - Trích dẫn chính xác nguyên văn câu/đoạn tiếng Anh trong bài đọc chứng minh vì sao đáp án {question.correct_option} là đúng.
   - Dịch nghĩa câu dẫn chứng đó sang tiếng Việt.
3. **💡 Kiến thức Mở rộng & Kỹ năng Đọc hiểu**:
   - Liệt kê 2-3 từ vựng học thuật quan trọng (kèm nghĩa tiếng Việt và cách dùng).
   - Chỉ ra kỹ năng đọc hữu ích áp dụng cho câu này (Scanning từ khóa, nhận biết Paraphrase, Skimming)."""

    def _parse_ai_explanation(
        self,
        ai_text: str,
        question: ReadingQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> ReadingExplanationResult:
        """Bóc tách phản hồi của AI thành các trường cấu trúc rõ ràng."""
        full_text = ai_text.strip()

        # Bóc tách phần 1: Phân tích lỗi sai
        error_part = ""
        evidence_part = ""
        knowledge_part = ""

        # Dùng regex linh hoạt để nhận diện các đề mục
        sec1_match = re.search(r"(?:1\.|###?\s*🔍?\s*Phân tích).*?(?=(?:2\.|###?\s*📌?\s*Trích dẫn|$))", full_text, re.DOTALL | re.IGNORECASE)
        sec2_match = re.search(r"(?:2\.|###?\s*📌?\s*Trích dẫn).*?(?=(?:3\.|###?\s*💡?\s*Kiến thức|$))", full_text, re.DOTALL | re.IGNORECASE)
        sec3_match = re.search(r"(?:3\.|###?\s*💡?\s*Kiến thức).*?$", full_text, re.DOTALL | re.IGNORECASE)

        if sec1_match:
            error_part = sec1_match.group(0).strip()
        if sec2_match:
            evidence_part = sec2_match.group(0).strip()
        if sec3_match:
            knowledge_part = sec3_match.group(0).strip()

        if not error_part and not evidence_part:
            # Nếu AI không format đúng 3 mục, dùng toàn bộ phản hồi
            error_part = full_text
            evidence_part = f"Dẫn chứng gốc: {question.explanation}"
            knowledge_part = "Xem thêm từ vựng và ngữ cảnh trong bài đọc."

        return ReadingExplanationResult(
            question_id=question.id,
            is_correct=is_correct,
            user_answer=user_answer,
            correct_answer=question.correct_option,
            error_analysis=error_part,
            evidence_quote=evidence_part,
            knowledge_points=knowledge_part,
            full_explanation=full_text,
        )

    def _build_fallback_explanation(
        self,
        question: ReadingQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> ReadingExplanationResult:
        """Xây dựng kết quả giải thích offline dựa trên lời giải có sẵn khi AI không khả dụng."""
        status_msg = "Chính xác! Bạn đã tìm đúng thông tin trong bài." if is_correct else f"Chưa chính xác. Bạn đã chọn {user_answer}, trong khi đáp án đúng là {question.correct_option}."
        
        fallback_text = f"""### 🔍 Phân tích Lời giải:
{status_msg}

### 📌 Dẫn chứng & Giải thích:
{question.explanation}

### 💡 Lưu ý Kiến thức:
Hãy chú ý các từ khóa then chốt trong câu hỏi và so chiếu với đoạn văn chứa manh mối ở trên để tránh các bẫy suy diễn."""

        return ReadingExplanationResult(
            question_id=question.id,
            is_correct=is_correct,
            user_answer=user_answer,
            correct_answer=question.correct_option,
            error_analysis=status_msg,
            evidence_quote=question.explanation,
            knowledge_points="Tập trung vào kỹ năng gạch chân từ khóa (Keyword spotting) và đối chiếu thông tin nguyên văn.",
            full_explanation=fallback_text,
        )

    # =========================================================================
    # 4. HỎI ĐÁP TỰ DO 1-1 VỚI GIA SƯ AI VỀ BÀI ĐỌC
    # =========================================================================

    def ask_ai_about_passage(
        self,
        passage: ReadingPassage,
        user_query: str,
        user_id: str = "student_01",
        conversation_id: Optional[str] = None,
    ) -> str:
        """
        Cho phép học viên trò chuyện, đặt câu hỏi tự do với Gia sư AI về bài đọc
        (ví dụ: dịch một đoạn, giải thích một từ vựng, phân tích ngữ pháp một câu khó).
        """
        clean_query = user_query.strip()
        if not clean_query:
            return "Bạn hãy nhập câu hỏi về bài đọc để Gia sư AI giải đáp nhé!"

        system_instruction = (
            "Bạn là Gia sư Tiếng Anh AI cá nhân của PrepAI.\n"
            f"Học viên đang học bài đọc: \"{passage.title}\" (Chủ đề: {passage.topic}).\n"
            "Dưới đây là toàn văn bài đọc để bạn tham chiếu:\n"
            f"\"\"\"\n{passage.passage}\n\"\"\"\n\n"
            "Nhiệm vụ: Trả lời câu hỏi của học sinh ngắn gọn, nhiệt tình, dễ hiểu bằng tiếng Việt. "
            "Nếu học sinh hỏi về từ vựng, ngữ pháp hoặc câu trong bài đọc, hãy trích dẫn và phân tích chi tiết."
        )

        conv_id = conversation_id or f"reading_chat_{passage.id}_{user_id}"

        try:
            chat_res = self._adapter.call_api_chat(
                query=clean_query,
                system_prompt=system_instruction,
                user_id=user_id,
                conversation_id=conv_id,
            )
            return chat_res.answer if chat_res and chat_res.answer else "Gia sư AI chưa thể phản hồi ngay lúc này."
        except Exception as exc:
            logger.error(f"Lỗi khi học sinh hỏi đáp về bài đọc: {exc}")
            return f"Hiện tại kết nối AI đang gián đoạn ({str(exc)}). Bạn có thể xem lại lời giải thích có sẵn trong đề bài nhé!"


