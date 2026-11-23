# Hệ Thống Gia Sư Tiếng Anh Thông Minh (PrepAI English Tutor)

> **Dự án**: Bài tập lớn môn Trí tuệ Nhân tạo  
> **Kiến trúc**: Modular Monolith (Pluggable Provider Pattern) + Dual-Mode Persistence (MySQL + Offline JSON Fallback)  
> **Frameworks**: Python 3.11+, Streamlit, Pytest, Google Gemini LLM Adapter  

---

## 1. Giới Thiệu Tổng Quan

PrepAI là nền tảng gia sư tiếng Anh thông minh ứng dụng Trí tuệ Nhân tạo, hỗ trợ người học rèn luyện toàn diện các kỹ năng từ Ngữ pháp nền tảng đến Luyện thi IELTS chuẩn quốc tế (Reading, Listening, Speaking).

Hệ thống được thiết kế theo kiến trúc module hóa cao, tách biệt rõ ràng giữa các tầng:
- **Tầng Dữ liệu & Nhà cung cấp (Data & Provider Layer)**: `models/`, `repositories/`, `services/*_provider.py`
- **Tầng Nghiệp vụ (Service Layer)**: `services/`
- **Tầng Điều phối (Application / Controller Layer)**: `controllers/`
- **Tầng Giao diện (Presentation / View Layer)**: `ui/`
- **Tầng Trí tuệ nhân tạo (AI Layer)**: `ai/`

---

## 2. Các Phân Hệ Chức Năng Chính

### 2.1. Khảo Sát Năng Lực Đầu Vào (Diagnostic Assessment)
- Bài kiểm tra chẩn đoán 16 câu hỏi đa chiều.
- Phân tích điểm mạnh, điểm yếu và xây dựng lộ trình học tập cá nhân hóa trên Đồ thị tri thức (Knowledge Graph DAG).

### 2.2. Luyện Tập Ngữ Pháp Thích Ứng (Adaptive Grammar Practice)
- Luyện tập 5 câu hỏi ngẫu nhiên thích ứng theo trình độ học viên.
- Gia sư AI phân tích lỗi sai, giải thích quy tắc ngữ pháp và gợi ý bài tập khắc phục.

### 2.3. Luyện Thi IELTS Reading (IELTS Reading Coach)
- Mô phỏng bài thi đọc học thuật chuẩn Cambridge: **3 Passages với tổng cộng 40 câu hỏi**.
  - **Passage 1 (13 câu)**: `#[Reading] Multiple Choice`, `#[Reading] Matching Features`, `#[Reading] Short Answer`
  - **Passage 2 (13 câu)**: `#[Reading] Summary Completion`, `#[Reading] Matching Headings`, `#[Reading] Matching Features`
  - **Passage 3 (14 câu)**: `#[Reading] Yes/No/Not Given`, `#[Reading] Multiple Choice`, `#[Reading] Matching Information to Paragraphs`
- Chấm điểm xác định (Deterministic) 100% không độ trễ, không tốn token AI.
- Hỗ trợ làm trọn gói Full Test (60 phút) hoặc làm lẻ từng Passage.
- Gia sư AI phân tích bẫy đề thi, trích dẫn câu văn gốc và mở rộng từ vựng học thuật.

### 2.4. Luyện Thi IELTS Listening (IELTS Listening Room)
- Đề thi nghe 4 phần chuẩn Cambridge: **4 Recordings với tổng cộng 40 câu hỏi**.
  - **Recording 1 (10 câu)**: `#[Listening] Note/Form Completion`, `#[Listening] Table Completion`
  - **Recording 2 (10 câu)**: `#[Listening] Matching`
  - **Recording 3 (10 câu)**: `#[Listening] Matching`, `#[Listening] Map/Plan/Diagram Labelling`
  - **Recording 4 (10 câu)**: `#[Listening] Note/Form Completion`
- Trình phát âm thanh chống giật lag với `@st.fragment`.
- Tự động chuẩn hóa câu trả lời (ngày tháng, số điện thoại, giờ giấc, chính tả Anh-Mỹ).
- Chế độ làm bài linh hoạt: Full Test (30 phút) hoặc tích chọn làm riêng từng Recording.
- Gia sư AI chỉ rõ bẫy người nói tự sửa lời (self-correction) và giải thích audioscript.

### 2.5. Luyện Phát Âm & Nói (Speaking & Pronunciation)
- Tích hợp Speech Adapter (OpenAI Whisper / STT) và bộ so khớp phát âm `PronunciationMatcher`.
- Đánh giá theo 4 tiêu chí chấm điểm IELTS Speaking: Fluency, Lexical Resource, Grammatical Accuracy, Pronunciation.

---

## 3. Cài Đặt & Chạy Ứng Dụng

### Yêu cầu môi trường
- Python 3.10 trở lên (khuyên dùng Python 3.11).
- MySQL 8.0 (Tùy chọn – Hệ thống tự động kích hoạt bộ nhớ In-Memory/JSON dự phòng nếu không có MySQL).

### Cài đặt thư viện
```bash
pip install -r requirements.txt
```

### Thiết lập biến môi trường (.env)
Tạo file `.env` tại thư mục gốc với các thông tin:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=english_tutor_ai
```

### Khởi chạy giao diện người dùng
```bash
python -m streamlit run main.py
```

---

## 4. Kiểm Thử Tự Động (Automated Testing)

Toàn bộ hệ thống được bảo vệ bởi bộ test tự động toàn diện:
```bash
# Chạy toàn bộ test suite
python -m pytest

# Chạy riêng phân hệ Listening
python -m pytest tests/test_listening_service.py

# Chạy riêng phân hệ Reading
python -m pytest tests/test_reading_service.py
```
*(Hiện tại 92/92 test cases PASSED 100%).*

---

## 5. Tài Liệu Kỹ Thuật Dành Cho Đội Ngũ

Các tài liệu hướng dẫn bàn giao chi tiết cho từng vị trí kỹ sư:
- 📘 [HUONG_DAN_UI_READING.md](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/HUONG_DAN_UI_READING.md): Hướng dẫn Kỹ sư UI triển khai phân hệ Reading.
- 📘 [HUONG_DAN_UI_LISTENING.md](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/HUONG_DAN_UI_LISTENING.md): Hướng dẫn Kỹ sư UI triển khai phân hệ Listening.
- 💾 [HUONG_DAN_DATABASE_READING.md](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/HUONG_DAN_DATABASE_READING.md): Hướng dẫn Kỹ sư Database thiết kế bảng và seed dữ liệu Reading.
- 💾 [HUONG_DAN_DATABASE_LISTENING.md](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/HUONG_DAN_DATABASE_LISTENING.md): Hướng dẫn Kỹ sư Database thiết kế bảng và seed dữ liệu Listening.
