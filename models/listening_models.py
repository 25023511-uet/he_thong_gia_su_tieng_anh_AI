"""
IELTS Listening Models (Module Listening)
Định nghĩa các thực thể dữ liệu cho tính năng Luyện nghe tiếng Anh:
- Dạng câu hỏi (Form Completion, Multiple Choice, Matching, Map Labelling, Note Completion)
- Câu hỏi nghe (ListeningQuestion)
- Phần bài nghe (ListeningSection)
- Đề thi nghe (ListeningExam)
- Kết quả chấm điểm & Quy đổi Band Score (ListeningGradingResult, ListeningQuestionResult)
- Kết quả AI giải thích bẫy nghe & kiến thức (ListeningExplanationResult)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ListeningQuestionType(str, Enum):
    FORM_COMPLETION = "FORM_COMPLETION"
    NOTE_COMPLETION = "NOTE_COMPLETION"
    TABLE_COMPLETION = "TABLE_COMPLETION"
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"
    MATCHING = "MATCHING"
    MAP_LABELLING = "MAP_LABELLING"
    DIAGRAM_LABELLING = "DIAGRAM_LABELLING"
    MAP_PLAN_DIAGRAM_LABELLING = "MAP_PLAN_DIAGRAM_LABELLING"
    SHORT_ANSWER = "SHORT_ANSWER"

    @classmethod
    def get_display_name(cls, q_type: str) -> str:
        names = {
            cls.FORM_COMPLETION.value: "Note/Form Completion (Điền thông tin biểu mẫu)",
            cls.NOTE_COMPLETION.value: "Note/Form Completion (Hoàn thành ghi chú)",
            cls.TABLE_COMPLETION.value: "Table Completion (Hoàn thành bảng thông tin)",
            cls.MULTIPLE_CHOICE.value: "Multiple Choice (Trắc nghiệm chọn phương án)",
            cls.MATCHING.value: "Matching (Nối thông tin/người nói)",
            cls.MAP_LABELLING.value: "Map / Plan / Diagram Labelling (Xác định vị trí sơ đồ)",
            cls.DIAGRAM_LABELLING.value: "Map / Plan / Diagram Labelling (Gán nhãn sơ đồ)",
            cls.MAP_PLAN_DIAGRAM_LABELLING.value: "Map / Plan / Diagram Labelling (Xác định vị trí sơ đồ/bản đồ)",
            cls.SHORT_ANSWER.value: "Short Answer (Trả lời ngắn gọn)",
        }
        return names.get(q_type, q_type)


@dataclass
class ListeningQuestion:
    """
    Câu hỏi nghe đi kèm bài nghe với danh sách đáp án đúng (hỗ trợ nhiều biến thể)
    và mốc thời gian timestamp trong audio.
    """
    id: str
    section_order: int
    type: str
    stem: str
    options: Dict[str, str] = field(default_factory=dict)  # Rỗng nếu là dạng điền từ
    correct_answers: List[str] = field(default_factory=list)  # Các biến thể chấp nhận được, ví dụ: ["15", "15th", "fifteenth"]
    explanation: str = ""  # Lời giải thích & dẫn chứng gốc từ Audioscript
    timestamp: Optional[str] = None  # Mốc thời gian xuất hiện trong audio, ví dụ: "01:25"
    word_limit: Optional[int] = None  # Giới hạn số từ cho dạng điền từ (ví dụ: 1 hoặc 2)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "section_order": self.section_order,
            "type": self.type,
            "stem": self.stem,
            "options": self.options,
            "correct_answers": self.correct_answers,
            "explanation": self.explanation,
            "timestamp": self.timestamp,
            "word_limit": self.word_limit,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ListeningQuestion:
        raw_corr = data.get("correct_answers", [])
        if isinstance(raw_corr, str):
            raw_corr = [raw_corr]

        # Hỗ trợ backward compatibility nếu data dùng "correct_option"
        if not raw_corr and "correct_option" in data:
            raw_corr = [str(data["correct_option"])]

        return cls(
            id=str(data.get("id", "")),
            section_order=int(data.get("section_order", 1)),
            type=str(data.get("type", ListeningQuestionType.FORM_COMPLETION.value)),
            stem=str(data.get("stem", "")),
            options=dict(data.get("options", {})),
            correct_answers=[str(ans).strip() for ans in raw_corr],
            explanation=str(data.get("explanation", "")),
            timestamp=data.get("timestamp"),
            word_limit=data.get("word_limit"),
        )


@dataclass
class ListeningSection:
    """Một phần bài nghe (Recording/Section 1, 2, 3, hoặc 4) kèm audio và toàn văn audioscript."""
    section_id: str
    section_order: int
    title: str
    audio_url: str  # Đường dẫn URL hoặc file local mp3
    audioscript_text: str  # Toàn văn lời thoại kèm mốc thời gian
    question_count: int = 10  # Số lượng câu hỏi (ví dụ: 10 câu hỏi)
    tags: List[str] = field(default_factory=list)  # Các thẻ dạng bài như: #[Listening] Note/Form Completion
    questions: List[ListeningQuestion] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "section_id": self.section_id,
            "section_order": self.section_order,
            "title": self.title,
            "audio_url": self.audio_url,
            "audioscript_text": self.audioscript_text,
            "question_count": self.question_count or len(self.questions) or 10,
            "tags": self.tags,
            "questions": [q.to_dict() for q in self.questions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ListeningSection:
        qs = [ListeningQuestion.from_dict(item) for item in data.get("questions", [])]
        tags = list(data.get("tags", []))
        q_count = int(data.get("question_count") or len(qs) or 10)
        return cls(
            section_id=str(data.get("section_id", "")),
            section_order=int(data.get("section_order", 1)),
            title=str(data.get("title", "")),
            audio_url=str(data.get("audio_url", "")),
            audioscript_text=str(data.get("audioscript_text", "")),
            question_count=q_count,
            tags=tags,
            questions=qs,
        )


@dataclass
class ListeningExam:
    """Đề thi nghe IELTS hoàn chỉnh gồm các Sections và câu hỏi chuẩn hóa."""
    id: str
    title: str
    category: str = "IELTS Academic / General"
    time_limit_minutes: int = 30
    sections: List[ListeningSection] = field(default_factory=list)

    @property
    def all_questions(self) -> List[ListeningQuestion]:
        """Tổng hợp danh sách toàn bộ câu hỏi trong đề thi."""
        res: List[ListeningQuestion] = []
        for s in self.sections:
            res.extend(s.questions)
        return res

    @property
    def total_questions_count(self) -> int:
        return len(self.all_questions)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "time_limit_minutes": self.time_limit_minutes,
            "sections": [s.to_dict() for s in self.sections],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ListeningExam:
        secs = [ListeningSection.from_dict(item) for item in data.get("sections", [])]
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            category=str(data.get("category", "IELTS Academic / General")),
            time_limit_minutes=int(data.get("time_limit_minutes", 30)),
            sections=secs,
        )


@dataclass
class ListeningQuestionResult:
    """Kết quả chấm điểm chi tiết cho một câu hỏi nghe."""
    question_id: str
    section_order: int
    stem: str
    user_answer: str
    correct_answers: List[str]
    is_correct: bool
    explanation: str
    timestamp: Optional[str] = None
    ai_explanation: Optional[str] = None


@dataclass
class ListeningExplanationResult:
    """
    Kết quả phân tích chuyên sâu từ Gia sư AI cho bài nghe:
    - Bẫy nghe: Phân tích bẫy phát âm (nối âm, nuốt âm), bẫy người nói tự sửa lời (self-correction).
    - Dẫn chứng Audioscript: Trích câu thoại kèm timestamp chính xác.
    - Mẹo & Kiến thức mở rộng: Từ vựng học thuật, kỹ năng bắt từ khóa (keyword spotting).
    """
    question_id: str
    is_correct: bool
    user_answer: str
    correct_answers: List[str]
    trap_analysis: str  # Phân tích bẫy nghe
    audioscript_evidence: str  # Lời thoại dẫn chứng + timestamp
    knowledge_notes: str  # Từ vựng & ngữ âm
    full_explanation: str


@dataclass
class ListeningGradingResult:
    """Kết quả chấm điểm bài thi nghe (hỗ trợ cả chấm toàn bài hoặc chấm lẻ từng Recording)."""
    exam_id: str
    exam_title: str
    total_questions: int
    correct_count: int
    score_10: float
    percentage: float
    band_score: float  # Điểm IELTS Band Score quy đổi (0.0 - 9.0)
    details: List[ListeningQuestionResult] = field(default_factory=list)
    section_order: Optional[int] = None
    section_results: List[ListeningGradingResult] = field(default_factory=list)
    summary_feedback: Optional[str] = None
    time_taken_seconds: Optional[int] = None
