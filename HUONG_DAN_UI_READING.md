# HƯỚNG DẪN TRIỂN KHAI GIAO DIỆN (UI) CHO PHÂN HỆ READING (LUYỆN ĐỌC HIỂU)
**Dự án**: PrepAI English – Hệ thống Gia sư Tiếng Anh Thông minh  
**Người nhận nhiệm vụ**: Kỹ sư Giao diện (Streamlit UI / Frontend Specialist)  
**Mục tiêu**: Xây dựng giao diện luyện tập Đọc hiểu tiếng Anh (IELTS Reading Coach) chuẩn Cambridge: hỗ trợ làm Full Test 40 câu hỏi (3 Passages) hoặc tích chọn Checkbox để làm từng Passage (13-14 câu hỏi) ➔ Chấm điểm tức thì ➔ Nhờ Gia sư AI phân tích lỗi sai và mở rộng kiến thức.  
**Trạng thái tầng Service & Model hiện tại**: Đã hoàn thiện 100% tại [models/reading_models.py](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/models/reading_models.py) và [services/reading_service.py](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/services/reading_service.py).

---

## 1. CẤU TRÚC ĐỀ THI READING CHUẨN & DANH SÁCH TAGS

Cấu trúc đề thi Reading chuẩn hóa 40 câu hỏi gồm 3 Passages với các thẻ tag phân loại dạng bài tương tự như màn hình dưới:

```
[ ] Passage 1 (13 câu hỏi)
    #[Reading] Multiple Choice    #[Reading] Matching Features    #[Reading] Short Answer

[ ] Passage 2 (13 câu hỏi)
    #[Reading] Summary Completion    #[Reading] Matching Headings    #[Reading] Matching Features

[ ] Passage 3 (14 câu hỏi)
    #[Reading] Yes/No/Not Given    #[Reading] Multiple Choice    #[Reading] Matching Information to Paragraphs
```

- **Passage 1 (13 câu)**: *Follow your nose: Olfaction, Memory and Emotion*
  - Tags: `#[Reading] Multiple Choice`, `#[Reading] Matching Features`, `#[Reading] Short Answer`
- **Passage 2 (13 câu)**: *Water Treatment: The Reed Bed System*
  - Tags: `#[Reading] Summary Completion`, `#[Reading] Matching Headings`, `#[Reading] Matching Features`
- **Passage 3 (14 câu)**: *The Nature of Yawning: Biology and Social Psychology*
  - Tags: `#[Reading] Yes/No/Not Given`, `#[Reading] Multiple Choice`, `#[Reading] Matching Information to Paragraphs`
- **Tổng cộng**: **40 câu hỏi** chuẩn Cambridge IELTS.

---

## 2. TỔNG QUAN LUỒNG NGHIỆP VỤ (USER WORKFLOW)

```
[1. Danh mục bài đọc] ──> Chọn Full Test hoặc Tích chọn Passage 1, 2, hoặc 3 (kèm tags)
          │
          ▼
[2. Không gian làm bài] ─> Bố cục chia đôi (Split Layout):
                            • Cột trái: Văn bản bài đọc (Scrollable Box cao 620px)
                            • Cột phải: Form trắc nghiệm các câu hỏi có sẵn (@st.fragment)
          │
          ▼
[3. Chấm điểm tức thì] ──> Bấm "Nộp bài" ➔ Chấm điểm dựa trên đáp án có sẵn (100% không độ trễ), tính Band Score
          │
          ▼
[4. Phân tích cùng AI] ──> Xem Card tổng kết điểm số & Band Score ➔ Dưới mỗi câu hỏi:
                            • Hiện trạng thái Đúng ✅ / Sai ❌
                            • Nút "🤖 Nhờ AI phân tích lỗi sai & kiến thức"
                            • AI vạch rõ bẫy đề thi + trích dẫn dẫn chứng + giải thích từ vựng
          │
          ▼
[5. Hỏi đáp mở rộng] ────> Khung chat nhanh hỏi đáp tự do 1-1 với AI về bài đọc
```

---

## 3. QUY CHUẨN GIAO DIỆN & BẢNG MÀU (DESIGN SYSTEM TOKENS)

Tuân thủ nghiêm ngặt bảng màu EdTech của PrepAI:
- **Màu chủ đạo (Primary Blue)**: `#1D4ED8` (Brand text/icon), `#2563EB` (Button primary).
- **Màu nền nội dung (Surface)**: `#FFFFFF`, Card xám nhạt: `#F8FAFC`, Viền: `#E2E8F0`.
- **Màu văn bản chính**: Tiêu đề: `#0F172A`, Nội dung/Phụ đề: `#334155` và `#64748B`.
- **Màu trạng thái Kết quả**:
  - Đúng (Success): Nền `#F0FDF4`, Viền trái `#16A34A`, Chữ `#15803D`.
  - Sai (Danger): Nền `#FEF2F2`, Viền trái `#DC2626`, Chữ `#B91C1C`.
- **Card tổng kết điểm số**: Nền tối `#1E293B`, Chữ điểm số nổi bật `#38BDF8` (Cyan Blue).
- **Badge Tags**: Nền xám đen `#1E293B`, chữ xám trắng `#E2E8F0`, bo tròn `border-radius: 12px`.

---

## 4. CÁC BƯỚC TRIỂN KHAI CHI TIẾT

### BƯỚC 1: Xây dựng `ReadingController` (`controllers/reading_controller.py`)

Kế thừa từ `BaseController` để chuẩn hóa giao tiếp giữa UI và Service qua `ServiceResponse`:

```python
"""
Reading Controller Module (Application Layer)
Điều phối nghiệp vụ Đọc hiểu tiếng Anh (Reading Comprehension)
"""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from controllers.base import BaseController
from models.dto import ServiceResponse
from models.reading_models import (
    ReadingExplanationResult,
    ReadingGradingResult,
    ReadingPassage,
)
from services.reading_service import ReadingService
from utils.exceptions import ValidationError

class ReadingController(BaseController):
    def __init__(self, reading_service: Optional[ReadingService] = None):
        super().__init__()
        self._reading_service = reading_service or ReadingService()

    def get_all_passages(self) -> ServiceResponse[List[ReadingPassage]]:
        """Lấy danh sách tất cả các bài đọc có sẵn trong hệ thống."""
        return self._safe_execute("get_all_passages", lambda: self._reading_service.get_all_passages())

    def get_passage_by_id(self, passage_id: str) -> ServiceResponse[Optional[ReadingPassage]]:
        """Lấy chi tiết một bài đọc theo ID."""
        def _action() -> Optional[ReadingPassage]:
            if not passage_id or not passage_id.strip():
                raise ValidationError("Mã bài đọc không được để trống.", field_name="passage_id")
            passage = self._reading_service.get_passage_by_id(passage_id.strip())
            if not passage:
                raise ValidationError(f"Không tìm thấy bài đọc với mã: {passage_id}", field_name="passage_id")
            return passage
        return self._safe_execute("get_passage_by_id", _action)

    def grade_submission(
        self,
        passage: ReadingPassage,
        user_answers: Dict[str, str],
        time_taken_seconds: Optional[int] = None,
    ) -> ServiceResponse[ReadingGradingResult]:
        """Chấm điểm bài làm đọc hiểu dựa trên bộ đáp án chuẩn có sẵn."""
        def _action() -> ReadingGradingResult:
            if not passage:
                raise ValidationError("Đối tượng bài đọc không hợp lệ.", field_name="passage")
            return self._reading_service.grade_reading(
                passage=passage,
                user_answers=user_answers,
                time_taken_seconds=time_taken_seconds,
            )
        return self._safe_execute("grade_submission", _action)

    def explain_question(
        self,
        passage: ReadingPassage,
        question_id: str,
        user_answer: str,
        user_id: str = "student_01",
    ) -> ServiceResponse[ReadingExplanationResult]:
        """Gọi Gia sư AI phân tích chuyên sâu lỗi sai, dẫn chứng và kiến thức."""
        def _action() -> ReadingExplanationResult:
            return self._reading_service.explain_question_with_ai(
                passage=passage,
                question_id=question_id,
                user_answer=user_answer,
                user_id=user_id,
            )
        return self._safe_execute("explain_question", _action)

    def ask_ai_about_passage(
        self,
        passage: ReadingPassage,
        user_query: str,
        user_id: str = "student_01",
    ) -> ServiceResponse[str]:
        """Học sinh hỏi đáp tự do 1-1 với Gia sư AI về bài đọc."""
        def _action() -> str:
            clean_q = user_query.strip()
            if not clean_q:
                raise ValidationError("Câu hỏi không được để trống.", field_name="user_query")
            return self._reading_service.ask_ai_about_passage(
                passage=passage,
                user_query=clean_q,
                user_id=user_id,
            )
        return self._safe_execute("ask_ai_about_passage", _action)
```

---

### BƯỚC 2: Xây dựng Giao diện Luyện tập (`ui/reading_view.py`)

Tạo mới file `ui/reading_view.py` định nghĩa lớp `ReadingView`:

#### 1. Quản lý Session State (`st.session_state`)
- `st.session_state["reading_active_passage"]`: Đối tượng `ReadingPassage` đang làm bài.
- `st.session_state["reading_answers"]`: Dict `{question_id: "A"}` lưu lựa chọn của học viên.
- `st.session_state["reading_result"]`: Đối tượng `ReadingGradingResult` sau khi nộp bài.
- `st.session_state["reading_ai_explanations"]`: Dict `{question_id: ReadingExplanationResult}` lưu cache các phân tích AI đã gọi.

#### 2. Danh mục bài đọc & Checkbox chọn Passage
- Hiển thị danh mục các bài đọc với huy hiệu tags tương ứng:
  ```python
  for p in passages:
      col_cb, col_info = st.columns([1, 4])
      with col_cb:
          selected = st.checkbox(f"{p.title} ({len(p.questions)} câu hỏi)", key=f"cb_{p.id}")
      with col_info:
          tags_html = " ".join([f"<span class='badge-tag'>{tag}</span>" for tag in p.tags])
          st.markdown(tags_html, unsafe_allow_html=True)
  ```

#### 3. Bộ đếm giờ làm bài (Quiz/Reading Timer)
- Đếm thời gian làm bài (60 phút cho bài Full 3 Passages hoặc 20 phút cho 1 Passage).
- Ghi nhận `time_taken_seconds` khi nộp bài.

#### 4. Bố cục không gian chia đôi (Split View Layout)
- Cột trái: Văn bản bài đọc với ô cuộn (`height: 620px; overflow-y: auto;`).
- Cột phải: Khung trả lời câu hỏi trắc nghiệm, True/False/Not Given, hoặc điền từ ngắn.

#### 5. Chấm điểm & Xem phân tích AI
- Sau khi bấm nộp bài:
  - Hiển thị Band Score IELTS quy đổi (0.0 - 9.0).
  - Phản hồi đúng/sai cho từng câu.
  - Bấm nút **"🤖 Nhờ AI phân tích lỗi sai & kiến thức"** để hiển thị 3 phần: Bẫy đề thi, Trích dẫn gốc và Từ vựng mở rộng.

---

### BƯỚC 3: Tích hợp vào Điều hướng Hệ thống (`main.py`)

1. Đăng ký `ReadingController` vào `AppContainer` (`app/container.py`).
2. Thêm mục menu `📖 Luyện Đọc hiểu (Reading)` vào sidebar của [main.py](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/main.py).
3. Gọi `ReadingView(reading_controller=container.reading_controller).render(user_id=user_id)`.
