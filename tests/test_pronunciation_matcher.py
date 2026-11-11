"""
Unit tests for PronunciationMatcher (Module II - Speaking Coach)
Kiểm thử thuật toán so khớp chuỗi từ và tính điểm phát âm (Read-Aloud).
"""

import unittest

from ai.pronunciation_matcher import PronunciationMatcher
from models.enums import WordPronunciationStatus


class TestPronunciationMatcher(unittest.TestCase):
    """Kiểm thử thuật toán so khớp PronunciationMatcher."""

    def test_exact_match(self):
        """Khớp hoàn toàn 100% các từ."""
        expected = "She has lived in London for five years."
        spoken = "She has lived in London for five years"

        score, breakdown = PronunciationMatcher.align_and_score(expected, spoken)

        self.assertEqual(score, 100.0)
        self.assertEqual(len(breakdown), 8)
        for item in breakdown:
            self.assertEqual(item.status, WordPronunciationStatus.CORRECT)
            self.assertEqual(item.word, item.expected_word)

    def test_omission_of_word(self):
        """Học sinh đọc thiếu từ 'has'."""
        expected = "She has lived in London"
        spoken = "She lived in London"

        score, breakdown = PronunciationMatcher.align_and_score(expected, spoken)

        # 4 từ đúng trên 5 từ mẫu -> 80.0 điểm
        self.assertEqual(score, 80.0)
        statuses = [item.status for item in breakdown]
        self.assertIn(WordPronunciationStatus.OMITTED, statuses)

        # Tìm từ bị bỏ sót
        omitted_item = next(item for item in breakdown if item.status == WordPronunciationStatus.OMITTED)
        self.assertEqual(omitted_item.expected_word, "has")

    def test_mispronunciation(self):
        """Học sinh đọc sai 'lived' thành 'live'."""
        expected = "She has lived in London"
        spoken = "She has live in London"

        score, breakdown = PronunciationMatcher.align_and_score(expected, spoken)

        # 4 từ đúng trên 5 từ mẫu -> 80.0 điểm
        self.assertEqual(score, 80.0)
        mispronounced = [item for item in breakdown if item.status == WordPronunciationStatus.MISPRONOUNCED]
        self.assertEqual(len(mispronounced), 1)
        self.assertEqual(mispronounced[0].word, "live")
        self.assertEqual(mispronounced[0].expected_word, "lived")

    def test_inserted_word(self):
        """Học sinh nói chèn thêm từ 'very'."""
        expected = "I like apples"
        spoken = "I really like apples"

        score, breakdown = PronunciationMatcher.align_and_score(expected, spoken)

        statuses = [item.status for item in breakdown]
        self.assertIn(WordPronunciationStatus.INSERTED, statuses)
        inserted = next(item for item in breakdown if item.status == WordPronunciationStatus.INSERTED)
        self.assertEqual(inserted.word, "really")

    def test_empty_input(self):
        """Xử lý an toàn khi đầu vào rỗng."""
        score, breakdown = PronunciationMatcher.align_and_score("", "")
        self.assertEqual(score, 0.0)
        self.assertEqual(breakdown, [])


if __name__ == "__main__":
    unittest.main()
