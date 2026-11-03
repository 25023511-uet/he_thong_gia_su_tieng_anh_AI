import sys
import os
from dotenv import load_dotenv


# Thêm thư mục gốc của dự án vào hệ thống để Python nhận diện được package 'config'
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# Import các class sau khi đã add path
from adapters import get_llm_adapter
from prompt_builder import PromptBuilder

load_dotenv(os.path.join(parent_dir, '.env')) # Load file .env từ thư mục gốc

def run_test():
    adapter = get_llm_adapter()
    print(f"[INFO] Đang khởi tạo bộ chuyển đổi: {type(adapter).__name__}")

    prompt = PromptBuilder.build_generate_quiz_prompt(
        node_id="N4",
        node_name="Thì Hiện tại đơn",
        count=5,
        weakness_score=7.0
    )
    print(f"[INFO] Payload gửi đi:\n{prompt}\n")

    print("[INFO] Đang gửi request lên Dify, vui lòng đợi (có thể mất 5-10s)...")
    try:
        response = adapter.call_api_generate_quiz(prompt)
        print("\n============= JSON KẾT QUẢ TỪ DIFY =============")
        print(response.raw_text)
        print("================================================")
        print(f"[INFO] Thời gian phản hồi: {response.latency_ms} ms")
        print(f"[INFO] Trạng thái thành công: {response.success}")
    except Exception as e:
        print(f"[ERROR] Quá trình kiểm thử thất bại: {e}")

if __name__ == "__main__":
    run_test()