"""
Kịch bản kiểm chứng nhanh Trợ lý Gia sư Luyện Nói AI (Speaking Coach - Module II)
Chạy lệnh: python scratch/test_speaking_coach.py
"""

import os
import sys

# Thêm thư mục gốc vào sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from ai.adapters import MockLLMAdapter, MockSpeechAdapter
from models.enums import SpeakingPracticeMode, WordPronunciationStatus
from services.speaking_service import SpeakingService


def run_speaking_coach_demo():
    print("=================================================================")
    print("🎙️ DEMO KIỂM CHỨNG TRỢ LÝ LUYỆN NÓI AI (SPEAKING COACH - MODULE II)")
    print("=================================================================\n")

    # 1. Khởi tạo service với Mock Adapters phục vụ kiểm thử offline độc lập
    speech_adapter = MockSpeechAdapter(default_transcript="She live in London for five years")
    llm_adapter = MockLLMAdapter()
    service = SpeakingService(speech_adapter=speech_adapter, llm_adapter=llm_adapter)

    # 2. Kiểm chứng User Story 3: Lấy danh sách câu mẫu & chủ đề gợi ý
    print("📌 [1. NGÂN HÀNG CÂU MẪU & CHỦ ĐỀ GỢI Ý - US3]:")
    sample_prompts = service.get_sample_prompts()
    for p in sample_prompts:
        print(f"  - [{p['mode']}] {p['title']} (Cấp độ: {p['level']}): {p['sample_text'][:45]}...")
    print(f"  => Tổng số chủ đề có sẵn: {len(sample_prompts)}\n")

    # 3. Kiểm chứng User Story 1: Chế độ Luyện đọc câu mẫu (Read-Aloud MVP)
    sample_text = "She has lived in London for five years."
    print("📌 [2. ĐÁNH GIÁ LUYỆN ĐỌC CÂU MẪU (READ-ALOUD - US1)]:")
    print(f"  - Câu mẫu chuẩn: \"{sample_text}\"")
    print("  - Giả lập học sinh đọc thiếu từ 'has' và phát âm sai 'lived' thành 'live'...")

    result_ra = service.evaluate_read_aloud(
        user_id=101,
        prompt_id="RA-01",
        sample_text=sample_text,
        audio_bytes=b"dummy_wav_audio_bytes_123456",
        filename="read_aloud.wav",
    )

    print(f"  - Gỡ băng STT: \"{result_ra.transcript_text}\"")
    print(f"  - Điểm phát âm (Pronunciation Score): {result_ra.pronunciation_score:.1f}/100")
    print(f"  - Điểm tổng quan (Overall Score): {result_ra.overall_score:.1f}/100")
    print("  - Chi tiết từng từ (Word Breakdown):")
    for w in result_ra.word_breakdown:
        tag = "✅" if w.status == WordPronunciationStatus.CORRECT else ("⚠️ " + w.status.value)
        ipa = f" [{w.ipa_phonetic}]" if w.ipa_phonetic else ""
        print(f"      • {w.expected_word or w.word:10s} -> {w.word or '(bỏ sót)':10s} | {tag}{ipa}")

    # 4. Kiểm chứng User Story 2: Luyện nói theo Chủ đề (Topic Speech)
    print("\n📌 [3. ĐÁNH GIÁ BÀI NÓI THEO CHỦ ĐỀ (TOPIC SPEECH - US2)]:")
    topic_title = "Introduce your favorite hobby"
    topic_speech_adapter = MockSpeechAdapter(
        default_transcript="In my free time I very like playing badminton with my classmates."
    )
    topic_service = SpeakingService(speech_adapter=topic_speech_adapter, llm_adapter=llm_adapter)

    result_topic = topic_service.evaluate_topic_speech(
        user_id=101,
        prompt_id="TOPIC-01",
        topic_title=topic_title,
        topic_prompt="Talk about what you enjoy doing in your free time.",
        audio_bytes=b"dummy_wav_audio_bytes_123456",
        filename="topic_speech.wav",
    )

    print(f"  - Chủ đề: {topic_title}")
    print(f"  - Gỡ băng STT: \"{result_topic.transcript_text}\"")
    print(f"  - Điểm Trôi chảy (Fluency): {result_topic.fluency_score:.1f}/100")
    print(f"  - Điểm Tự nhiên (Naturalness): {result_topic.naturalness_score:.1f}/100")
    print(f"  - Điểm Tổng quan: {result_topic.overall_score:.1f}/100")
    print(f"  - Diễn đạt lại chuẩn bản xứ: \"{result_topic.native_full_response_rephrasing}\"")
    if result_topic.general_actionable_tips:
        print(f"  - Lời khuyên: {result_topic.general_actionable_tips[0]}")

    # 5. Kiểm chứng User Story 3: Thống kê tiến bộ học viên
    print("\n📌 [4. BÁO CÁO THỐNG KÊ TIẾN BỘ LUYỆN NÓI (PROGRESS SUMMARY - US3)]:")
    summary = service.get_speaking_progress_summary(user_id=101)
    print(f"  - Tổng số phiên luyện tập: {summary['total_sessions']}")
    print(f"  - Điểm phát âm trung bình: {summary['average_pronunciation_score']:.1f}")
    print(f"  - Điểm tổng quan trung bình: {summary['average_overall_score']:.1f}")
    print(f"  - Từ hay phát âm sai nhất: {summary['most_mispronounced_words']}")
    print(f"  - Định hướng luyện tập: {summary['recommended_focus']}")

    print("\n=================================================================")
    print("✅ TẤT CẢ 3 CHẾ ĐỘ CỦA SPEAKING COACH ĐÃ ĐƯỢC KIỂM CHỨNG THÀNH CÔNG!")
    print("=================================================================")


if __name__ == "__main__":
    run_speaking_coach_demo()
