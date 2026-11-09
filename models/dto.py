"""
Data Transfer Objects (DTO) Module
Định nghĩa các đối tượng trung gian dùng để truyền tải dữ liệu giữa các tầng:
UI <-> Controller <-> Service <-> External AI Adapter.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generic, List, Optional, TypeVar

T = TypeVar("T")


@dataclass
class ServiceResponse(Generic[T]):
    """
    Chuẩn hóa kết quả trả về từ Controller/Service lên Presentation Layer (Streamlit UI).
    Giúp giao diện luôn nhận diện được trạng thái thành công/thất bại thống nhất.
    """
    success: bool
    data: Optional[T] = None
    message: str = ""
    error_code: Optional[str] = None
    details: Optional[Any] = None

    @classmethod
    def ok(cls, data: T, message: str = "Thao tác thành công") -> ServiceResponse[T]:
        """Tạo phản hồi thành công kèm dữ liệu"""
        return cls(success=True, data=data, message=message)

    @classmethod
    def fail(cls, message: str, error_code: str = "INTERNAL_ERROR", details: Optional[Any] = None) -> ServiceResponse[T]:
        """Tạo phản hồi thất bại kèm thông báo lỗi và mã lỗi"""
        return cls(success=False, data=None, message=message, error_code=error_code, details=details)


@dataclass(frozen=True)
class LLMResponse:
    """
    Đóng gói phản hồi thô nhận được từ nhà cung cấp LLM API (Gemini / OpenAI / Mock).
    """
    raw_text: str
    model_name: str
    latency_ms: int
    success: bool
    error_message: Optional[str] = None


@dataclass
class ChatResponseDTO:
    """
    Phản hồi từ Chatbot hỏi đáp 1-1 với Gia sư AI (Dify / LLM).
    """
    answer: str
    conversation_id: str
    latency_ms: int = 0
    message_id: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer": self.answer,
            "conversation_id": self.conversation_id,
            "latency_ms": self.latency_ms,
            "message_id": self.message_id,
            "success": self.success,
            "error_message": self.error_message,
        }


@dataclass
class ExplanationResult:
    """
    Kết quả giải thích lỗi sai cá nhân hóa trả về cho học sinh (Tính năng Explain Error).
    Hỗ trợ cả error_type và advice từ Dify Chatbot.
    """
    question_id: int
    selected_option: str
    correct_option: str
    explanation_text: str
    is_ai_generated: bool
    log_code: Optional[str] = None
    error_type: Optional[str] = None
    advice: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_id": self.question_id,
            "selected_option": self.selected_option,
            "correct_option": self.correct_option,
            "explanation_text": self.explanation_text,
            "is_ai_generated": self.is_ai_generated,
            "log_code": self.log_code,
            "error_type": self.error_type,
            "advice": self.advice,
        }


@dataclass
class QuizGradingResult:
    """
    Kết quả chấm điểm chi tiết một bài kiểm tra / bài ôn tập trắc nghiệm.
    """
    session_id: int
    total_questions: int
    correct_count: int
    score_percentage: float
    question_results: List[Dict[str, Any]] = field(default_factory=list)
    node_id: Optional[str] = None
    previous_weakness: Optional[float] = None
    new_weakness: Optional[float] = None
    unlocked_nodes: List[str] = field(default_factory=list)

    @property
    def is_passed(self) -> bool:
        """Đạt chuẩn nếu tỷ lệ đúng >= 70%"""
        return self.score_percentage >= 70.0


@dataclass
class DiagnosticSummary:
    """
    Tổng hợp kết quả sau khi hoàn thành bài Kiểm tra Khảo sát Đầu vào (Diagnostic Test).
    """
    user_id: int
    session_id: int
    total_questions: int
    correct_count: int
    score_percentage: float
    node_weakness_map: Dict[str, float] = field(default_factory=dict)
    weak_nodes: List[str] = field(default_factory=list)
    mastered_nodes: List[str] = field(default_factory=list)
    suggested_focus_node: Optional[str] = None


@dataclass(frozen=True)
class GeneratedQuestionDTO:
    """
    DTO câu hỏi trắc nghiệm do AI sinh ra, đã qua kiểm chứng (Validation).
    Dùng để chuyển đổi thành Question Entity trước khi ghi vào Database.
    """
    content: str
    options: Dict[str, str]
    correct_option: str
    explanation: str
    difficulty: int = 1
