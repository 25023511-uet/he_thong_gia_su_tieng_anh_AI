"""
Data Transfer Objects (DTO) Module
Định nghĩa các đối tượng trung gian dùng để truyền tải dữ liệu giữa các tầng:
UI <-> Controller <-> Service <-> External AI Adapter.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generic, List, Optional, TypeVar

from models.enums import SpeakingPracticeMode, WordPronunciationStatus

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

    @property
    def answer(self) -> str:
        """Tương thích với ChatResponseDTO.answer"""
        return self.raw_text

    @property
    def conversation_id(self) -> str:
        """Tương thích với ChatResponseDTO.conversation_id"""
        return self.error_message or ""


@dataclass
class ChatResponseDTO:
    """
    Phản hồi từ Chatbot hỏi đáp 1-1 với Gia sư AI (Gemini / Dify / OpenAI / Mock).
    """
    answer: str
    conversation_id: str = ""
    latency_ms: int = 0
    message_id: Optional[str] = None
    success: bool = True
    error_message: Optional[str] = None
    model_name: str = "gemini-2.5-flash"

    @property
    def raw_text(self) -> str:
        """Tương thích với LLMResponse.raw_text"""
        return self.answer

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer": self.answer,
            "conversation_id": self.conversation_id,
            "latency_ms": self.latency_ms,
            "message_id": self.message_id,
            "success": self.success,
            "error_message": self.error_message,
            "model_name": self.model_name,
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


@dataclass
class ChatMessageDTO:
    """
    DTO đại diện cho một tin nhắn trong hội thoại chatbot (multi-turn).
    role: "user" | "assistant"
    """
    role: str       # "user" hoặc "assistant"
    content: str

    def to_dict(self) -> Dict[str, Any]:
        return {"role": self.role, "content": self.content}


@dataclass
class ChatReplyResult:
    """
    Kết quả phản hồi từ AI Chatbot tư vấn hỗ trợ.
    """
    reply_text: str
    conversation_id: Optional[str]   # Dify conversation_id để tiếp tục hội thoại
    is_ai_generated: bool
    log_code: Optional[str] = None


@dataclass
class DashboardViewModel:
    """
    DTO tổng hợp dữ liệu cho DashboardView (Presentation Layer).
    Đóng gói thông tin học viên, đồ thị tri thức, bản đồ tiến độ điểm yếu,
    lộ trình học tập thích ứng hiện tại và các chỉ số thống kê tổng hợp.
    """
    user_id: int
    target_node_id: str
    focus_node_id: str
    knowledge_graph: Optional[Any] = None
    progress_map: Dict[str, Any] = field(default_factory=dict)
    learning_path: Optional[Any] = None
    mastery_percent_map: Dict[str, int] = field(default_factory=dict)
    average_mastery_pct: int = 0
    mastered_count: int = 0
    in_progress_count: int = 0
    locked_count: int = 0
    decision_message: str = ""
    is_target_unlocked: bool = False
    recent_history: List[Any] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "target_node_id": self.target_node_id,
            "focus_node_id": self.focus_node_id,
            "average_mastery_pct": self.average_mastery_pct,
            "mastered_count": self.mastered_count,
            "in_progress_count": self.in_progress_count,
            "locked_count": self.locked_count,
            "is_target_unlocked": self.is_target_unlocked,
            "decision_message": self.decision_message,
        }


@dataclass(frozen=True)
class SpeechTranscriptionResult:
    """
    Kết quả gỡ băng từ giọng nói sang văn bản (STT).
    """
    transcript: str
    language: str = "en"
    duration_seconds: float = 0.0
    latency_ms: int = 0
    is_success: bool = True
    error_message: Optional[str] = None


@dataclass
class WordPronunciationDTO:
    """
    Phân tích phát âm chi tiết cho từng từ trong chế độ Read-Aloud.
    """
    word: str
    expected_word: str
    status: WordPronunciationStatus
    ipa_phonetic: str = ""
    tip: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "word": self.word,
            "expected_word": self.expected_word,
            "status": self.status.value,
            "ipa_phonetic": self.ipa_phonetic,
            "tip": self.tip,
        }


@dataclass
class NaturalExpressionImprovementDTO:
    """
    Gợi ý sửa lỗi diễn đạt gượng gạo/Vinglish thành câu tự nhiên chuẩn bản xứ.
    """
    original_expression: str
    native_rephrasing: str
    explanation: str
    grammar_context: str = ""

    @property
    def original_phrase(self) -> str:
        return self.original_expression

    @property
    def improved_phrase(self) -> str:
        return self.native_rephrasing

    def to_dict(self) -> Dict[str, Any]:
        return {
            "original_expression": self.original_expression,
            "native_rephrasing": self.native_rephrasing,
            "explanation": self.explanation,
            "grammar_context": self.grammar_context,
            "original_phrase": self.original_expression,
            "improved_phrase": self.native_rephrasing,
        }


@dataclass
class SpeakingEvaluationResult:
    """
    Kết quả đánh giá bài nói tổng hợp từ Service (Module 2).
    """
    session_id: str
    user_id: int
    mode: SpeakingPracticeMode
    transcript_text: str
    overall_score: float
    pronunciation_score: float
    fluency_score: float
    naturalness_score: float
    word_breakdown: List[WordPronunciationDTO] = field(default_factory=list)
    expression_improvements: List[NaturalExpressionImprovementDTO] = field(default_factory=list)
    native_full_response_rephrasing: str = ""
    general_actionable_tips: List[str] = field(default_factory=list)
    latency_ms: int = 0
    speech_model: str = "mock"
    llm_model: str = "mock"
    log_code: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "mode": self.mode.value,
            "transcript_text": self.transcript_text,
            "overall_score": self.overall_score,
            "pronunciation_score": self.pronunciation_score,
            "fluency_score": self.fluency_score,
            "naturalness_score": self.naturalness_score,
            "word_breakdown": [w.to_dict() for w in self.word_breakdown],
            "expression_improvements": [e.to_dict() for e in self.expression_improvements],
            "native_full_response_rephrasing": self.native_full_response_rephrasing,
            "general_actionable_tips": self.general_actionable_tips,
            "latency_ms": self.latency_ms,
            "speech_model": self.speech_model,
            "llm_model": self.llm_model,
            "log_code": self.log_code,
        }
