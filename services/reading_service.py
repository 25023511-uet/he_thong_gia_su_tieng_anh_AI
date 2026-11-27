"""
Reading Comprehension Service Module (Module Reading)
Cung cấp nghiệp vụ đọc hiểu tiếng Anh chuẩn IELTS:
1. Nạp và quản lý Đề thi hoàn chỉnh 3 bài đọc - 40 câu (IELTS Reading Full Test).
2. Cho phép làm bài linh hoạt: từng Passage riêng lẻ (13-14 câu) hoặc cả Full Test (40 câu).
3. Quy đổi điểm số sang thang điểm chuẩn IELTS Band Score (1.0 - 9.0).
4. Gia sư AI giải thích lỗi sai chuyên sâu, trích dẫn bài đọc và trả lời hỏi đáp 1-1.
5. Gọi LLM Adapter sinh câu hỏi đọc hiểu tự động từ đoạn văn tùy chọn (kèm Fallback an toàn).
"""

from __future__ import annotations

import json
import logging
import os
import re
import uuid
from typing import Any, Dict, List, Optional, Set

from ai.adapters import DifyAdapter, LLMApiAdapter, get_llm_adapter
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
    ReadingQuestion,
    ReadingQuestionResult,
    ReadingQuestionType,
    ReadingTest,
    ReadingTestGradingResult,
)
from utils.exceptions import AIServiceError, AIServiceUnavailableError

logger = logging.getLogger("PrepAI.ReadingService")


def calculate_ielts_band_score(correct_count: int, total_questions: int = 40) -> float:
    """
    Quy đổi số câu đúng sang Thang điểm chuẩn IELTS Academic Reading Band Score (1.0 - 9.0).
    Nếu số lượng câu hỏi khác 40 (ví dụ làm lẻ 1 bài 13 hoặc 14 câu), điểm sẽ được quy chuẩn theo tỷ lệ.
    """
    if total_questions <= 0 or correct_count <= 0:
        return 1.0

    # Quy chuẩn số câu đúng về thang 40 câu
    norm_correct = round((correct_count / total_questions) * 40)

    if norm_correct >= 39:
        return 9.0
    elif norm_correct >= 37:
        return 8.5
    elif norm_correct >= 35:
        return 8.0
    elif norm_correct >= 33:
        return 7.5
    elif norm_correct >= 30:
        return 7.0
    elif norm_correct >= 27:
        return 6.5
    elif norm_correct >= 23:
        return 6.0
    elif norm_correct >= 19:
        return 5.5
    elif norm_correct >= 15:
        return 5.0
    elif norm_correct >= 13:
        return 4.5
    elif norm_correct >= 10:
        return 4.0
    elif norm_correct >= 8:
        return 3.5
    elif norm_correct >= 6:
        return 3.0
    elif norm_correct >= 4:
        return 2.5
    else:
        return 2.0


class ReadingService:
    """
    Dịch vụ quản lý Đọc hiểu chuẩn IELTS (IELTS Reading Coach Service).
    Hỗ trợ chế độ Full Test (3 Passages - 40 câu), làm lẻ từng Passage,
    Gia sư AI giải thích lỗi sai và sinh bài tập tự động từ văn bản bất kỳ.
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
        self._tests: List[ReadingTest] = []
        self._fallback_passages: List[ReadingPassage] = []
        self._load_fallback_bank()
        self._sync_from_repository()

    def _sync_from_repository(self) -> None:
        """Ưu tiên nạp dữ liệu bài đọc từ ReadingRepository (MySQL) và ghép thành các ReadingTest."""
        if self._reading_repo is None or not hasattr(self._reading_repo, "get_all_passages"):
            return

        try:
            db_passages = self._reading_repo.get_all_passages() or []
            if not db_passages:
                return

            self._fallback_passages = db_passages

            # Gom nhóm các passages theo test_id thực tế
            tests_map: Dict[str, List[ReadingPassage]] = {}
            test_titles: Dict[str, str] = {}
            for p in db_passages:
                tid = getattr(p, "test_id", "ielts_actual_test_01") or "ielts_actual_test_01"
                tests_map.setdefault(tid, []).append(p)
                if getattr(p, "test_title", None):
                    test_titles[tid] = getattr(p, "test_title")

            built_tests: List[ReadingTest] = []
            for tid, p_list in tests_map.items():
                sorted_p = sorted(
                    p_list,
                    key=lambda x: (getattr(x, "passage_number", 1), str(getattr(x, "id", ""))),
                )
                title = test_titles.get(tid) or f"IELTS Reading Test ({tid})"
                built_tests.append(
                    ReadingTest(
                        id=tid,
                        title=title,
                        duration_minutes=60,
                        total_questions=sum(len(p.questions) for p in sorted_p),
                        passages=sorted_p,
                    )
                )

            if built_tests:
                self._tests = built_tests
            logger.info(
                f"Đã đồng bộ {len(self._tests)} đề thi Full Test ({len(self._fallback_passages)} passages) từ ReadingRepository."
            )
        except Exception as exc:
            logger.warning(f"Không thể nạp bài đọc từ ReadingRepository (giữ fallback JSON): {exc}")

    def _load_fallback_bank(self) -> None:
        """Nạp dữ liệu đề thi và bài đọc mẫu từ file JSON dự phòng."""
        if not os.path.exists(self._bank_file_path):
            logger.warning(f"Không tìm thấy file ngân hàng bài đọc: {self._bank_file_path}")
            return

        try:
            with open(self._bank_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

                if isinstance(data, dict):
                    passages_raw = data.get("passages", [])
                    all_passages = [ReadingPassage.from_dict(p) for p in passages_raw]
                    self._fallback_passages = all_passages

                    tests_raw = data.get("tests", [])
                    passages_by_id = {p.id: p for p in all_passages}
                    passages_by_test: Dict[str, List[ReadingPassage]] = {}
                    for p in all_passages:
                        tid = getattr(p, "test_id", "ielts_actual_test_01") or "ielts_actual_test_01"
                        passages_by_test.setdefault(tid, []).append(p)

                    loaded_tests: List[ReadingTest] = []
                    for t_dict in tests_raw:
                        test_obj = ReadingTest.from_dict(t_dict)
                        if not test_obj.passages:
                            p_ids = t_dict.get("passage_ids", [])
                            matched_p = [passages_by_id[pid] for pid in p_ids if pid in passages_by_id]
                            if not matched_p and test_obj.id in passages_by_test:
                                matched_p = passages_by_test[test_obj.id]
                            test_obj.passages = matched_p
                            test_obj.total_questions = sum(len(p.questions) for p in matched_p) or test_obj.total_questions
                        loaded_tests.append(test_obj)

                    if not loaded_tests and all_passages:
                        loaded_tests.append(
                            ReadingTest(
                                id="ielts_actual_test_01",
                                title="IELTS Academic Reading Test 01",
                                duration_minutes=60,
                                total_questions=sum(len(p.questions) for p in all_passages[:3]),
                                passages=all_passages[:3],
                            )
                        )
                    self._tests = loaded_tests
                elif isinstance(data, list):
                    self._fallback_passages = [ReadingPassage.from_dict(item) for item in data]
                    self._tests = [
                        ReadingTest(
                            id="ielts_actual_test_01",
                            title="IELTS Academic Reading Test 01",
                            duration_minutes=60,
                            total_questions=sum(len(p.questions) for p in self._fallback_passages),
                            passages=self._fallback_passages,
                        )
                    ]

                logger.info(
                    f"Đã nạp {len(self._tests)} đề thi Full Test và "
                    f"{len(self._fallback_passages)} bài đọc IELTS dự phòng."
                )
        except Exception as exc:
            logger.error(f"Lỗi khi đọc file reading_bank.json: {exc}")

    # =========================================================================
    # 1. TRUY XUẤT ĐỀ THI & BÀI ĐỌC (TEST & PASSAGE RETRIEVAL)
    # =========================================================================

    def get_all_tests(self) -> List[ReadingTest]:
        """Lấy danh sách tất cả các Đề thi hoàn chỉnh (Full Tests)."""
        return self._tests

    def get_test_by_id(self, test_id: str) -> Optional[ReadingTest]:
        """Lấy chi tiết 1 Đề thi hoàn chỉnh theo ID."""
        clean_id = (test_id or "").strip()
        if not clean_id:
            return None
        for t in self._tests:
            if t.id == clean_id:
                return t
        return None

    def get_all_fallback_passages(self) -> List[ReadingPassage]:
        """Lấy danh sách tất cả các bài đọc mẫu có sẵn trong ngân hàng."""
        return self._fallback_passages

    def get_all_passages(self) -> List[ReadingPassage]:
        """Bí danh (alias) tiện ích tương thích ngược lấy danh sách bài đọc."""
        return self._fallback_passages

    def get_passage_by_id(self, passage_id: str) -> Optional[ReadingPassage]:
        """Tìm bài đọc theo ID (hỗ trợ cả alias reading_01/t1_p2, reading_02/t1_p1, reading_03/t1_p3)."""
        alias_map = {
            "reading_01": "t1_p2",
            "t1_p2": "reading_01",
            "reading_02": "t1_p1",
            "t1_p1": "reading_02",
            "reading_03": "t1_p3",
            "t1_p3": "reading_03",
        }
        target_id = alias_map.get(passage_id, passage_id)

        for p in self._fallback_passages:
            if p.id == passage_id or p.id == target_id:
                return p
        for t in self._tests:
            for p in t.passages:
                if p.id == passage_id or p.id == target_id:
                    return p

        if self._reading_repo is not None and hasattr(self._reading_repo, "get_passage_by_id"):
            try:
                found = self._reading_repo.get_passage_by_id(passage_id)
                if found is None and target_id != passage_id:
                    found = self._reading_repo.get_passage_by_id(target_id)
                if found is not None:
                    return found
            except Exception as exc:
                logger.warning(f"Lỗi truy vấn get_passage_by_id từ ReadingRepository: {exc}")

        return None

    def get_passage(self, test_id: str, passage_number: int) -> Optional[ReadingPassage]:
        """Lấy bài đọc cụ thể (Passage 1, 2 hoặc 3) của một Đề thi."""
        test = self.get_test_by_id(test_id)
        if not test:
            return None
        for p in test.passages:
            if p.passage_number == passage_number:
                return p
        return None

    # =========================================================================
    # 2. CHẤM ĐIỂM DỰA TRÊN ĐÁP ÁN CÓ SẴN (DETERMINISTIC GRADING)
    # =========================================================================

    @staticmethod
    def _is_reading_answer_correct(user_raw: str, correct_raw: str) -> bool:
        """So khớp đáp án Reading (trắc nghiệm chữ cái & điền từ có biến thể `/` / khoảng trắng)."""
        clean_user = str(user_raw or "").strip()
        clean_corr = str(correct_raw or "").strip()
        norm_user = " ".join(clean_user.lower().split())
        norm_corr = " ".join(clean_corr.lower().split())
        valid_variants = [ans.strip() for ans in norm_corr.split("/") if ans.strip()]
        return bool(norm_user) and (
            norm_user == norm_corr
            or norm_user in valid_variants
            or clean_user.upper() == clean_corr.upper()
            or clean_user.lower() == clean_corr.lower()
        )

    def _persist_reading_attempt(
        self,
        user_id: Optional[int],
        test_id: str,
        passage_id: Optional[str],
        total_questions: int,
        correct_count: int,
        score_10: float,
        band_score: float,
        time_taken_seconds: Optional[int],
        user_answers: Dict[str, str],
    ) -> None:
        """Lưu lượt làm bài Reading vào MySQL nếu Repository & user_id hợp lệ khả dụng."""
        if user_id is None or int(user_id) <= 0:
            return
        if self._reading_repo is None or not hasattr(self._reading_repo, "save_attempt"):
            return
        try:
            self._reading_repo.save_attempt(
                {
                    "id": f"r_attempt_{uuid.uuid4().hex[:12]}",
                    "user_id": int(user_id),
                    "test_id": test_id,
                    "passage_id": passage_id,
                    "total_questions": total_questions,
                    "correct_count": correct_count,
                    "score_10": score_10,
                    "band_score": band_score,
                    "time_taken_seconds": time_taken_seconds,
                    "user_answers": dict(user_answers or {}),
                }
            )
        except Exception as exc:
            logger.warning(f"Không thể lưu kết quả thi Reading vào DB (chạy tiếp offline): {exc}")

    def get_user_attempts(self, user_id: int) -> List[Dict[str, Any]]:
        """Lấy lịch sử các lượt làm bài thi đọc hiểu của học viên từ MySQL (nếu khả dụng)."""
        if int(user_id) <= 0:
            return []
        if self._reading_repo is None or not hasattr(self._reading_repo, "get_user_attempts"):
            return []
        try:
            return self._reading_repo.get_user_attempts(int(user_id)) or []
        except Exception as exc:
            logger.warning(f"Không thể truy vấn lịch sử Reading từ DB: {exc}")
            return []

    def grade_reading(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
        user_id: Optional[int] = None,
        _persist_attempt: bool = True,
    ) -> ReadingGradingResult:
        """
        Chấm điểm bài đọc hiểu đơn lẻ (hoặc 1 phần thi 13-14 câu).
        Hỗ trợ so khớp đáp án trắc nghiệm chữ cái và câu trả lời ngắn / điền từ.
        """
        total = len(passage.questions)
        if total == 0:
            return ReadingGradingResult(
                passage_id=passage.id,
                passage_title=passage.title,
                passage_number=passage.passage_number,
                total_questions=0,
                correct_count=0,
                score_10=0.0,
                band_score=1.0,
                percentage=0.0,
                time_taken_seconds=time_taken_seconds,
                summary_feedback="Không có câu hỏi để chấm điểm.",
                details=[],
            )

        correct_count = 0
        details: List[ReadingQuestionResult] = []

        for q in passage.questions:
            user_raw = str(user_answers.get(q.id, "")).strip()
            correct_raw = str(q.correct_option).strip()
            is_correct = self._is_reading_answer_correct(user_raw, correct_raw)
            if is_correct:
                correct_count += 1

            details.append(
                ReadingQuestionResult(
                    question_id=q.id,
                    stem=q.stem,
                    user_answer=user_raw or "Chưa trả lời",
                    correct_answer=q.correct_option,
                    is_correct=is_correct,
                    options=q.options,
                    explanation=q.explanation,
                )
            )

        percentage = round((correct_count / total) * 100, 1)
        score_10 = round((correct_count / total) * 10.0, 1)
        band_score = calculate_ielts_band_score(correct_count=correct_count, total_questions=total)

        if percentage == 100.0:
            feedback = "Xuất sắc! Bạn đã trả lời chính xác toàn bộ các câu hỏi trong bài đọc."
        elif percentage >= 80.0:
            feedback = "Rất tốt! Khả năng đọc hiểu và nắm bắt từ khóa của bạn đạt phong độ cao."
        elif percentage >= 60.0:
            feedback = "Khá tốt! Bạn đã nắm được ý chính nhưng cần lưu ý các bẫy chi tiết."
        else:
            feedback = "Cần cố gắng thêm! Hãy xem kỹ phần trích dẫn dẫn chứng của Gia sư AI để rút kinh nghiệm."

        result = ReadingGradingResult(
            passage_id=passage.id,
            passage_title=passage.title,
            passage_number=passage.passage_number,
            total_questions=total,
            correct_count=correct_count,
            score_10=score_10,
            band_score=band_score,
            percentage=percentage,
            time_taken_seconds=time_taken_seconds,
            summary_feedback=feedback,
            details=details,
        )

        if _persist_attempt:
            self._persist_reading_attempt(
                user_id=user_id,
                test_id=getattr(passage, "test_id", "ielts_actual_test_01") or "ielts_actual_test_01",
                passage_id=passage.id,
                total_questions=total,
                correct_count=correct_count,
                score_10=score_10,
                band_score=band_score,
                time_taken_seconds=time_taken_seconds,
                user_answers=user_answers,
            )

        return result

    def grade_full_test(
        self,
        test: ReadingTest,
        user_answers: Dict[str, str],
        selected_passage_numbers: Optional[List[int]] = None,
        time_taken_seconds: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> ReadingTestGradingResult:
        """
        Chấm điểm Toàn bộ Đề thi (Full Test - 40 câu)
        hoặc tập hợp các Passage được học sinh tích chọn làm.
        """
        target_passages = test.passages
        if selected_passage_numbers:
            target_passages = [p for p in test.passages if p.passage_number in selected_passage_numbers]

        passage_results: List[ReadingGradingResult] = []
        total_questions = sum(len(p.questions) for p in target_passages)
        total_correct = 0

        for p in target_passages:
            res = self.grade_reading(passage=p, user_answers=user_answers, _persist_attempt=False)
            total_correct += res.correct_count
            passage_results.append(res)

        percentage = round((total_correct / total_questions) * 100, 1) if total_questions > 0 else 0.0
        score_10 = round((total_correct / total_questions) * 10.0, 1) if total_questions > 0 else 0.0
        band_score = calculate_ielts_band_score(correct_count=total_correct, total_questions=total_questions)

        feedback = f"Bạn đạt IELTS Reading Band {band_score} với {total_correct}/{total_questions} câu đúng."

        result = ReadingTestGradingResult(
            test_id=test.id,
            test_title=test.title,
            total_questions=total_questions,
            correct_count=total_correct,
            score_10=score_10,
            band_score=band_score,
            percentage=percentage,
            time_taken_seconds=time_taken_seconds,
            summary_feedback=feedback,
            passage_results=passage_results,
        )

        if total_questions > 0:
            single_pid = target_passages[0].id if len(target_passages) == 1 else None
            self._persist_reading_attempt(
                user_id=user_id,
                test_id=test.id,
                passage_id=single_pid,
                total_questions=total_questions,
                correct_count=total_correct,
                score_10=score_10,
                band_score=band_score,
                time_taken_seconds=time_taken_seconds,
                user_answers=user_answers,
            )

        return result

    # =========================================================================
    # 3. GIA SƯ AI GIẢI THÍCH LỖI SAI & HỎI ĐÁP 1-1
    # =========================================================================

    def explain_question_with_ai(
        self,
        passage: ReadingPassage,
        question_id: str,
        user_answer: str,
        user_id: str = "student_01",
    ) -> ReadingExplanationResult:
        """
        Gia sư AI phân tích chuyên sâu cho 1 câu hỏi đọc hiểu:
        - Lý do đáp án đúng / sai
        - Trích dẫn câu chứa manh mối trong bài đọc
        - Mở rộng từ vựng hoặc bẫy đề thi
        - Fallback an toàn về explanation có sẵn khi AI gặp sự cố.
        """
        target_q = next((q for q in passage.questions if q.id == question_id), None)
        if not target_q:
            return ReadingExplanationResult(
                question_id=question_id,
                user_answer=user_answer,
                correct_answer="",
                is_correct=False,
                error_analysis="Không tìm thấy câu hỏi trong bài đọc.",
                evidence_quote="",
            )

        clean_user_ans = str(user_answer or "").strip()
        is_correct = self._is_reading_answer_correct(clean_user_ans, target_q.correct_option)

        prompt = f"""Bạn là Gia sư Tiếng Anh IELTS Reading chuyên nghiệp.
Nhiệm vụ: Giải thích chi tiết câu hỏi đọc hiểu dưới đây cho học sinh.

[ĐOẠN VĂN]:
{passage.passage}

[CÂU HỎI]:
- Loại câu: {target_q.type}
- Nội dung: {target_q.stem}
- Các lựa chọn: {target_q.options}
- Đáp án đúng của đề thi: {target_q.correct_option}
- Đáp án học sinh đã chọn: {clean_user_ans}
- Đánh giá: {"ĐÚNG" if is_correct else "SAI"}

Vui lòng trả lời bằng tiếng Việt theo 3 phần rõ ràng:
### 🔍 Phân tích Lời giải:
(Phân tích vì sao phương án học sinh chọn là đúng/sai)

### 📌 Trích dẫn Dẫn chứng từ Bài đọc:
(Trích nguyên văn câu hoặc đoạn chứa manh mối chứng minh đáp án)

### 💡 Kiến thức Mở rộng:
(Từ vựng, từ đồng nghĩa hoặc bẫy đề thi cần ghi nhớ)
"""
        safe_uid = str(user_id or "student_01")

        try:
            chat_res = self._adapter.call_api_chat(
                query=prompt,
                user_id=safe_uid,
                conversation_id=f"reading_expl_{safe_uid}_{passage.id}_{question_id}",
                max_output_tokens=1200,
            )
            full_text = (chat_res.answer or "").strip() if chat_res else ""
            if not full_text:
                raise AIServiceUnavailableError("Gia sư AI chưa trả về lời giải thích.")

            m_analysis = re.search(r"### 🔍 Phân tích[^\n]*\n(.*?)(?=### 📌|$)", full_text, re.DOTALL)
            m_quote = re.search(r"### 📌 Trích dẫn[^\n]*\n(.*?)(?=### 💡|$)", full_text, re.DOTALL)
            m_ext = re.search(r"### 💡 Kiến thức[^\n]*\n(.*)", full_text, re.DOTALL)

            analysis = m_analysis.group(1).strip() if m_analysis else full_text
            raw_quote = m_quote.group(1).strip() if m_quote else target_q.explanation
            quote = f"Trích dẫn Dẫn chứng: {raw_quote}" if "Trích dẫn" not in raw_quote else raw_quote
            extended = m_ext.group(1).strip() if m_ext else ""

            return ReadingExplanationResult(
                question_id=question_id,
                user_answer=clean_user_ans,
                correct_answer=target_q.correct_option,
                is_correct=is_correct,
                error_analysis=analysis,
                evidence_quote=quote,
                extended_knowledge=extended,
            )

        except Exception as exc:
            logger.warning(f"Lỗi gọi AI giải thích reading ({exc}). Kích hoạt Fallback.")
            status_text = (
                "Bạn đã chọn chính xác!"
                if is_correct
                else f"Phương án bạn chọn ({clean_user_ans or 'Chưa trả lời'}) chưa chính xác. Đáp án đúng là {target_q.correct_option}."
            )
            return ReadingExplanationResult(
                question_id=question_id,
                user_answer=clean_user_ans,
                correct_answer=target_q.correct_option,
                is_correct=is_correct,
                error_analysis=status_text,
                evidence_quote=f"Dẫn chứng từ bài đọc: {target_q.explanation}",
                extended_knowledge="Lưu ý: Đang hiển thị lời giải tiêu chuẩn từ hệ thống.",
            )

    def ask_ai_about_passage(
        self,
        passage: ReadingPassage,
        user_query: str,
        user_id: str = "student_01",
        conversation_id: Optional[str] = None,
    ) -> str:
        """Hỏi đáp tự do 1-1 với Gia sư AI về nội dung hoặc từ vựng trong bài đọc."""
        clean_query = str(user_query or "").strip()
        if not clean_query:
            return "Bạn hãy nhập câu hỏi về bài đọc để Gia sư AI hỗ trợ nhé!"

        prompt = f"""Bạn là Gia sư Tiếng Anh AI hỗ trợ học sinh đọc hiểu bài viết sau:

[NỘI DUNG BÀI ĐỌC]:
{passage.passage}

[CÂU HỎI CỦA HỌC SINH]:
{clean_query}

Hãy trả lời học sinh một cách tận tình, dễ hiểu bằng tiếng Việt kèm trích dẫn tiếng Anh từ bài đọc nếu cần thiết.
"""
        safe_uid = str(user_id or "student_01")
        conv_id = conversation_id or f"reading_chat_{passage.id}_{safe_uid}"

        try:
            res = self._adapter.call_api_chat(
                query=prompt,
                user_id=safe_uid,
                conversation_id=conv_id,
                max_output_tokens=1024,
            )
            return res.answer if res and res.answer else "Gia sư AI đã ghi nhận câu hỏi của bạn."
        except Exception as exc:
            return f"Gia sư AI tạm thời bận: {exc}. Bạn có thể xem lại đoạn văn bản tương ứng nhé!"

    # =========================================================================
    # 4. SINH BÀI TẬP ĐỌC HIỂU TỪ ĐOẠN VĂN TÙY CHỌN (AI GENERATION + FALLBACK)
    # =========================================================================

    def generate_reading_exercise(
        self,
        passage_text: str,
        question_type: str = "MATCHING_HEADINGS",
        count: int = 5,
        level: str = "IELTS 6.5",
    ) -> ReadingPassage:
        """
        Sinh bài tập đọc hiểu tự động từ đoạn văn người dùng cung cấp qua LLM.
        Nếu mất mạng hoặc AI lỗi, tự động bốc 1 bài fallback tương ứng trong ngân hàng.
        """
        clean_passage = passage_text.strip()
        if not clean_passage:
            return self._fallback_passages[0] if self._fallback_passages else ReadingPassage(
                id="empty",
                title="Vui lòng nhập đoạn văn",
                passage="",
            )

        prompt = self._build_reading_prompt(
            passage_text=clean_passage,
            question_type=question_type,
            count=count,
            level=level,
        )

        try:
            if isinstance(self._adapter, DifyAdapter):
                llm_response = self._adapter.call_api_chat(
                    query=prompt,
                    user_id="reading_generator",
                )
            else:
                llm_response = self._adapter.call_api_generate_quiz(prompt)

            if not llm_response.success or not llm_response.raw_text:
                raise AIServiceUnavailableError("LLM không phản hồi nội dung bài đọc.")

            return self._parse_ai_reading_response(
                raw_text=llm_response.raw_text,
                original_passage=clean_passage,
                question_type=question_type,
                level=level,
            )

        except Exception as exc:
            logger.warning(f"Lỗi sinh bài đọc từ AI ({type(exc).__name__}: {exc}). Kích hoạt Fallback.")
            for p in self._fallback_passages:
                if question_type in p.supported_types:
                    return p
            return self._fallback_passages[0] if self._fallback_passages else ReadingPassage(
                id="fallback_default",
                title="Bài đọc dự phòng",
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
                "options BẮT BUỘC chỉ có 3 phương án: {'A': 'TRUE', 'B': 'FALSE', 'C': 'NOT GIVEN'}."
            ),
            "YES_NO_NOT_GIVEN": (
                "Yêu cầu tạo dạng YES / NO / NOT GIVEN: Hỏi về quan điểm, nhận định của tác giả bài viết. "
                "options BẮT BUỘC chỉ có 3 phương án: {'A': 'YES', 'B': 'NO', 'C': 'NOT GIVEN'}."
            ),
            "MULTIPLE_CHOICE": (
                "Yêu cầu tạo dạng MULTIPLE CHOICE 4 lựa chọn: Hỏi về Ý chính (Main Idea), Chi tiết (Detail), hoặc Từ vựng theo ngữ cảnh. "
                "options gồm 4 lựa chọn A, B, C, D."
            ),
            "MATCHING_INFORMATION": (
                "Yêu cầu tạo dạng MATCHING INFORMATION TO PARAGRAPHS: Hỏi xem thông tin cụ thể nằm ở đoạn văn nào (Paragraph A, B, C, D...)."
            ),
            "MATCHING_FEATURES": (
                "Yêu cầu tạo dạng MATCHING FEATURES: Nối các nhận định hoặc phát hiện nghiên cứu với nhà khoa học / trường đại học / hệ thống cụ thể."
            ),
            "SUMMARY_COMPLETION": (
                "Yêu cầu tạo dạng SUMMARY COMPLETION: Điền từ còn thiếu vào câu tóm tắt dựa trên đoạn văn."
            ),
            "SHORT_ANSWER": (
                "Yêu cầu tạo dạng SHORT ANSWER: Câu hỏi yêu cầu trả lời ngắn từ 1 đến 2 từ có trong bài đọc."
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
2. 'correct_option' phải là đáp án chính xác ('A', 'B', 'C', 'D' hoặc từ vựng cần điền).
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
        seen_ids: Set[str] = set()
        allows_empty_options = question_type in (
            ReadingQuestionType.SHORT_ANSWER.value,
            ReadingQuestionType.SUMMARY_COMPLETION.value,
        )

        for idx, q_data in enumerate(questions_raw, start=1):
            raw_opts = q_data.get("options") or {}
            if not isinstance(raw_opts, dict):
                continue
            opts = {
                str(k).upper().strip(): str(v).strip()
                for k, v in raw_opts.items()
                if str(k).strip() and str(v).strip()
            }
            if not opts and not allows_empty_options:
                continue

            qid = str(q_data.get("id") or f"ai_q_{idx}").strip() or f"ai_q_{idx}"
            if qid in seen_ids:
                qid = f"ai_q_{idx}_{len(seen_ids) + 1}"
            seen_ids.add(qid)

            q_stem = str(q_data.get("stem") or f"Question {idx}")
            raw_corr = str(q_data.get("correct_option") or ("A" if opts else "")).strip()
            if opts:
                if raw_corr.upper() in opts:
                    corr = raw_corr.upper()
                else:
                    corr = list(opts.keys())[0]
            else:
                corr = raw_corr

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
            id=f"ai_gen_{uuid.uuid4().hex[:8]}",
            title=title,
            topic=topic,
            level=level,
            passage=original_passage,
            questions=parsed_questions,
            supported_types=[question_type],
            is_ai_generated=True,
        )
