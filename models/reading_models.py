"""
Reading Comprehension Models (Module Reading)
Định nghĩa các thực thể dữ liệu cho tính năng Luyện đọc hiểu tiếng Anh chuẩn IELTS:
- Dạng câu hỏi (ReadingQuestionType)
- Câu hỏi đọc hiểu (ReadingQuestion)
- Bài đọc hiểu (ReadingPassage)
- Đề thi hoàn chỉnh 3 bài đọc - 40 câu (ReadingTest)
- Kết quả chấm điểm bài đọc & Đề thi hoàn chỉnh (ReadingGradingResult, ReadingTestGradingResult)
- Kết quả phân tích giải thích lỗi sai & dẫn chứng từ AI (ReadingExplanationResult)
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ReadingQuestionType(str, Enum):
    MATCHING_HEADINGS = "MATCHING_HEADINGS"
    TRUE_FALSE_NOT_GIVEN = "TRUE_FALSE_NOT_GIVEN"
    YES_NO_NOT_GIVEN = "YES_NO_NOT_GIVEN"
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"
    MATCHING_INFORMATION = "MATCHING_INFORMATION"
    MATCHING_FEATURES = "MATCHING_FEATURES"
    SUMMARY_COMPLETION = "SUMMARY_COMPLETION"
    SHORT_ANSWER = "SHORT_ANSWER"

    @classmethod
    def get_display_name(cls, q_type: str) -> str:
        names = {
            cls.MATCHING_HEADINGS.value: "Matching Headings (Nối tiêu đề đoạn)",
            cls.TRUE_FALSE_NOT_GIVEN.value: "True / False / Not Given",
            cls.YES_NO_NOT_GIVEN.value: "Yes / No / Not Given",
            cls.MULTIPLE_CHOICE.value: "Multiple Choice (Trắc nghiệm)",
            cls.MATCHING_INFORMATION.value: "Matching Information to Paragraphs",
            cls.MATCHING_FEATURES.value: "Matching Features (Nối đặc điểm / Nghiên cứu)",
            cls.SUMMARY_COMPLETION.value: "Summary Completion (Điền đoạn tóm tắt)",
            cls.SHORT_ANSWER.value: "Short Answer (Trả lời ngắn)",
        }
        return names.get(q_type, q_type)


@dataclass
class ReadingQuestion:
    id: str
    type: str
    stem: str
    options: Dict[str, str] = field(default_factory=dict)
    correct_option: str = ""
    explanation: str = ""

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
        options = dict(data.get("options", {}))
        if not options and "options_json" in data and data["options_json"]:
            if isinstance(data["options_json"], dict):
                options = data["options_json"]
            elif isinstance(data["options_json"], str):
                try:
                    options = json.loads(data["options_json"])
                except Exception:
                    options = {}
        return cls(
            id=str(data.get("id", "")),
            type=str(data.get("type", ReadingQuestionType.MULTIPLE_CHOICE.value)),
            stem=str(data.get("stem", "")),
            options=options,
            correct_option=str(data.get("correct_option", "")).strip(),
            explanation=str(data.get("explanation", "")),
        )


@dataclass
class ReadingPassage:
    id: str
    title: str
    passage: str
    passage_number: int = 1
    test_id: str = "ielts_actual_test_01"
    test_title: Optional[str] = None
    topic: str = ""
    level: str = "IELTS Academic"
    question_count: int = 13
    tags: List[str] = field(default_factory=list)
    questions: List[ReadingQuestion] = field(default_factory=list)
    supported_types: List[str] = field(default_factory=list)
    is_ai_generated: bool = False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "passage_number": self.passage_number,
            "test_id": self.test_id,
            "test_title": self.test_title or self.title,
            "topic": self.topic,
            "level": self.level,
            "question_count": self.question_count or len(self.questions),
            "tags": self.tags,
            "passage": self.passage,
            "supported_types": self.supported_types,
            "is_ai_generated": self.is_ai_generated,
            "questions": [q.to_dict() for q in self.questions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ReadingPassage:
        questions = [ReadingQuestion.from_dict(q) for q in data.get("questions", [])]
        tags = list(data.get("tags", []))
        q_count = int(data.get("question_count") or len(questions) or 13)
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            passage_number=int(data.get("passage_number", 1)),
            test_id=str(data.get("test_id", "ielts_actual_test_01")),
            test_title=data.get("test_title"),
            topic=str(data.get("topic", "")),
            level=str(data.get("level", "IELTS Academic")),
            question_count=q_count,
            tags=tags,
            passage=str(data.get("passage", "")),
            questions=questions,
            supported_types=list(data.get("supported_types", [])),
            is_ai_generated=bool(data.get("is_ai_generated", False)),
        )


@dataclass
class ReadingTest:
    """
    Đại diện cho 1 Đề thi hoàn chỉnh chuẩn IELTS Reading:
    Bao gồm 3 Passages, tổng cộng 40 câu hỏi, thời gian 60 phút.
    """
    id: str
    title: str
    duration_minutes: int = 60
    total_questions: int = 40
    passages: List[ReadingPassage] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "duration_minutes": self.duration_minutes,
            "total_questions": self.total_questions,
            "passages": [p.to_dict() for p in self.passages],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ReadingTest:
        passages = [ReadingPassage.from_dict(p) for p in data.get("passages", [])]
        tot = sum(len(p.questions) for p in passages) or int(data.get("total_questions", 40))
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            duration_minutes=int(data.get("duration_minutes", 60)),
            total_questions=tot,
            passages=passages,
        )


@dataclass
class ReadingQuestionResult:
    question_id: str
    stem: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    options: Dict[str, str]
    explanation: str


@dataclass
class ReadingGradingResult:
    """Kết quả chấm điểm cho 1 bài đọc riêng lẻ (hoặc 1 phần thi 13-14 câu)."""
    passage_id: str
    passage_title: str
    passage_number: Optional[int] = None
    total_questions: int = 0
    correct_count: int = 0
    score_10: float = 0.0
    band_score: Optional[float] = None
    percentage: float = 0.0
    time_taken_seconds: Optional[int] = None
    summary_feedback: Optional[str] = None
    details: List[ReadingQuestionResult] = field(default_factory=list)


@dataclass
class ReadingTestGradingResult:
    """
    Kết quả chấm điểm cho Toàn bộ Đề thi (Full Test - 40 câu)
    hoặc tập hợp các Passage được học sinh tích chọn làm.
    """
    test_id: str
    test_title: str
    total_questions: int = 40
    correct_count: int = 0
    score_10: float = 0.0
    band_score: float = 1.0
    percentage: float = 0.0
    time_taken_seconds: Optional[int] = None
    summary_feedback: Optional[str] = None
    passage_results: List[ReadingGradingResult] = field(default_factory=list)


@dataclass
class ReadingExplanationResult:
    """Kết quả phân tích giải thích câu hỏi chuyên sâu từ Gia sư AI."""
    question_id: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    error_analysis: str
    evidence_quote: str
    extended_knowledge: str = ""
