"""
Quiz Domain Models Module
Định nghĩa các thực thể nghiệp vụ cốt lõi của khảo thí và tương tác AI:
Question, QuizAnswer, QuizSession, AIInteractionLog.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from models.base import BaseEntity
from models.enums import AIInteractionType, QuestionSource, QuizType, SessionStatus, ValidationStatus
from utils.exceptions import ValidationError


class Question(BaseEntity):
    """
    Thực thể Câu hỏi trắc nghiệm tiếng Anh 4 lựa chọn (A, B, C, D).
    Hỗ trợ cả câu hỏi tĩnh trong DB và câu hỏi do LLM tự động sinh ra.
    """

    def __init__(
        self,
        node_id: str,
        content: str,
        options: Dict[str, str],
        correct_option: str,
        static_explanation: str,
        question_id: Optional[int] = None,
        difficulty: int = 1,
        source_type: QuestionSource = QuestionSource.BANK_STATIC,
        is_active: bool = True,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.question_id: Optional[int] = question_id
        self.node_id: str = node_id.strip().upper()
        self.content: str = content.strip()
        # Chuẩn hóa các khóa của options về in hoa: "A", "B", "C", "D"
        self.options: Dict[str, str] = {k.strip().upper(): str(v).strip() for k, v in options.items()}
        self.correct_option: str = correct_option.strip().upper()
        self.static_explanation: str = static_explanation.strip()
        self.difficulty: int = difficulty
        self.source_type: QuestionSource = (
            QuestionSource(source_type) if isinstance(source_type, str) else source_type
        )
        self.is_active: bool = is_active

    def is_correct(self, selected_option: Optional[str]) -> bool:
        """
        Kiểm tra phương án học sinh chọn có trùng khớp với đáp án đúng hay không.
        Không phân biệt hoa thường và tự động loại bỏ khoảng trắng dư thừa.
        """
        if not selected_option:
            return False
        return selected_option.strip().upper() == self.correct_option

    def validate(self) -> bool:
        """Kiểm tra toàn vẹn dữ liệu câu hỏi"""
        if not self.node_id:
            raise ValidationError("Mã nút kiến thức (node_id) không được để trống.", field_name="node_id")

        if not self.content:
            raise ValidationError("Nội dung câu hỏi không được để trống.", field_name="content")

        required_options = {"A", "B", "C", "D"}
        if set(self.options.keys()) != required_options:
            raise ValidationError(
                f"Câu hỏi trắc nghiệm bắt buộc phải có đủ 4 lựa chọn A, B, C, D. Hiện có: {list(self.options.keys())}",
                field_name="options",
            )

        for opt_key, opt_text in self.options.items():
            if not opt_text:
                raise ValidationError(f"Nội dung phương án {opt_key} không được để trống.", field_name=f"options.{opt_key}")

        if self.correct_option not in required_options:
            raise ValidationError(
                f"Đáp án đúng phải là một trong các phương án (A, B, C, D), giá trị hiện tại: '{self.correct_option}'",
                field_name="correct_option",
            )

        if not (1 <= self.difficulty <= 3):
            raise ValidationError(f"Độ khó phải nằm trong khoảng từ 1 đến 3 (nhận được: {self.difficulty})", field_name="difficulty")

        if not self.static_explanation:
            raise ValidationError("Lời giải thích mặc định (static_explanation) không được để trống.", field_name="static_explanation")

        return True

    def to_dict(self, include_correct_answer: bool = True) -> Dict[str, Any]:
        """
        Chuyển đổi thành Dict.
        Tham số include_correct_answer = False khi trả về cho học sinh làm bài thi (chống lộ đề).
        """
        data: Dict[str, Any] = {
            "question_id": self.question_id,
            "node_id": self.node_id,
            "content": self.content,
            "options": self.options,
            "difficulty": self.difficulty,
            "source_type": self.source_type.value,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_correct_answer:
            data["correct_option"] = self.correct_option
            data["static_explanation"] = self.static_explanation
        return data


class QuizAnswer(BaseEntity):
    """
    Thực thể ghi nhận câu trả lời của học sinh cho từng câu hỏi trong phiên thi.
    Lưu vết phương án chọn, kết quả đúng/sai và lời giải thích AI cá nhân hóa.
    """

    def __init__(
        self,
        session_id: int,
        question_id: int,
        question_order: int = 1,
        selected_option: Optional[str] = None,
        is_correct: bool = False,
        ai_explanation: Optional[str] = None,
        answer_id: Optional[int] = None,
        answered_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.answer_id: Optional[int] = answer_id
        self.session_id: int = session_id
        self.question_id: int = question_id
        self.question_order: int = question_order
        self.selected_option: Optional[str] = selected_option.strip().upper() if selected_option else None
        self.is_correct: bool = is_correct
        self.ai_explanation: Optional[str] = ai_explanation
        self.answered_at: Optional[datetime] = answered_at or datetime.now()

    def record_choice(self, selected_option: str, is_correct: bool) -> None:
        """Ghi nhận lựa chọn của học sinh và đánh giá đúng/sai"""
        self.selected_option = selected_option.strip().upper()
        self.is_correct = is_correct
        self.answered_at = datetime.now()
        self.mark_updated()

    def set_ai_explanation(self, explanation: str) -> None:
        """Gán nội dung giải thích lỗi sai do GenAI cung cấp"""
        self.ai_explanation = explanation
        self.mark_updated()

    def validate(self) -> bool:
        if self.session_id <= 0:
            raise ValidationError("session_id phải là số nguyên dương.", field_name="session_id")
        if self.question_id <= 0:
            raise ValidationError("question_id phải là số nguyên dương.", field_name="question_id")
        if self.selected_option is not None and self.selected_option not in {"A", "B", "C", "D"}:
            raise ValidationError(
                f"Phương án đã chọn không hợp lệ: '{self.selected_option}'. Bắt buộc thuộc (A, B, C, D).",
                field_name="selected_option",
            )
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer_id": self.answer_id,
            "session_id": self.session_id,
            "question_id": self.question_id,
            "question_order": self.question_order,
            "selected_option": self.selected_option,
            "is_correct": self.is_correct,
            "ai_explanation": self.ai_explanation,
            "answered_at": self.answered_at.isoformat() if self.answered_at else None,
        }


class QuizSession(BaseEntity):
    """
    Thực thể Phiên làm bài kiểm tra hoặc bài tập trắc nghiệm.
    Quản lý danh sách câu hỏi, câu trả lời, trạng thái và tổng điểm bài làm.
    """

    def __init__(
        self,
        user_id: int,
        quiz_type: QuizType,
        total_questions: int,
        session_id: Optional[int] = None,
        target_node_id: Optional[str] = None,
        status: SessionStatus = SessionStatus.IN_PROGRESS,
        correct_count: int = 0,
        score_percentage: float = 0.0,
        questions: Optional[List[Question]] = None,
        answers: Optional[List[QuizAnswer]] = None,
        started_at: Optional[datetime] = None,
        submitted_at: Optional[datetime] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.session_id: Optional[int] = session_id
        self.user_id: int = user_id
        self.quiz_type: QuizType = QuizType(quiz_type) if isinstance(quiz_type, str) else quiz_type
        self.target_node_id: Optional[str] = target_node_id.strip().upper() if target_node_id else None
        self.status: SessionStatus = SessionStatus(status) if isinstance(status, str) else status
        self.total_questions: int = total_questions
        self.correct_count: int = correct_count
        self.score_percentage: float = score_percentage
        self.questions: List[Question] = questions if questions is not None else []
        self.answers: List[QuizAnswer] = answers if answers is not None else []
        self.started_at: datetime = started_at or datetime.now()
        self.submitted_at: Optional[datetime] = submitted_at

    @property
    def node_id(self) -> Optional[str]:
        """Thuộc tính alias tương thích ngược với target_node_id"""
        return self.target_node_id

    @node_id.setter
    def node_id(self, value: Optional[str]) -> None:
        self.target_node_id = value.strip().upper() if value else None

    def calculate_score(self) -> float:
        """
        Tính toán tổng số câu đúng và tỷ lệ điểm phần trăm (0.00% - 100.00%).
        Cập nhật trực tiếp vào correct_count và score_percentage.
        """
        if not self.answers:
            self.correct_count = 0
            self.score_percentage = 0.0
            return 0.0

        self.correct_count = sum(1 for ans in self.answers if ans.is_correct)
        base_count = self.total_questions if self.total_questions > 0 else len(self.answers)
        self.score_percentage = round((self.correct_count / base_count) * 100.0, 2)
        return self.score_percentage

    def mark_completed(self) -> None:
        """Đánh dấu hoàn thành phiên thi, khóa nộp bài và ghi nhận thời gian nộp"""
        self.status = SessionStatus.COMPLETED
        self.submitted_at = datetime.now()
        self.calculate_score()
        self.mark_updated()

    def add_answer(self, answer: QuizAnswer) -> None:
        """Thêm câu trả lời vào phiên thi"""
        self.answers.append(answer)
        self.mark_updated()

    def validate(self) -> bool:
        if self.user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")
        if self.total_questions <= 0:
            raise ValidationError("total_questions phải lớn hơn 0.", field_name="total_questions")
        if not (0 <= self.correct_count <= self.total_questions):
            raise ValidationError(
                f"correct_count ({self.correct_count}) không thể lớn hơn total_questions ({self.total_questions})",
                field_name="correct_count",
            )
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "quiz_type": self.quiz_type.value,
            "target_node_id": self.target_node_id,
            "status": self.status.value,
            "total_questions": self.total_questions,
            "correct_count": self.correct_count,
            "score_percentage": self.score_percentage,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "answers_count": len(self.answers),
        }


class AIInteractionLog(BaseEntity):
    """
    Thực thể Nhật ký tương tác AI (AI Usage Log - Phục vụ Sản phẩm 3).
    Ghi lại toàn bộ ngữ cảnh gọi prompt, kết quả raw, độ trễ và trạng thái kiểm chứng.
    """

    def __init__(
        self,
        log_code: str,
        interaction_type: AIInteractionType,
        model_name: str,
        prompt_text: str,
        validation_status: ValidationStatus,
        log_id: Optional[int] = None,
        user_id: Optional[int] = None,
        raw_response: Optional[str] = None,
        latency_ms: int = 0,
        notes: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        super().__init__(created_at=created_at, updated_at=updated_at)
        self.log_id: Optional[int] = log_id
        self.log_code: str = log_code.strip()
        self.user_id: Optional[int] = user_id
        self.interaction_type: AIInteractionType = (
            AIInteractionType(interaction_type) if isinstance(interaction_type, str) else interaction_type
        )
        self.model_name: str = model_name.strip()
        self.prompt_text: str = prompt_text
        self.raw_response: Optional[str] = raw_response
        self.validation_status: ValidationStatus = (
            ValidationStatus(validation_status) if isinstance(validation_status, str) else validation_status
        )
        self.latency_ms: int = latency_ms
        self.notes: Optional[str] = notes

    def validate(self) -> bool:
        if not self.log_code:
            raise ValidationError("Mã nhật ký log_code (VD: AI-0001) không được để trống.", field_name="log_code")
        if not self.prompt_text:
            raise ValidationError("Nội dung prompt_text không được để trống.", field_name="prompt_text")
        if not self.model_name:
            raise ValidationError("Tên model_name không được để trống.", field_name="model_name")
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log_id": self.log_id,
            "log_code": self.log_code,
            "user_id": self.user_id,
            "interaction_type": self.interaction_type.value,
            "model_name": self.model_name,
            "prompt_text": self.prompt_text,
            "raw_response": self.raw_response,
            "validation_status": self.validation_status.value,
            "latency_ms": self.latency_ms,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

