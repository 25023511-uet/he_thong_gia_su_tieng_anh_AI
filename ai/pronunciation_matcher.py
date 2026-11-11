"""
Pronunciation Matcher Module (Module II - AI Core)
Thuật toán so khớp chuỗi từ vựng cục bộ cho chế độ Luyện đọc câu mẫu (Read-Aloud).
Sử dụng difflib.SequenceMatcher, xử lý 100% offline với thời gian thực thi < 5ms.
"""

from __future__ import annotations

import difflib
import re
from typing import List, Tuple

from models.dto import WordPronunciationDTO
from models.enums import WordPronunciationStatus


class PronunciationMatcher:
    """
    So khớp chuỗi từ giữa câu mẫu chuẩn và văn bản gỡ băng từ giọng đọc học sinh.
    Phân loại chính xác từng từ thành: CORRECT, MISPRONOUNCED, OMITTED, INSERTED.
    """

    @staticmethod
    def normalize_text(text: str) -> List[str]:
        """
        Chuẩn hóa văn bản:
        - Chuyển về chữ thường.
        - Loại bỏ toàn bộ dấu câu (chỉ giữ lại ký tự chữ cái, số và dấu gạch nối trong từ).
        - Tách thành danh sách từ đơn.
        """
        if not text:
            return []

        # Chuyển chữ thường
        cleaned = text.lower()
        # Loại bỏ các dấu câu thông dụng
        cleaned = re.sub(r"[^\w\s\'-]", " ", cleaned)
        # Tách từ và loại bỏ khoảng trắng thừa
        tokens = [token.strip("\'-") for token in cleaned.split()]
        return [t for t in tokens if t]

    @classmethod
    def align_and_score(
        cls,
        expected_text: str,
        spoken_text: str
    ) -> Tuple[float, List[WordPronunciationDTO]]:
        """
        So khớp câu phát âm của học sinh với câu chuẩn và tính điểm độ chính xác.

        Args:
            expected_text: Câu mẫu chuẩn (ví dụ: "She has lived in London for five years")
            spoken_text: Câu gỡ băng được từ giọng nói (ví dụ: "She live in London for five years")

        Returns:
            Tuple gồm:
            - pronunciation_accuracy_score (0.0 - 100.0)
            - word_breakdown: Danh sách WordPronunciationDTO biểu diễn trạng thái của từng từ.
        """
        expected_words = cls.normalize_text(expected_text)
        spoken_words = cls.normalize_text(spoken_text)

        if not expected_words:
            return 0.0, []

        matcher = difflib.SequenceMatcher(None, expected_words, spoken_words)
        breakdown: List[WordPronunciationDTO] = []
        correct_count = 0

        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for idx in range(i1, i2):
                    w = expected_words[idx]
                    breakdown.append(
                        WordPronunciationDTO(
                            word=w,
                            expected_word=w,
                            status=WordPronunciationStatus.CORRECT,
                        )
                    )
                    correct_count += 1

            elif tag == "replace":
                exp_slice = expected_words[i1:i2]
                spk_slice = spoken_words[j1:j2]

                # Tính toán ma trận độ tương đồng ngữ âm giữa các từ trong replace block
                candidates = []
                for ei, exp_w in enumerate(exp_slice):
                    for si, spk_w in enumerate(spk_slice):
                        sim = difflib.SequenceMatcher(None, exp_w, spk_w).ratio()
                        candidates.append((sim, ei, si))

                candidates.sort(key=lambda x: x[0], reverse=True)
                used_exp: dict[int, int] = {}
                used_spk: set[int] = set()

                for sim, ei, si in candidates:
                    if ei not in used_exp and si not in used_spk and sim >= 0.4:
                        used_exp[ei] = si
                        used_spk.add(si)

                # Giữ nguyên thứ tự câu mẫu
                for ei, exp_w in enumerate(exp_slice):
                    if ei in used_exp:
                        si = used_exp[ei]
                        breakdown.append(
                            WordPronunciationDTO(
                                word=spk_slice[si],
                                expected_word=exp_w,
                                status=WordPronunciationStatus.MISPRONOUNCED,
                            )
                        )
                    else:
                        breakdown.append(
                            WordPronunciationDTO(
                                word="",
                                expected_word=exp_w,
                                status=WordPronunciationStatus.OMITTED,
                            )
                        )

                # Các từ nói thừa không khớp với từ mẫu nào
                for si, spk_w in enumerate(spk_slice):
                    if si not in used_spk:
                        breakdown.append(
                            WordPronunciationDTO(
                                word=spk_w,
                                expected_word="",
                                status=WordPronunciationStatus.INSERTED,
                            )
                        )

            elif tag == "delete":
                for idx in range(i1, i2):
                    breakdown.append(
                        WordPronunciationDTO(
                            word="",
                            expected_word=expected_words[idx],
                            status=WordPronunciationStatus.OMITTED,
                        )
                    )

            elif tag == "insert":
                for idx in range(j1, j2):
                    breakdown.append(
                        WordPronunciationDTO(
                            word=spoken_words[idx],
                            expected_word="",
                            status=WordPronunciationStatus.INSERTED,
                        )
                    )

        # Tính điểm chính xác phát âm: Tỷ lệ từ đọc đúng trên tổng số từ mong đợi
        score = round((correct_count / len(expected_words)) * 100.0, 1)
        score = max(0.0, min(100.0, score))

        return score, breakdown
