import sys
import os
from dotenv import load_dotenv

# Thêm thư mục gốc vào sys.path để Python nhận diện các package
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from adapters import get_llm_adapter
from prompt_builder import PromptBuilder

load_dotenv(os.path.join(parent_dir, '.env'))


def run_test():
    # Ép môi trường chạy Dify
    os.environ["AI_PROVIDER"] = "dify"

    adapter = get_llm_adapter()
    print(f"[INFO] Đang khởi tạo bộ chuyển đổi: {type(adapter).__name__}")

    # ----------------------------------------------------------------
    # Lượt 1: Bắt đầu hội thoại mới (conversation_id = None)
    # Gắn kèm ngữ cảnh học tập vào tin nhắn đầu tiên
    # ----------------------------------------------------------------
    context_prefix = PromptBuilder.build_chat_system_prompt(
        focus_node_name="Thì Hiện tại đơn (Present Simple)",
        target_node_name="Câu bị động cơ bản (Passive Voice)",
        weakness_score=7.5,
    )

    first_message = "Phân biệt 'since' và 'for' trong tiếng Anh như thế nào?"
    full_first_message = context_prefix + first_message if context_prefix else first_message

    print(f"\n[INFO] Tin nhắn gửi đi (lượt 1):\n{full_first_message}\n")
    print("[INFO] Đang gửi request lên Dify Chatbot, vui lòng đợi...")

    try:
        # Lượt 1 — conversation_id=None → tạo hội thoại mới
        response1 = adapter.call_api_chat(
            user_message=full_first_message,
            conversation_id=None,
        )
        print("\n============= PHẢN HỒI CHATBOT (Lượt 1) =============")
        print(response1.raw_text)
        print("======================================================")
        print(f"[INFO] Thời gian phản hồi : {response1.latency_ms} ms")
        print(f"[INFO] Model               : {response1.model_name}")
        print(f"[INFO] Thành công          : {response1.success}")

        # Lấy conversation_id Dify để tiếp tục hội thoại (lưu trong error_message)
        conv_id = response1.error_message
        print(f"[INFO] conversation_id     : {conv_id}")

        # ----------------------------------------------------------------
        # Lượt 2: Tiếp tục hội thoại (truyền conversation_id cũ)
        # ----------------------------------------------------------------
        second_message = "Cho tôi thêm 2 ví dụ cụ thể về 'since' nhé?"
        print(f"\n[INFO] Tin nhắn gửi đi (lượt 2): {second_message}")
        print("[INFO] Đang gửi request lượt 2...")

        response2 = adapter.call_api_chat(
            user_message=second_message,
            conversation_id=conv_id,
        )
        print("\n============= PHẢN HỒI CHATBOT (Lượt 2 - Multi-turn) =============")
        print(response2.raw_text)
        print("====================================================================")
        print(f"[INFO] Thời gian phản hồi : {response2.latency_ms} ms")
        print(f"[INFO] conversation_id mới: {response2.error_message}")

    except Exception as e:
        print(f"\n[ERROR] Quá trình kiểm thử thất bại: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_test()
