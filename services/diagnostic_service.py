"""
Diagnostic Service Module
Quản lý khảo thí và đánh giá năng lực ban đầu của học sinh:
1. Tạo phiên làm bài kiểm tra đầu vào (Diagnostic Test) phủ đều 8 nút kiến thức
2. Chấm điểm và phân tích điểm yếu ban đầu (set_initial_weakness)
3. Xác định danh sách lỗ hổng kiến thức và gợi ý nút cần củng cố đầu tiên (focus_node)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from models.dto import DiagnosticSummary
from models.enums import QuizType
from models.progress import UserProgress
from models.quiz_models import Question, QuizAnswer, QuizSession
from utils.exceptions import DuplicateSubmissionError, ValidationError

# Ánh xạ phân cấp mức độ (Tier) của 8 nút kiến thức tiếng Anh
NODE_TIER_MAP: Dict[str, int] = {
    "N1": 1, "N2": 1, "N3": 1,  # Cấp 1: Nền tảng gốc
    "N4": 2, "N5": 2, "N6": 2,  # Cấp 2: Ứng dụng cơ bản
    "N7": 3, "N8": 3,           # Cấp 3: Cấu trúc phức hợp
}

DEFAULT_PASS_THRESHOLD = 3.50


class DiagnosticService:
    """
    Dịch vụ Khảo sát và Đánh giá Năng lực Đầu vào (Diagnostic Test).
    """

    def __init__(
        self,
        question_repo: Optional[Any] = None,
        quiz_repo: Optional[Any] = None,
        progress_repo: Optional[Any] = None,
    ):
        self._question_repo = question_repo
        self._quiz_repo = quiz_repo
        self._progress_repo = progress_repo

    @staticmethod
    def calculate_initial_weakness(correct_count: int, total_count: int) -> float:
        """
        Công thức chuẩn hóa điểm yếu ban đầu (Thang 1.00 - 10.00):
        weakness_initial = round(1.0 + 9.0 * error_rate, 2)
        - Làm đúng 100% -> weakness = 1.00 (Thành thạo)
        - Làm đúng 50%  -> weakness = 5.50 (Trung bình)
        - Làm đúng 0%   -> weakness = 10.00 (Hổng kiến thức hoàn toàn)
        """
        if total_count <= 0:
            return 5.00

        correct = max(0, min(total_count, correct_count))
        error_rate = 1.0 - (correct / total_count)
        raw_weakness = 1.0 + 9.0 * error_rate
        return round(max(1.00, min(10.00, raw_weakness)), 2)

    def create_diagnostic_session(
        self,
        user_id: int,
        per_node_limit: int = 2,
        questions: Optional[List[Question]] = None,
    ) -> QuizSession:
        """
        Khởi tạo phiên làm bài kiểm tra đầu vào.
        Mỗi nút kiến thức (N1 đến N8) lấy `per_node_limit` câu hỏi (mặc định 2 câu/nút x 8 nút = 16 câu).
        """
        if user_id <= 0:
            raise ValidationError("user_id phải là số nguyên dương.", field_name="user_id")

        selected_questions: List[Question] = []

        if questions is not None and len(questions) > 0:
            selected_questions = questions
        elif self._question_repo is not None and hasattr(self._question_repo, "get_diagnostic_questions"):
            selected_questions = self._question_repo.get_diagnostic_questions(per_node_limit=per_node_limit)
        else:
            selected_questions = self._get_default_diagnostic_bank(per_node_limit=per_node_limit)

        session = QuizSession(
            user_id=user_id,
            quiz_type=QuizType.DIAGNOSTIC,
            total_questions=len(selected_questions),
            questions=selected_questions,
        )

        if self._quiz_repo is not None and hasattr(self._quiz_repo, "create_session"):
            session = self._quiz_repo.create_session(session)

        return session

    def set_initial_weakness(
        self,
        user_id: int,
        session: QuizSession,
        submitted_answers: Dict[int, str],
        pass_threshold: float = DEFAULT_PASS_THRESHOLD,
    ) -> DiagnosticSummary:
        """
        Chấm bài Diagnostic Test và phân tích ma trận điểm yếu:
        1. So khớp câu trả lời của từng câu
        2. Gom nhóm câu hỏi theo từng node_id (N1..N8)
        3. Tính toán weakness_score ban đầu cho từng nút
        4. Xác định danh sách weak_nodes (> pass_threshold) và mastered_nodes (<= pass_threshold)
        5. Gợi ý suggested_focus_node: ưu tiên cấp thấp hơn (Tier 1 trước Tier 2, 3),
           và trong cùng cấp thì ưu tiên nút có điểm yếu cao nhất.
        """
        if session.status.value == "COMPLETED":
            raise DuplicateSubmissionError(session.session_id or 0)

        # Gom nhóm câu hỏi theo node_id
        node_questions_map: Dict[str, List[Question]] = {}
        for q in session.questions:
            node_questions_map.setdefault(q.node_id, []).append(q)

        # Chấm từng câu hỏi
        session.answers.clear()
        node_stats: Dict[str, Dict[str, int]] = {
            node_id: {"correct": 0, "total": len(q_list)}
            for node_id, q_list in node_questions_map.items()
        }

        for order, q in enumerate(session.questions, start=1):
            q_id = q.question_id or order
            user_choice = submitted_answers.get(q_id, "").strip().upper()
            is_correct = q.is_correct(user_choice)

            if is_correct:
                node_stats[q.node_id]["correct"] += 1

            ans = QuizAnswer(
                session_id=session.session_id or 0,
                question_id=q_id,
                question_order=order,
                selected_option=user_choice if user_choice else None,
                is_correct=is_correct,
            )
            session.add_answer(ans)

        # Đánh dấu phiên thi hoàn tất
        session.mark_completed()

        # Tính điểm yếu ban đầu cho từng nút
        node_weakness_map: Dict[str, float] = {}
        weak_nodes: List[str] = []
        mastered_nodes: List[str] = []

        for node_id in sorted(node_stats.keys()):
            stats = node_stats[node_id]
            weakness = self.calculate_initial_weakness(stats["correct"], stats["total"])
            node_weakness_map[node_id] = weakness

            if weakness > pass_threshold:
                weak_nodes.append(node_id)
            else:
                mastered_nodes.append(node_id)

        # Thuật toán gợi ý focus_node:
        # Ưu tiên: Tier thấp nhất -> Điểm yếu cao nhất
        suggested_focus_node: Optional[str] = None
        if weak_nodes:
            def _sort_key(n_id: str):
                tier = NODE_TIER_MAP.get(n_id, 2)
                score = node_weakness_map.get(n_id, 5.0)
                # Sắp xếp tăng dần theo tier (1 trước, 2, 3 sau), và giảm dần theo điểm yếu (-score)
                return (tier, -score)

            sorted_weak = sorted(weak_nodes, key=_sort_key)
            suggested_focus_node = sorted_weak[0]

        # Lưu kết quả phiên thi (ưu tiên lưu kèm quiz_answers trong transaction) và cập nhật tiến độ vào CSDL
        if self._quiz_repo is not None:
            saved_with_answers = False
            if session.session_id and hasattr(self._quiz_repo, "save_submission"):
                try:
                    self._quiz_repo.save_submission(
                        session_id=session.session_id,
                        score=session.score_percentage,
                        correct_count=session.correct_count,
                        answers=session.answers,
                    )
                    saved_with_answers = True
                except Exception:
                    saved_with_answers = False

            if not saved_with_answers and hasattr(self._quiz_repo, "update_session_result"):
                try:
                    self._quiz_repo.update_session_result(session)
                except Exception:
                    pass

        if self._progress_repo is not None and hasattr(self._progress_repo, "bulk_upsert_progress"):
            try:
                progress_entities = [
                    UserProgress(
                        user_id=user_id,
                        node_id=n_id,
                        weakness_score=score,
                        is_unlocked=(NODE_TIER_MAP.get(n_id, 2) == 1 or score <= pass_threshold),
                    )
                    for n_id, score in node_weakness_map.items()
                ]
                self._progress_repo.bulk_upsert_progress(progress_entities)
            except Exception:
                pass

        summary = DiagnosticSummary(
            user_id=user_id,
            session_id=session.session_id or 0,
            total_questions=session.total_questions,
            correct_count=session.correct_count,
            score_percentage=session.score_percentage,
            node_weakness_map=node_weakness_map,
            weak_nodes=weak_nodes,
            mastered_nodes=mastered_nodes,
            suggested_focus_node=suggested_focus_node,
        )

        return summary

    @staticmethod
    def _get_default_diagnostic_bank(per_node_limit: int = 2) -> List[Question]:
        """Tạo ngân hàng 16 câu hỏi kiểm tra đầu vào bao quát cả 8 nút (N1..N8)"""
        full_bank = [
            # N1: Động từ To Be
            Question("N1", "She ___ a dedicated English teacher.", {"A": "is", "B": "are", "C": "am", "D": "be"}, "A", "Chủ ngữ số ít 'She' đi với 'is'."),
            Question("N1", "We ___ at home yesterday because it rained.", {"A": "was", "B": "were", "C": "are", "D": "been"}, "B", "Thì quá khứ với chủ ngữ 'We' dùng 'were'."),
            # N2: Trợ động từ
            Question("N2", "___ your brother work in a multinational company?", {"A": "Do", "B": "Does", "C": "Is", "D": "Are"}, "B", "Chủ ngữ số ít 'your brother' câu hỏi hiện tại đơn dùng 'Does'."),
            Question("N2", "I ___ not watch that movie last night.", {"A": "did", "B": "do", "C": "does", "D": "was"}, "A", "Thì quá khứ có 'last night' dùng trợ động từ 'did not'."),
            # N3: Động từ bất quy tắc (V3)
            Question("N3", "He has ___ his car keys again.", {"A": "lose", "B": "lost", "C": "losing", "D": "loses"}, "B", "Sau 'has' dùng Past Participle (V3) của lose là 'lost'."),
            Question("N3", "The glass was ___ by the careless boy.", {"A": "broken", "B": "broke", "C": "break", "D": "breaking"}, "A", "Câu bị động dùng V3 của break là 'broken'."),
            # N4: Thì Hiện tại đơn
            Question("N4", "Water ___ at 100 degrees Celsius.", {"A": "boil", "B": "boils", "C": "boiling", "D": "boiled"}, "B", "Chân lý tự nhiên chia thì hiện tại đơn, chủ ngữ số ít dùng 'boils'."),
            Question("N4", "They seldom ___ up late on weekdays.", {"A": "wake", "B": "wakes", "C": "woke", "D": "waking"}, "A", "Chủ ngữ số nhiều 'They' đi với động từ nguyên thể 'wake'."),
            # N5: Thì Hiện tại tiếp diễn
            Question("N5", "Listen! Someone ___ the piano beautifully upstairs.", {"A": "plays", "B": "is playing", "C": "are playing", "D": "played"}, "B", "Dấu hiệu 'Listen!' diễn tả hành động đang xảy ra: is playing."),
            Question("N5", "The children ___ board games in the living room now.", {"A": "play", "B": "are playing", "C": "is playing", "D": "plays"}, "B", "Dấu hiệu 'now' với danh từ số nhiều 'The children' dùng 'are playing'."),
            # N6: Thì Quá khứ đơn
            Question("N6", "Two days ago, my family ___ to Da Nang for vacation.", {"A": "go", "B": "went", "C": "has gone", "D": "goes"}, "B", "Dấu hiệu 'Two days ago' chia quá khứ đơn (V2 của go là 'went')."),
            Question("N6", "She ___ not attend the meeting yesterday morning.", {"A": "does", "B": "did", "C": "is", "D": "was"}, "B", "Phủ định thì quá khứ đơn dùng 'did not'."),
            # N7: Thì Hiện tại hoàn thành
            Question("N7", "We have known each other ___ five years.", {"A": "since", "B": "for", "C": "in", "D": "at"}, "B", "Đi với khoảng thời gian ('five years') dùng giới từ 'for'."),
            Question("N7", "She has lived in Paris ___ 2018.", {"A": "since", "B": "for", "C": "from", "D": "during"}, "A", "Đi với mốc thời gian xác định ('2018') dùng 'since'."),
            # N8: Câu bị động cơ bản
            Question("N8", "This beautiful novel ___ written by a famous author in 1990.", {"A": "is", "B": "was", "C": "were", "D": "has been"}, "B", "Thời điểm 'in 1990' trong quá khứ, chủ ngữ số ít 'This novel' dùng 'was'."),
            Question("N8", "The letters ___ delivered by the postman every morning.", {"A": "is", "B": "are", "C": "was", "D": "were"}, "B", "Thì hiện tại đơn bị động với chủ ngữ số nhiều 'The letters' dùng 'are'."),
        ]

        result: List[Question] = []
        for node_id in ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"):
            node_qs = [q for q in full_bank if q.node_id == node_id]
            result.extend(node_qs[:per_node_limit])
        return result

