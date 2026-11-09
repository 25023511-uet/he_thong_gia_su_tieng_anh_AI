"""
Script kiểm thử Chatbot hỏi đáp 1-1 với Gia sư AI (Dify / Mock)
Chạy lệnh: python ai/test_chat_dify.py
"""

import os
import sys

# Thêm thư mục gốc của dự án vào sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# Đọc file .env an toàn
env_path = os.path.join(parent_dir, ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

from ai.adapters import get_llm_adapter
from services.ai_tutor_service import AITutorService


def run_chat_test():
    print("================================================================")
    print("🤖 BẮT ĐẦU KIỂM THỬ CHATBOT HỎI ĐÁP 1-1 (DIFY / MOCK)")
    print("================================================================")

    adapter = get_llm_adapter()
    print(f"[INFO] Adapter đang sử dụng: {type(adapter).__name__}")

    service = AITutorService(llm_adapter=adapter)

    # 1. Câu hỏi thứ nhất (Khởi tạo cuộc trò chuyện mới)
    question_1 = "Thầy ơi, phân biệt giúp em cấu trúc suggest V-ing và suggest that với ạ"
    print(f"\n[HS Hỏi 1]: {question_1}")

    res_1 = service.chat_with_tutor(user_id=1, message=question_1, conversation_id="")
    print(f"[Bot Đáp 1]:\n{res_1.answer}")
    print(f"[Mã hội thoại cấp phát]: {res_1.conversation_id}")
    print(f"[Độ trễ]: {res_1.latency_ms} ms")

    # 2. Câu hỏi thứ hai (Nối tiếp mạch trò chuyện qua conversation_id)
    question_2 = "Cho em 2 ví dụ cụ thể về suggest that đi thầy"
    print(f"\n[HS Hỏi 2]: {question_2}")

    res_2 = service.chat_with_tutor(user_id=1, message=question_2, conversation_id=res_1.conversation_id)
    print(f"[Bot Đáp 2]:\n{res_2.answer}")
    print(f"[Mã hội thoại duy trì]: {res_2.conversation_id}")
    print(f"[Độ trễ]: {res_2.latency_ms} ms")

    assert res_1.conversation_id != ""
    assert res_2.conversation_id != ""
    print("\n✅ KIỂM THỬ CHATBOT HOÀN TẤT THÀNH CÔNG!")


if __name__ == "__main__":
    run_chat_test()
