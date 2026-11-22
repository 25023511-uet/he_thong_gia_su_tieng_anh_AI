"""
Reading Comprehension Models (Module Reading)
Định nghĩa các thực thể dữ liệu cho tính năng Luyện đọc hiểu tiếng Anh:
- Dạng câu hỏi (Matching Headings, True/False/Not Given, Multiple Choice, Matching Info, Matching Features)
- Câu hỏi đọc hiểu (ReadingQuestion)
- Bài đọc hiểu (ReadingPassage)
- Kết quả chấm điểm (ReadingGradingResult, ReadingQuestionResult)
- Kết quả AI giải thích lỗi sai & kiến thức (ReadingExplanationResult)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ReadingQuestionType(str, Enum):
    MATCHING_HEADINGS = "MATCHING_HEADINGS"
    TRUE_FALSE_NOT_GIVEN = "TRUE_FALSE_NOT_GIVEN"
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"
    MATCHING_INFORMATION = "MATCHING_INFORMATION"
    MATCHING_FEATURES = "MATCHING_FEATURES"

    @classmethod
    def get_display_name(cls, q_type: str) -> str:
        names = {
            cls.MATCHING_HEADINGS.value: "Matching Headings (Nối tiêu đề đoạn)",
            cls.TRUE_FALSE_NOT_GIVEN.value: "True / False / Not Given",
            cls.MULTIPLE_CHOICE.value: "Multiple Choice (Trắc nghiệm 4 lựa chọn)",
            cls.MATCHING_INFORMATION.value: "Matching Information (Đoạn văn chứa thông tin)",
            cls.MATCHING_FEATURES.value: "Matching Features (Nối đặc điểm / Nghiên cứu)",
        }
        return names.get(q_type, q_type)


@dataclass
class ReadingQuestion:
    """Câu hỏi đọc hiểu đi kèm bài đọc với đáp án có sẵn và dẫn chứng trích dẫn."""
    id: str
    type: str
    stem: str
    options: Dict[str, str]
    correct_option: str
    explanation: str = ""  # Lời giải thích & dẫn chứng gốc có sẵn trong ngân hàng đề

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "stem": self.stem,
            "options": self.options,
            "correct_option": self.correct_option,
            "explanation": self.explanation,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ReadingQuestion:
        return cls(
            id=str(data.get("id", "")),
            type=str(data.get("type", ReadingQuestionType.MULTIPLE_CHOICE.value)),
            stem=str(data.get("stem", "")),
            options=dict(data.get("options", {})),
            correct_option=str(data.get("correct_option", "A")).upper().strip(),
            explanation=str(data.get("explanation", "")),
        )


@dataclass
class ReadingPassage:
    """Bài đọc hiểu hoàn chỉnh gồm văn bản bài đọc và danh sách câu hỏi kèm đáp án có sẵn."""
    id: str
    title: str
    topic: str
    level: str
    passage: str
    questions: List[ReadingQuestion] = field(default_factory=list)
    supported_types: List[str] = field(default_factory=list)
    is_ai_generated: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "topic": self.topic,
            "level": self.level,
            "passage": self.passage,
            "supported_types": self.supported_types,
            "is_ai_generated": self.is_ai_generated,
            "questions": [q.to_dict() for q in self.questions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ReadingPassage:
        questions = [ReadingQuestion.from_dict(q) for q in data.get("questions", [])]
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            topic=str(data.get("topic", "")),
            level=str(data.get("level", "Intermediate")),
            passage=str(data.get("passage", "")),
            questions=questions,
            supported_types=list(data.get("supported_types", [])),
            is_ai_generated=bool(data.get("is_ai_generated", False)),
        )


@dataclass
class ReadingQuestionResult:
    """Chi tiết kết quả làm bài của học viên cho một câu hỏi."""
    question_id: str
    stem: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    options: Dict[str, str]
    explanation: str  # Dẫn chứng và giải thích có sẵn trong đề
    ai_explanation: Optional[str] = None  # Giải thích chuyên sâu từ AI phân tích lỗi sai & kiến thức (nếu được yêu cầu)


@dataclass
class ReadingExplanationResult:
    """
    Kết quả phân tích chuyên sâu từ Gia sư AI cho một câu hỏi:
    - Phân tích vì sao học sinh chọn sai (bẫy từ vựng, bẫy paraphrase, distractor).
    - Trích dẫn câu/đoạn văn chính xác trong bài đọc chứng minh đáp án đúng.
    - Cung cấp kiến thức mở rộng (Từ vựng học thuật, Collocation, Cấu trúc ngữ pháp, Kỹ năng đọc).
    """
    question_id: str
    is_correct: bool
    user_answer: str
    correct_answer: str
    error_analysis: str
    evidence_quote: str
    knowledge_points: str
    full_explanation: str


@dataclass
class ReadingGradingResult:
    """Kết quả chấm điểm toàn bài đọc hiểu dựa trên bộ đáp án có sẵn."""
    passage_id: str
    passage_title: str
    total_questions: int
    correct_count: int
    score_10: float
    percentage: float
    details: List[ReadingQuestionResult] = field(default_factory=list)
    summary_feedback: Optional[str] = None
    time_taken_seconds: Optional[int] = None  # Thời gian làm bài tính bằng giây
