"""
Listening Comprehension Service Module (Module Listening)
Cung cấp toàn bộ nghiệp vụ Luyện nghe tiếng Anh IELTS:
1. Quản lý kho đề thi linh hoạt thông qua ListeningBankProvider (Pluggable Provider Pattern: File JSON / Database / In-Memory).
2. Chấm điểm tự động và tức thì dựa trên bộ đáp án có sẵn (Deterministic Grading)
   kèm bộ chuẩn hóa chuỗi chuyên biệt cho Listening (chuẩn hóa số, từ số sang chữ, thời gian, chính tả Anh-Mỹ).
3. Quy đổi chuẩn xác điểm số ra Band Score IELTS Listening (thang điểm 0.0 - 9.0) và thang điểm 10.
4. Ghi nhận thời gian làm bài (Timer / time_taken_seconds).
5. Sử dụng Gia sư AI để phân tích chuyên sâu các bẫy nghe (Traps / Distractors / Self-correction / Connected Speech),
   trích dẫn lời thoại Audioscript kèm Timestamp chính xác, và mở rộng kiến thức phát âm / từ vựng.
6. Hỗ trợ hỏi đáp tự do 1-1 với Gia sư AI về lời thoại Audioscript của bài nghe.
"""

from __future__ import annotations

import logging
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple

from ai.adapters import LLMApiAdapter, get_llm_adapter
from models.listening_models import (
    ListeningExam,
    ListeningExplanationResult,
    ListeningGradingResult,
    ListeningQuestion,
    ListeningQuestionResult,
    ListeningQuestionType,
    ListeningSection,
)
from services.listening_provider import (
    JsonFileListeningProvider,
    ListeningBankProvider,
)
from utils.exceptions import AIServiceError, AIServiceUnavailableError

logger = logging.getLogger("PrepAI.ListeningService")


# Bảng quy đổi số từ chữ sang số hoặc ngược lại phổ biến trong IELTS Listening
NUMBER_WORDS_MAP = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
    "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
    "eighty": "80", "ninety": "90", "hundred": "100", "thousand": "1000",
}

# Bảng quy đổi số thứ tự (Ordinals)
ORDINAL_WORDS_MAP = {
    "first": "1", "1st": "1",
    "second": "2", "2nd": "2",
    "third": "3", "3rd": "3",
    "fourth": "4", "4th": "4",
    "fifth": "5", "5th": "5",
    "sixth": "6", "6th": "6",
    "seventh": "7", "7th": "7",
    "eighth": "8", "8th": "8",
    "ninth": "9", "9th": "9",
    "tenth": "10", "10th": "10",
    "eleventh": "11", "11th": "11",
    "twelfth": "12", "12th": "12",
    "thirteenth": "13", "13th": "13",
    "fourteenth": "14", "14th": "14",
    "fifteenth": "15", "15th": "15",
    "sixteenth": "16", "16th": "16",
    "seventeenth": "17", "17th": "17",
    "eighteenth": "18", "18th": "18",
    "nineteenth": "19", "19th": "19",
    "twentieth": "20", "20th": "20",
    "thirtieth": "30", "30th": "30",
    "thirty-first": "31", "31st": "31",
}

# Cặp từ đồng nghĩa chính tả Anh-Mỹ (British vs American)
SPELLING_VARIANTS = {
    "colour": "color",
    "flavour": "flavor",
    "neighbour": "neighbor",
    "rumour": "rumor",
    "honour": "honor",
    "theatre": "theater",
    "centre": "center",
    "metre": "meter",
    "litre": "liter",
    "programme": "program",
    "travelling": "traveling",
    "jewellery": "jewelry",
    "organise": "organize",
    "recognise": "recognize",
    "analyse": "analyze",
    "defence": "defense",
    "licence": "license",
    "cheque": "check",
}


def normalize_listening_text(raw_text: str) -> str:
    """
    Chuẩn hóa chuỗi văn bản phục vụ so khớp đáp án IELTS Listening:
    - Chuyển về chữ thường.
    - Loại bỏ dấu câu không cần thiết (chấm, phẩy, gạch nối, ngoặc, nháy).
    - Chuẩn hóa khoảng trắng dư thừa.
    """
    if not raw_text:
        return ""
    text = str(raw_text).lower().strip()

    # Loại bỏ các tiền tố giới từ không quan trọng như "by ", "in ", "on ", "at "
    # ví dụ: "by cash" -> "cash"
    text = re.sub(r"^(?:by|in|on|at|for|to)\s+", "", text)

    # Loại bỏ mạo từ ở đầu nếu có ("a ", "an ", "the ")
    text = re.sub(r"^(?:a|an|the)\s+", "", text)

    # Chuẩn hóa thời gian (ví dụ: "7.00 am", "7:00am", "7 am" -> "7:00")
    time_match = re.match(r"^(\d{1,2})(?::|\.)?(\d{2})?\s*(?:am|pm)?$", text)
    if time_match:
        hour = time_match.group(1)
        minute = time_match.group(2) or "00"
        return f"{int(hour)}:{minute}"

    # Thay thế dấu gạch nối, dấu chấm, dấu phẩy thành khoảng trắng
    text = re.sub(r"[-_.,/()'\"]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Chuẩn hóa biến thể số thứ tự (ví dụ: "15th" -> "15", "fifteenth" -> "15")
    if text in ORDINAL_WORDS_MAP:
        return ORDINAL_WORDS_MAP[text]
    ord_match = re.match(r"^(\d+)(?:st|nd|rd|th)$", text)
    if ord_match:
        return ord_match.group(1)

    # Chuẩn hóa số bằng chữ đơn giản ("twelve" -> "12")
    if text in NUMBER_WORDS_MAP:
        return NUMBER_WORDS_MAP[text]

    # Chuẩn hóa chính tả Anh - Mỹ
    for uk, us in SPELLING_VARIANTS.items():
        if uk in text:
            text = text.replace(uk, us)

    return text


def is_answer_match(user_answer: str, accepted_answers: List[str]) -> bool:
    """
    Kiểm tra đáp án của học sinh có trùng khớp với một trong các đáp án hợp lệ hay không.
    Hỗ trợ chuẩn hóa số, dấu câu, từ đồng nghĩa hình thái, bỏ qua mạo từ.
    """
    if not user_answer or not accepted_answers:
        return False

    norm_user = normalize_listening_text(user_answer)
    if not norm_user:
        return False

    # Cũng chuẩn bị phiên bản bỏ hết dấu cách (hữu ích cho số điện thoại: "07955 32189" -> "0795532189")
    compact_user = re.sub(r"\s+", "", norm_user)

    for ans in accepted_answers:
        norm_ans = normalize_listening_text(ans)
        compact_ans = re.sub(r"\s+", "", norm_ans)

        # 1. So khớp sau chuẩn hóa
        if norm_user == norm_ans:
            return True

        # 2. So khớp dạng nén (loại bỏ toàn bộ khoảng cách, ví dụ số điện thoại hoặc mã code)
        if compact_user and compact_user == compact_ans:
            return True

        # 3. So khớp trực tiếp không phân biệt hoa thường
        if str(user_answer).strip().upper() == str(ans).strip().upper():
            return True

    return False


def calculate_ielts_listening_band(correct_count: int, total_questions: int = 40) -> float:
    """
    Quy đổi số câu đúng sang IELTS Listening Band Score (thang điểm 0.0 - 9.0).
    Áp dụng thang chuẩn của Cambridge IELTS Listening.
    Nếu đề thi có số câu khác 40, hệ thống sẽ tự động quy đổi tỷ lệ tương đương sang thang 40.
    """
    if total_questions <= 0 or correct_count <= 0:
        return 0.0

    # Quy đổi về thang 40 câu nếu bài kiểm tra ngắn hơn
    if total_questions != 40:
        scaled_correct = round((correct_count / total_questions) * 40)
    else:
        scaled_correct = correct_count

    if scaled_correct >= 39:
        return 9.0
    elif scaled_correct >= 37:
        return 8.5
    elif scaled_correct >= 35:
        return 8.0
    elif scaled_correct >= 32:
        return 7.5
    elif scaled_correct >= 30:
        return 7.0
    elif scaled_correct >= 26:
        return 6.5
    elif scaled_correct >= 23:
        return 6.0
    elif scaled_correct >= 18:
        return 5.5
    elif scaled_correct >= 16:
        return 5.0
    elif scaled_correct >= 13:
        return 4.5
    elif scaled_correct >= 10:
        return 4.0
    elif scaled_correct >= 8:
        return 3.5
    elif scaled_correct >= 6:
        return 3.0
    elif scaled_correct >= 4:
        return 2.5
    else:
        return 2.0


class ListeningService:
    """
    Dịch vụ quản lý Luyện nghe tiếng Anh (IELTS Listening Service).
    Đặc điểm nổi bật:
    - Tách biệt kho lưu trữ thông qua Provider (sẵn sàng chuyển từ JSON sang DB bất kỳ lúc nào).
    - Chấm điểm chuẩn hóa cao cấp cho tiếng Anh nghe.
    - AI giải thích bẫy nghe (Connected speech, Distractors, Self-correction).
    - Tích hợp bộ đếm giờ (Timer).
    """

    def __init__(
        self,
        provider: Optional[ListeningBankProvider] = None,
        llm_adapter: Optional[LLMApiAdapter] = None,
        bank_file_path: Optional[str] = None,
        repository: Optional[Any] = None,
    ):
        self._adapter: LLMApiAdapter = llm_adapter or get_llm_adapter()
        self._repository: Optional[Any] = repository
        if provider is not None:
            self._provider = provider
            if self._repository is None:
                self._repository = getattr(provider, "repository", None)
        elif repository is not None:
            from services.listening_provider import DatabaseListeningProvider
            fallback = JsonFileListeningProvider(file_path=bank_file_path)
            self._provider = DatabaseListeningProvider(repository=repository, fallback_provider=fallback)
        else:
            self._provider = JsonFileListeningProvider(file_path=bank_file_path)

    def _get_repository(self) -> Optional[Any]:
        """Truy xuất repository DB nếu được tiêm trực tiếp hoặc thông qua DatabaseListeningProvider."""
        return self._repository or getattr(self._provider, "repository", None)

    @property
    def provider(self) -> ListeningBankProvider:
        """Truy xuất Provider kho đề hiện tại."""
        return self._provider

    def switch_provider(self, new_provider: ListeningBankProvider) -> None:
        """
        Cho phép thay đổi Provider kho đề linh hoạt tại thời điểm chạy (Runtime).
        Ví dụ: chuyển từ JsonFileListeningProvider sang DatabaseListeningProvider.
        """
        if not isinstance(new_provider, ListeningBankProvider):
            raise TypeError("Provider mới phải kế thừa từ ListeningBankProvider.")
        self._provider = new_provider
        self._repository = getattr(new_provider, "repository", None)
        logger.info(f"Đã chuyển đổi Listening Provider sang: {new_provider.__class__.__name__}")

    # =========================================================================
    # 1. TRUY XUẤT ĐỀ THI NGHE (EXAM RETRIEVAL)
    # =========================================================================

    def get_all_exams(self) -> List[ListeningExam]:
        """Lấy toàn bộ danh sách đề thi nghe có sẵn từ kho."""
        return self._provider.get_all_exams()

    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        """Tìm chi tiết đề thi nghe kèm các Sections và bộ câu hỏi theo ID."""
        return self._provider.get_exam_by_id(exam_id)

    def search_exams(self, keyword: str) -> List[ListeningExam]:
        """Tìm kiếm đề thi nghe theo từ khóa."""
        return self._provider.search_exams(keyword)

    def get_section(self, exam_id: str, section_order: int) -> Optional[ListeningSection]:
        """Lấy một phần bài nghe cụ thể (Recording 1, 2, 3 hoặc 4) theo số thứ tự."""
        exam = self.get_exam_by_id(exam_id)
        if not exam:
            return None
        for s in exam.sections:
            if s.section_order == section_order:
                return s
        return None

    # =========================================================================
    # 2. CHẤM ĐIỂM DỰA TRÊN ĐÁP ÁN CÓ SẴN (DETERMINISTIC GRADING)
    # =========================================================================

    def grade_listening(
        self,
        exam: ListeningExam,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
        selected_section_orders: Optional[List[int]] = None,
        user_id: Optional[int] = None,
    ) -> ListeningGradingResult:
        """
        Chấm điểm bài thi nghe IELTS (hỗ trợ chấm toàn bài 40 câu hoặc chấm theo các Recording được tích chọn):
        - Đối chiếu đáp án của học sinh với danh sách `correct_answers` của từng câu.
        - Áp dụng bộ chuẩn hóa đặc thù cho Listening (số thứ tự, thời gian, chính tả, dấu cách).
        - Tính điểm thang 10, tỷ lệ %, và quy đổi IELTS Band Score chuẩn Cambridge.
        - Phân tích chi tiết kết quả theo từng Recording (section_results).
        - Ghi nhận thời gian hoàn thành (time_taken_seconds).
        """
        target_sections = exam.sections
        if selected_section_orders:
            target_sections = [s for s in exam.sections if s.section_order in selected_section_orders]

        all_qs: List[ListeningQuestion] = []
        for s in target_sections:
            all_qs.extend(s.questions)

        total = len(all_qs)

        if total == 0:
            return ListeningGradingResult(
                exam_id=exam.id,
                exam_title=exam.title,
                total_questions=0,
                correct_count=0,
                score_10=0.0,
                percentage=0.0,
                band_score=0.0,
                details=[],
                section_results=[],
                summary_feedback="Đề thi hiện chưa có câu hỏi nào để chấm điểm.",
                time_taken_seconds=time_taken_seconds,
            )

        correct_count = 0
        details: List[ListeningQuestionResult] = []
        section_results: List[ListeningGradingResult] = []

        for s in target_sections:
            sec_correct = 0
            sec_details: List[ListeningQuestionResult] = []
            for q in s.questions:
                raw_user_ans = user_answers.get(q.id, "")
                user_ans_str = str(raw_user_ans).strip() if raw_user_ans else ""

                is_correct = is_answer_match(user_ans_str, q.correct_answers)
                if is_correct:
                    sec_correct += 1
                    correct_count += 1

                q_res = ListeningQuestionResult(
                    question_id=q.id,
                    section_order=q.section_order,
                    stem=q.stem,
                    user_answer=user_ans_str or "Chưa trả lời",
                    correct_answers=q.correct_answers,
                    is_correct=is_correct,
                    explanation=q.explanation,
                    timestamp=q.timestamp,
                    ai_explanation=None,
                )
                details.append(q_res)
                sec_details.append(q_res)

            sec_total = len(s.questions)
            sec_pct = round((sec_correct / sec_total) * 100, 1) if sec_total > 0 else 0.0
            sec_score10 = round((sec_correct / sec_total) * 10.0, 1) if sec_total > 0 else 0.0
            sec_band = calculate_ielts_listening_band(sec_correct, sec_total)
            section_results.append(
                ListeningGradingResult(
                    exam_id=exam.id,
                    exam_title=f"Recording {s.section_order}: {s.title}",
                    total_questions=sec_total,
                    correct_count=sec_correct,
                    score_10=sec_score10,
                    percentage=sec_pct,
                    band_score=sec_band,
                    section_order=s.section_order,
                    details=sec_details,
                )
            )

        percentage = round((correct_count / total) * 100, 1)
        score_10 = round((correct_count / total) * 10.0, 1)
        band_score = calculate_ielts_listening_band(correct_count=correct_count, total_questions=total)

        summary_msg = self._build_listening_summary(correct_count, total, score_10, band_score, time_taken_seconds)

        result = ListeningGradingResult(
            exam_id=exam.id,
            exam_title=exam.title,
            total_questions=total,
            correct_count=correct_count,
            score_10=score_10,
            percentage=percentage,
            band_score=band_score,
            details=details,
            section_results=section_results,
            summary_feedback=summary_msg,
            time_taken_seconds=time_taken_seconds,
        )

        # Lưu lượt thi vào MySQL (nếu có Repository & user_id dương hợp lệ) theo cơ chế an toàn không chặn chấm điểm
        if user_id is not None and int(user_id) > 0:
            repo = self._get_repository()
            if repo is not None and hasattr(repo, "save_attempt"):
                try:
                    repo.save_attempt(
                        {
                            "id": f"attempt_{uuid.uuid4().hex[:12]}",
                            "user_id": int(user_id),
                            "exam_id": exam.id,
                            "total_questions": total,
                            "correct_count": correct_count,
                            "score_10": score_10,
                            "band_score": band_score,
                            "time_taken_seconds": time_taken_seconds,
                            "user_answers": dict(user_answers or {}),
                        }
                    )
                except Exception as exc:
                    logger.warning(f"Không thể lưu kết quả thi Listening vào DB (chạy tiếp offline): {exc}")

        return result

    def get_user_attempts(self, user_id: int) -> List[Dict[str, Any]]:
        """Lấy lịch sử các lượt làm bài thi nghe của học viên từ MySQL (nếu khả dụng)."""
        if int(user_id) <= 0:
            return []
        repo = self._get_repository()
        if repo is None or not hasattr(repo, "get_user_attempts"):
            return []
        try:
            return repo.get_user_attempts(int(user_id)) or []
        except Exception as exc:
            logger.warning(f"Không thể truy vấn lịch sử Listening từ DB: {exc}")
            return []

    @staticmethod
    def _build_listening_summary(
        correct: int, total: int, score_10: float, band: float, time_sec: Optional[int]
    ) -> str:
        time_info = ""
        if time_sec is not None:
            mins = time_sec // 60
            secs = time_sec % 60
            time_info = f" trong {mins} phút {secs:02d} giây"

        if band >= 7.5:
            return (
                f"🎉 Xuất sắc! Bạn đạt IELTS Band {band} ({correct}/{total} câu - {score_10}/10){time_info}. "
                "Khả năng bắt từ khóa (keyword spotting) và nhận diện bẫy nói rất tốt!"
            )
        elif band >= 6.0:
            return (
                f"👏 Khá tốt! Bạn đạt IELTS Band {band} ({correct}/{total} câu - {score_10}/10){time_info}. "
                "Bạn đã nghe hiểu được đại ý, hãy xem giải thích từ Gia sư AI để tránh các bẫy tự sửa lời (self-correction)."
            )
        elif band >= 5.0:
            return (
                f"⚡ Cần cố gắng! Bạn đạt IELTS Band {band} ({correct}/{total} câu - {score_10}/10){time_info}. "
                "Hãy luyện nghe thêm về cách nối âm và số đếm trong Section 1 & 2 nhé!"
            )
        else:
            return (
                f"📖 Bạn đạt IELTS Band {band} ({correct}/{total} câu - {score_10}/10){time_info}. "
                "Đừng nản lòng! Hãy đọc kỹ Audioscript và nghe lại các đoạn có Timestamp để làm quen với ngữ điệu người bản xứ."
            )

    # =========================================================================
    # 3. GIA SƯ AI GIẢI THÍCH BẪY NGHE & MỞ RỘNG KIẾN THỨC
    # =========================================================================

    def explain_question_with_ai(
        self,
        exam: ListeningExam,
        question_id: str,
        user_answer: str,
        user_id: str = "student_01",
    ) -> ListeningExplanationResult:
        """
        Nhờ Gia sư AI phân tích chuyên sâu cho một câu hỏi nghe cụ thể:
        1. Phân tích bẫy nghe (Distractor analysis):
           - Bẫy người nói tự đính chính lời (Self-correction).
           - Bẫy phát âm (Connected speech, nuốt âm, trọng âm từ số như 14/40, 15/50).
        2. Dẫn chứng Audioscript: Trích dẫn câu thoại chuẩn xác kèm Timestamp trong bài nghe.
        3. Kiến thức mở rộng: Quy tắc chính tả, cụm từ vựng nghe bắt buộc nhớ (Listening Vocabulary).
        """
        # Tìm câu hỏi và section tương ứng
        target_q: Optional[ListeningQuestion] = None
        target_sec: Optional[ListeningSection] = None

        for sec in exam.sections:
            for q in sec.questions:
                if q.id == question_id:
                    target_q = q
                    target_sec = sec
                    break
            if target_q:
                break

        if not target_q or not target_sec:
            raise ValueError(f"Không tìm thấy câu hỏi với ID '{question_id}' trong đề thi '{exam.title}'.")

        clean_user_ans = (user_answer or "Chưa trả lời").strip()
        is_correct = is_answer_match(clean_user_ans, target_q.correct_answers)

        system_instruction = (
            "Bạn là Giảng viên IELTS Listening kỳ cựu và Gia sư Tiếng Anh AI của PrepAI.\n"
            "Nhiệm vụ của bạn: Giúp học viên nắm vững kỹ năng nghe tiếng Anh, chỉ rõ bẫy trong bài nói "
            "(như hiện tượng người nói đổi ý / self-correction, bẫy phát âm nối âm / nuốt âm / trọng âm số đếm), "
            "trích dẫn chính xác câu thoại từ Audioscript kèm Timestamp, và cung cấp kiến thức mở rộng.\n"
            "Văn phong: Thân thiện, khích lệ, sư phạm, chuyên nghiệp bằng tiếng Việt."
        )

        user_prompt = self._build_listening_explanation_prompt(
            section=target_sec,
            question=target_q,
            user_answer=clean_user_ans,
            is_correct=is_correct,
        )

        try:
            chat_res = self._adapter.call_api_chat(
                query=user_prompt,
                system_prompt=system_instruction,
                user_id=user_id,
                conversation_id=f"listening_expl_{exam.id}_{question_id}",
            )

            raw_ai_text = chat_res.answer.strip() if chat_res and chat_res.answer else ""
            if not raw_ai_text:
                raise AIServiceUnavailableError("Gia sư AI không trả về phản hồi giải thích.")

            return self._parse_ai_explanation(
                ai_text=raw_ai_text,
                question=target_q,
                user_answer=clean_user_ans,
                is_correct=is_correct,
            )

        except Exception as exc:
            logger.warning(f"Lỗi khi gọi AI giải thích bài nghe ({type(exc).__name__}: {exc}). Sử dụng giải thích dự phòng.")
            return self._build_fallback_listening_explanation(
                section=target_sec,
                question=target_q,
                user_answer=clean_user_ans,
                is_correct=is_correct,
            )

    def _build_listening_explanation_prompt(
        self,
        section: ListeningSection,
        question: ListeningQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> str:
        """Tạo prompt chi tiết yêu cầu AI phân tích bẫy nghe và dẫn chứng audioscript."""
        options_text = ""
        if question.options:
            options_text = "\n".join([f"  {k}. {v}" for k, v in question.options.items()])
        else:
            options_text = f"  (Dạng điền từ, giới hạn: tối đa {question.word_limit or 1} từ)"

        status_text = (
            f"Học sinh đã trả lời ĐÚNG: '{user_answer}'"
            if is_correct
            else f"Học sinh đã trả lời SAI: '{user_answer}' (Đáp án đúng chấp nhận: {', '.join(question.correct_answers)})"
        )

        ts_info = f"Tại mốc thời gian: [{question.timestamp}]" if question.timestamp else "Xem trong audioscript"

        return f"""[BÀI NGHE TIẾNG ANH (SECTION {section.section_order})]:
Tiêu đề: {section.title}
Toàn văn Lời thoại (Audioscript):
\"\"\"
{section.audioscript_text}
\"\"\"

[CÂU HỎI NGHE]:
- Dạng câu hỏi: {question.type}
- Nội dung câu hỏi (Stem): {question.stem}
- Phương án hoặc giới hạn từ:
{options_text}
- Các đáp án đúng chấp nhận: {', '.join(question.correct_answers)}
- Vị trí xuất hiện: {ts_info}
- Giải thích gốc có sẵn: {question.explanation}

[KẾT QUẢ CỦA HỌC SINH]:
{status_text}

[YÊU CẦU PHÂN TÍCH TỪ GIA SƯ AI]:
Hãy trình bày lời giải thích theo 3 phần rõ ràng bằng Markdown:
1. **🔍 Phân tích Bẫy nghe & Kỹ năng làm bài**:
   - Nếu học sinh trả lời sai: Vạch rõ bẫy người ra đề sử dụng (ví dụ: bẫy người nói đổi ý - self correction, bẫy từ gây nhiễu - distractor, hoặc bẫy phát âm nối âm / nuốt âm).
   - Nếu học sinh trả lời đúng: Khen ngợi và củng cố phương pháp nhận biết manh mối.
2. **📌 Trích dẫn Dẫn chứng từ Audioscript**:
   - Trích dẫn câu tiếng Anh nguyên văn có chứa mốc thời gian [{question.timestamp or ''}] khẳng định đáp án.
   - Dịch nghĩa câu dẫn chứng sang tiếng Việt.
3. **💡 Mẹo Ngữ âm & Từ vựng then chốt**:
   - Chỉ ra hiện tượng ngữ âm đáng chú ý (nối âm, biến âm, trọng âm) hoặc quy tắc chính tả cần nhớ khi điền từ."""

    def _parse_ai_explanation(
        self,
        ai_text: str,
        question: ListeningQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> ListeningExplanationResult:
        """Bóc tách phản hồi của AI thành các trường cấu trúc rõ ràng."""
        full_text = ai_text.strip()

        sec1_match = re.search(r"(?:1\.|###?\s*🔍?\s*Phân tích).*?(?=(?:2\.|###?\s*📌?\s*Trích dẫn|$))", full_text, re.DOTALL | re.IGNORECASE)
        sec2_match = re.search(r"(?:2\.|###?\s*📌?\s*Trích dẫn).*?(?=(?:3\.|###?\s*💡?\s*Mẹo|$))", full_text, re.DOTALL | re.IGNORECASE)
        sec3_match = re.search(r"(?:3\.|###?\s*💡?\s*Mẹo).*?$", full_text, re.DOTALL | re.IGNORECASE)

        trap_part = sec1_match.group(0).strip() if sec1_match else ""
        evidence_part = sec2_match.group(0).strip() if sec2_match else ""
        knowledge_part = sec3_match.group(0).strip() if sec3_match else ""

        if not trap_part and not evidence_part:
            trap_part = full_text
            ts_str = f"[{question.timestamp}] " if question.timestamp else ""
            evidence_part = f"Dẫn chứng Audioscript {ts_str}: {question.explanation}"
            knowledge_part = "Lưu ý chú ý các từ chỉ sự thay đổi như 'actually', 'however', 'instead of' trong bài nghe."

        return ListeningExplanationResult(
            question_id=question.id,
            is_correct=is_correct,
            user_answer=user_answer,
            correct_answers=question.correct_answers,
            trap_analysis=trap_part,
            audioscript_evidence=evidence_part,
            knowledge_notes=knowledge_part,
            full_explanation=full_text,
        )

    def _build_fallback_listening_explanation(
        self,
        section: ListeningSection,
        question: ListeningQuestion,
        user_answer: str,
        is_correct: bool,
    ) -> ListeningExplanationResult:
        """Xây dựng kết quả giải thích offline dựa trên dữ liệu có sẵn khi AI không kết nối được."""
        answers_str = ", ".join(question.correct_answers)
        status_msg = (
            "Chính xác! Bạn đã bắt đúng thông tin trong bài nghe."
            if is_correct
            else f"Chưa chính xác. Bạn đã điền: '{user_answer}', trong khi đáp án đúng là: '{answers_str}'."
        )

        ts_str = f" tại [{question.timestamp}]" if question.timestamp else ""
        fallback_text = f"""### 🔍 Phân tích Lời giải:
{status_msg}

### 📌 Dẫn chứng Audioscript{ts_str}:
{question.explanation}

### 💡 Lưu ý Nghe & Chính tả:
Hãy nghe kỹ lại đoạn audio tương ứng với mốc thời gian trên. Chú ý các từ chuyển hướng ý (như *but*, *actually*, *originally*) và quy tắc chính tả số ít/số nhiều."""

        return ListeningExplanationResult(
            question_id=question.id,
            is_correct=is_correct,
            user_answer=user_answer,
            correct_answers=question.correct_answers,
            trap_analysis=status_msg,
            audioscript_evidence=f"Dẫn chứng{ts_str}: {question.explanation}",
            knowledge_notes="Tập trung vào kỹ năng nghe bắt từ khóa (Keyword listening) và phân biệt số đếm trong ngữ cảnh hội thoại.",
            full_explanation=fallback_text,
        )

    # =========================================================================
    # 4. HỎI ĐÁP TỰ DO 1-1 VỀ LỜI THOẠI AUDIOSCRIPT
    # =========================================================================

    def ask_ai_about_audioscript(
        self,
        exam: ListeningExam,
        user_query: str,
        section_order: Optional[int] = None,
        user_id: str = "student_01",
        conversation_id: Optional[str] = None,
    ) -> str:
        """
        Cho phép học viên trao đổi tự do với Gia sư AI về bài nghe:
        - Giải thích một câu người nói phát âm quá nhanh hoặc nuốt âm.
        - Dịch lời thoại sang tiếng Việt.
        - Giải thích từ vựng hoặc thành ngữ bản xứ xuất hiện trong audioscript.
        """
        clean_query = user_query.strip()
        if not clean_query:
            return "Bạn hãy nhập câu hỏi về bài nghe để Gia sư AI giải đáp nhé!"

        # Lấy audioscript của section được chọn hoặc toàn bộ exam
        if section_order is not None:
            sec = next((s for s in exam.sections if s.section_order == section_order), None)
            if sec:
                script_context = f"Section {sec.section_order}: {sec.title}\n{sec.audioscript_text}"
            else:
                script_context = "\n\n".join([f"Section {s.section_order}:\n{s.audioscript_text}" for s in exam.sections])
        else:
            script_context = "\n\n".join([f"Section {s.section_order}:\n{s.audioscript_text}" for s in exam.sections])

        system_instruction = (
            "Bạn là Gia sư Tiếng Anh AI cá nhân của PrepAI.\n"
            f"Học viên đang luyện nghe bài: \"{exam.title}\".\n"
            "Dưới đây là nội dung lời thoại Audioscript để bạn tham chiếu:\n"
            f"\"\"\"\n{script_context}\n\"\"\"\n\n"
            "Nhiệm vụ: Trả lời câu hỏi của học sinh ngắn gọn, dễ hiểu, nhiệt tình bằng tiếng Việt. "
            "Nếu học sinh hỏi về phát âm (nối âm, nuốt âm), từ vựng hoặc nghĩa của câu thoại, "
            "hãy trích dẫn và phân tích chi tiết."
        )

        conv_id = conversation_id or f"listening_chat_{exam.id}_{user_id}"

        try:
            chat_res = self._adapter.call_api_chat(
                query=clean_query,
                system_prompt=system_instruction,
                user_id=user_id,
                conversation_id=conv_id,
            )
            return chat_res.answer if chat_res and chat_res.answer else "Gia sư AI chưa thể phản hồi ngay lúc này."
        except Exception as exc:
            logger.error(f"Lỗi khi học sinh hỏi đáp về audioscript bài nghe: {exc}")
            return f"Hiện tại kết nối AI đang gián đoạn ({str(exc)}). Bạn có thể xem lại lời thoại và giải thích có sẵn nhé!"
