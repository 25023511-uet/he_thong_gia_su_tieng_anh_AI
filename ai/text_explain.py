import sys
import os
from dotenv import load_dotenv

# Thêm thư mục gốc của dự án vào hệ thống để Python nhận diện được package
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

# Import các class sau khi đã add path
from adapters import get_llm_adapter
from prompt_builder import PromptBuilder
from models.quiz_models import Question

load_dotenv(os.path.join(parent_dir, '.env')) # Load file .env từ thư mục gốc

def run_test():
    # Ép môi trường chạy Dify
    os.environ["AI_PROVIDER"] = "dify"
    
    adapter = get_llm_adapter()
    print(f"[INFO] Đang khởi tạo bộ chuyển đổi: {type(adapter).__name__}")

    # 1. Tạo dữ liệu câu hỏi giả lập
    mock_question = Question(
        node_id="N4",
        content="She usually ___ to the library on Saturday mornings.",
        options={
            "A": "go",
            "B": "goes",
            "C": "went",
            "D": "going"
        },
        correct_option="B",
        static_explanation="Chủ ngữ 'She' là ngôi thứ 3 số ít."
    )

    # 2. Đóng gói JSON Payload
    prompt = PromptBuilder.build_explain_error_prompt(
        question=mock_question,
        selected_wrong_option="A",
        node_name="Thì Hiện tại đơn"
    )
    print(f"[INFO] Payload gửi đi:\n{prompt}\n")

    print("[INFO] Đang gửi request lên Dify, vui lòng đợi (có thể mất 5-10s)...")
    try:
        # 3. Bắn thẳng API
        response = adapter.call_api_explain(prompt)
        print("\n============= JSON KẾT QUẢ TỪ DIFY =============")
        print(response.raw_text)
        print("================================================")
        print(f"[INFO] Thời gian phản hồi: {response.latency_ms} ms")
        print(f"[INFO] Trạng thái thành công: {response.success}")
    except Exception as e:
        print(f"[ERROR] Quá trình kiểm thử thất bại: {e}")

if __name__ == "__main__":
    run_test()