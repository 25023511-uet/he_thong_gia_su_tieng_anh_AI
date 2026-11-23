# HƯỚNG DẪN DÀNH CHO KỸ SƯ UI: GIAO DIỆN LUYỆN THI IELTS LISTENING
**Dự án**: PrepAI English – Hệ thống Gia sư Tiếng Anh Thông minh  
**Người nhận nhiệm vụ**: Kỹ sư Giao diện (Streamlit UI / Frontend Specialist)  
**Mục tiêu**: Xây dựng giao diện phòng luyện thi IELTS Listening chuẩn khảo thí Cambridge, hỗ trợ cả 2 chế độ: Làm Full Test 40 câu hoặc Tích chọn làm lẻ từng Recording (10 câu).  
**Trạng thái tầng Service & Model**: Đã hoàn thiện 100% tại `models/listening_models.py` và `services/listening_service.py`.

---

## 1. Cấu Trúc Đề Thi & Danh Sách Tags Dạng Bài

Đề thi chuẩn hóa 40 câu hỏi chia đều cho 4 Recordings (10 câu hỏi/Recording). Giao diện cần hiển thị danh sách các Recording kèm theo các Checkbox và Huy hiệu (Tags) dạng bài như hình dưới:

```
[ ] Recording 1 (10 câu hỏi)
    #[Listening] Note/Form Completion    #[Listening] Table Completion

[ ] Recording 2 (10 câu hỏi)
    #[Listening] Matching

[ ] Recording 3 (10 câu hỏi)
    #[Listening] Matching    #[Listening] Map/Plan/Diagram Labelling

[ ] Recording 4 (10 câu hỏi)
    #[Listening] Note/Form Completion
```

- **Recording 1 (10 câu)**: Ngữ cảnh đời sống thường ngày (Hỏi thuê xe đạp, điền thông tin khách hàng, hoàn thành bảng phụ kiện & bảng giá dịch vụ).
- **Recording 2 (10 câu)**: Độc thoại hướng dẫn cộng đồng (Giới thiệu các tiện ích trung tâm Oakwood, nối chính sách sử dụng và lịch sinh hoạt trong tuần).
- **Recording 3 (10 câu)**: Thảo luận học thuật giữa giáo viên và sinh viên (Nối phân công nhiệm vụ nghiên cứu tuabin gió ngoài khơi, gán nhãn sơ đồ linh kiện tuabin).
- **Recording 4 (10 câu)**: Độc thoại bài giảng học thuật đại học (Ghi chép bài giảng về đa dạng sinh học biển, các giải pháp công nghệ vệ tinh và thủy âm).

---

## 2. Kiến Trúc Luồng Người Dùng (UI Workflow)

```mermaid
flowchart TD
    A[Màn hình Chọn Đề Listening] -->|Tích chọn Recording 1,2,3,4 hoặc Chọn tất cả| B[Màn hình Làm bài & Bộ đếm giờ 30 phút]
    B -->|Phát Audio từng Recording| C[Trình phát st.audio - Bọc trong st.fragment]
    B -->|Điền từ / Trắc nghiệm / Gán nhãn sơ đồ| D[Form nhập câu trả lời]
    B -->|Hết giờ hoặc Bấm Nộp bài| E[Màn hình Kết quả & Chấm điểm tức thì]
    E -->|Xem Band Score tổng & Chi tiết từng Recording| F[Bảng điểm & Danh sách câu Đúng/Sai]
    E -->|Bấm nút 'Hỏi Gia sư AI'| G[Khung Giải thích Bẫy nghe & Trích dẫn Dẫn chứng]
    E -->|Bấm nút 'Trao đổi Audioscript'| H[Khung Chat 1-1 với Gia sư AI]
```

---

## 3. Chi Tiết Các Màn Hình & Thành Phần UI

### Màn hình 1: Chọn Đề & Tùy Chọn Phần Luyện Tập (Checkbox Selection)
- Hiển thị danh mục đề thi nghe (`service.get_all_exams()`).
- Dưới mỗi đề thi, cung cấp **Checkbox chọn phần thi**:
  - Tùy chọn 1: **"Làm toàn bộ bài thi (Full Test - 40 câu, 30 phút)"**.
  - Tùy chọn 2: Cho phép người dùng tích chọn 1 hoặc nhiều Recording muốn luyện:
    ```python
    # Lấy danh sách section và tags từ exam
    for sec in exam.sections:
        col_cb, col_tags = st.columns([1, 4])
        with col_cb:
            is_checked = st.checkbox(f"Recording {sec.section_order} ({sec.question_count} câu hỏi)", key=f"sec_cb_{sec.section_order}")
        with col_tags:
            # Hiển thị các tag badge dạng bài
            tag_html = " ".join([f"<span class='badge-tag'>{tag}</span>" for tag in sec.tags])
            st.markdown(tag_html, unsafe_allow_html=True)
    ```

### Màn hình 2: Phòng Thi & Làm bài (Test Room View)
- **Thanh tiêu đề & Bộ đếm giờ (Timer)**:
  - Đếm ngược từ `exam.time_limit_minutes * 60` giây (hoặc thời gian tương ứng số Recording đã chọn).
  - Tự động kích hoạt nộp bài khi hết giờ.
- **Trình phát Audio (`st.audio`) - Lưu ý quan trọng**:
  - **Bắt buộc dùng `@st.fragment`**: Bọc toàn bộ vùng câu hỏi trong `@st.fragment` để mỗi khi học viên gõ từ hoặc chọn đáp án, Streamlit không bị rerun toàn bộ trang làm trình phát audio `st.audio()` bị tua lại từ đầu!
- **Khu vực trả lời câu hỏi**:
  - Dạng `FORM_COMPLETION`, `NOTE_COMPLETION`, `TABLE_COMPLETION`: Dùng `st.text_input(...)` kèm giới hạn từ `(Tối đa {q.word_limit} từ)`.
  - Dạng `MULTIPLE_CHOICE`, `MATCHING`: Dùng `st.radio(...)`.
  - Dạng `MAP_PLAN_DIAGRAM_LABELLING`: Hiển thị ảnh sơ đồ/bản đồ + ô nhập nhãn A, B, C, D... hoặc tên vị trí.
- **Nút nộp bài**:
  ```python
  # Gọi chấm điểm từ Service
  selected_orders = [1, 2] # Danh sách các recording học viên đã chọn làm bài
  grading_result = service.grade_listening(
      exam=exam,
      user_answers=user_answers_dict,
      time_taken_seconds=time_taken_seconds,
      selected_section_orders=selected_orders, # Truyền None nếu làm cả 40 câu
  )
  ```

### Màn hình 3: Kết Quả & Quy Đổi IELTS Band Score (Result View)
- **Thẻ điểm tổng quan (Overall Score Card)**:
  - **IELTS Band Score**: `grading_result.band_score` (Tự động scale chuẩn theo bảng điểm Cambridge: ví dụ làm 10/10 câu Recording 1 tương đương Band 9.0; làm full 30/40 câu tương đương Band 7.0).
  - **Số câu đúng**: `{grading_result.correct_count} / {grading_result.total_questions}` ({grading_result.percentage}%).
  - **Thời gian hoàn thành**: Hiển thị định dạng phút:giây từ `grading_result.time_taken_seconds`.
  - **Nhận xét**: `grading_result.summary_feedback`.
- **Bảng phân tích điểm chi tiết theo từng Recording (`grading_result.section_results`)**:
  - Hiển thị bảng/thẻ kết quả từng phần:
    * `Recording 1`: Đúng X/10 câu | Band score tương đương
    * `Recording 2`: Đúng Y/10 câu | Band score tương đương
    * ...

### Màn hình 4: Khung Gia Sư AI Phân Tích Bẫy Nghe (AI Trap Analysis)
- Dưới mỗi câu hỏi:
  - Badge trạng thái: **ĐÚNG (Xanh lá)** hoặc **SAI (Đỏ)** kèm mốc `[timestamp]`.
  - Nút bấm: **"🔍 Hỏi Gia sư AI về bẫy trong câu này"**:
    ```python
    ai_expl = service.explain_question_with_ai(
        exam=exam,
        question_id=target_q_id,
        user_answer=user_ans
    )
    ```
  - AI cung cấp 3 phần kiến thức:
    1. **🔍 Phân tích bẫy nghe (Trap Analysis)**: Vạch rõ bẫy người nói tự sửa lời (self-correction), bẫy phát âm nuốt âm/nối âm.
    2. **📌 Lời thoại dẫn chứng (Audioscript Evidence)**: Trích dẫn nguyên văn câu thoại kèm timestamp.
    3. **💡 Mẹo Ngữ âm & Từ vựng**: Cung cấp từ khóa then chốt và quy tắc chính tả.

### Màn hình 5: Hỏi Đáp 1-1 Với Gia Sư AI Về Audioscript
- Khung chat trực tiếp dưới trang kết quả:
  ```python
  ai_reply = service.ask_ai_about_audioscript(
      exam=exam,
      section_order=1,
      user_query="Giải thích cách nối âm ở đoạn 00:30",
  )
  ```
