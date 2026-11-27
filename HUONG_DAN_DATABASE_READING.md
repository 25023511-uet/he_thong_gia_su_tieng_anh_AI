# HƯỚNG DẪN TRIỂN KHAI DATABASE CHO PHÂN HỆ READING (LUYỆN ĐỌC HIỂU)
**Dự án**: PrepAI English – Hệ thống Gia sư Tiếng Anh Thông minh  
**Người nhận nhiệm vụ**: Kỹ sư Cơ sở dữ liệu (Database Engineer)  
**Mục tiêu**: Chuyển đổi lưu trữ bài đọc, câu hỏi và đáp án từ file tĩnh `data/reading_bank.json` sang lưu trữ tập trung trong CSDL MySQL (`english_tutor_ai`).  
**Trạng thái phía Service**: Backend đã hoàn thiện theo mô hình Pluggable / Repository Pattern, đang tạm thời đọc từ file JSON làm dữ liệu dự phòng (fallback) và sẽ kết nối vào Database ngay khi bạn hoàn thành.

---

## 1. TỔNG QUAN YÊU CẦU

Trong kiến trúc mới của phân hệ Reading:
- Hệ thống **chấm điểm trực tiếp bằng đáp án chuẩn có sẵn (Deterministic)**, không phụ thuộc vào LLM để đảm bảo tốc độ tức thì và độ chính xác 100%.
- Toàn bộ **3 Passages (40 câu hỏi)** chuẩn Cambridge IELTS bao gồm: **Nội dung bài đọc (Passages)**, **Các thẻ phân loại dạng bài (Tags)**, **Bộ câu hỏi (Questions)**, **Phương án lựa chọn (Options A, B, C, D)**, **Đáp án đúng (`correct_option`)** và **Dẫn chứng/Giải thích gốc (`explanation`)** phải được lưu trữ trực tiếp trong CSDL MySQL.
- Service sẽ truy vấn bài đọc và câu hỏi từ Database thông qua `ReadingRepository`.

---

## 2. THIẾT KẾ SCHEMA CƠ SỞ DỮ LIỆU (DDL SQL)

Vui lòng tạo hoặc thêm các bảng sau vào CSDL MySQL `english_tutor_ai` (sử dụng Charset `utf8mb4` và Engine `InnoDB`):

```sql
-- ============================================================================
-- PHÂN HỆ READING COMPREHENSION: LƯU TRỮ BÀI ĐỌC VÀ CÂU HỎI
-- ============================================================================

USE english_tutor_ai;

-- 1. Bảng reading_passages: Lưu trữ danh mục bài đọc IELTS
CREATE TABLE IF NOT EXISTS reading_passages (
    passage_id VARCHAR(50) NOT NULL COMMENT 'Mã định danh bài đọc, ví dụ: reading_01, cam21_r01_p1',
    test_id VARCHAR(64) NOT NULL DEFAULT 'ielts_actual_test_01' COMMENT 'Mã đề thi Full Test (VD: ielts_actual_test_01, cam21_reading_test_01)',
    test_title VARCHAR(255) NULL COMMENT 'Tiêu đề đề thi Full Test',
    passage_number TINYINT NOT NULL DEFAULT 1 COMMENT 'Thứ tự đoạn văn trong đề (1, 2, 3)',
    title VARCHAR(255) NOT NULL COMMENT 'Tiêu đề bài đọc',
    topic VARCHAR(150) NOT NULL COMMENT 'Chủ đề học thuật',
    level VARCHAR(50) NOT NULL DEFAULT 'IELTS 6.5 - 7.5' COMMENT 'Trình độ mục tiêu',
    passage_text LONGTEXT NOT NULL COMMENT 'Toàn văn nội dung bài đọc, giữ nguyên ngắt đoạn Paragraph A, B, C...',
    tags JSON NULL COMMENT 'Mảng JSON các tags dạng bài: ["#[Reading] Multiple Choice", "#[Reading] Matching Features"]',
    supported_types JSON NULL COMMENT 'Mảng JSON các dạng câu hỏi có trong bài: ["MATCHING_HEADINGS", "MULTIPLE_CHOICE"]',
    is_active TINYINT(1) NOT NULL DEFAULT 1 COMMENT '1: Hoạt động, 0: Tạm ẩn',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (passage_id),
    INDEX idx_reading_level_topic (level, topic),
    INDEX idx_reading_test_num (test_id, passage_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Bảng reading_questions: Lưu trữ các câu hỏi đi kèm từng bài đọc
CREATE TABLE IF NOT EXISTS reading_questions (
    question_id VARCHAR(50) NOT NULL COMMENT 'Mã câu hỏi, ví dụ: t1_p2_q14, cam21_r01_q01...',
    passage_id VARCHAR(50) NOT NULL COMMENT 'Khóa ngoại tham chiếu đến reading_passages',
    question_order INT NOT NULL DEFAULT 1 COMMENT 'Thứ tự hiển thị câu hỏi trong bài đọc',
    question_type VARCHAR(50) NOT NULL COMMENT 'MULTIPLE_CHOICE, MATCHING_FEATURES, SHORT_ANSWER, SUMMARY_COMPLETION, MATCHING_HEADINGS, TRUE_FALSE_NOT_GIVEN, YES_NO_NOT_GIVEN',
    stem TEXT NOT NULL COMMENT 'Nội dung câu hỏi',
    option_a TEXT NOT NULL COMMENT 'Nội dung phương án A',
    option_b TEXT NOT NULL COMMENT 'Nội dung phương án B',
    option_c TEXT NOT NULL COMMENT 'Nội dung phương án C',
    option_d TEXT NULL COMMENT 'Nội dung phương án D (có thể NULL)',
    options_json JSON NULL COMMENT 'Mảng JSON hoặc Dict đầy đủ các lựa chọn khi có nhiều hơn 4 phương án hoặc câu điền từ ({})',
    correct_option VARCHAR(255) NOT NULL COMMENT 'Đáp án đúng: A/B/C/D hoặc cụm từ/con số đáp án điền từ',
    explanation TEXT NOT NULL COMMENT 'Dẫn chứng trích dẫn và lời giải thích tiếng Việt chuẩn có sẵn trong đề bài',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (question_id),
    INDEX idx_reading_passage_order (passage_id, question_order),
    CONSTRAINT fk_reading_question_passage FOREIGN KEY (passage_id)
        REFERENCES reading_passages (passage_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng reading_attempts: Lưu trữ kết quả lượt làm bài thi đọc hiểu của học viên
CREATE TABLE IF NOT EXISTS reading_attempts (
    id VARCHAR(64) NOT NULL COMMENT 'Mã lượt làm bài: UUID hoặc r_attempt_xxx',
    user_id INT NOT NULL COMMENT 'Khóa ngoại tham chiếu người dùng',
    test_id VARCHAR(64) NOT NULL COMMENT 'Mã đề thi Reading',
    passage_id VARCHAR(50) NULL COMMENT 'Mã bài đọc nếu làm lẻ 1 passage',
    total_questions INT NOT NULL COMMENT 'Tổng số câu chấm điểm (13-14 nếu làm lẻ, 40 nếu làm full)',
    correct_count INT NOT NULL COMMENT 'Số câu trả lời đúng',
    score_10 DECIMAL(4, 1) NOT NULL COMMENT 'Điểm quy đổi thang 10',
    band_score DECIMAL(2, 1) NOT NULL COMMENT 'Điểm IELTS Band (1.0 - 9.0)',
    time_taken_seconds INT NULL COMMENT 'Thời gian hoàn thành bài thi (giây)',
    user_answers JSON NOT NULL COMMENT 'Chi tiết bài làm nộp của học viên (JSON)',
    completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Thời gian nộp bài',
    PRIMARY KEY (id),
    INDEX idx_reading_attempt_user (user_id),
    INDEX idx_reading_attempt_test (test_id),
    CONSTRAINT fk_reading_attempt_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 3. SEED DỮ LIỆU BAN ĐẦU TỪ FILE JSON VÀO DATABASE

Hiện tại đã có sẵn bộ 3 Passages hoàn chỉnh (40 câu hỏi) chuẩn Cambridge IELTS trong file:  
📁 [data/reading_bank.json](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/data/reading_bank.json)

**Các bước seed dữ liệu**:
1. Đọc file JSON và lặp qua các bài đọc:
   - `id` ➔ `passage_id`
   - `title` ➔ `title`
   - `topic` ➔ `topic`
   - `level` ➔ `level`
   - `passage` ➔ `passage_text`
   - `json.dumps(tags)` ➔ `tags`
   - `json.dumps(supported_types)` ➔ `supported_types`
2. Duyệt qua mảng `questions` của từng passage:
   - `id` ➔ `question_id`
   - `type` ➔ `question_type`
   - `stem` ➔ `stem`
   - `options.get("A")` ➔ `option_a`
   - `options.get("B")` ➔ `option_b`
   - `options.get("C")` ➔ `option_c`
   - `options.get("D")` ➔ `option_d`
   - `correct_option` ➔ `correct_option`
   - `explanation` ➔ `explanation`

---

## 4. XÂY DỰNG LỚP REPOSITORY (`repositories/reading_repository.py`)

Kế thừa lớp [repositories/base_repository.py](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/repositories/base_repository.py) đã có sẵn trong dự án:

```python
"""
Reading Repository Module
Truy vấn dữ liệu bài đọc và câu hỏi IELTS từ MySQL
"""
from __future__ import annotations
import json
from typing import Any, Dict, List, Optional
from repositories.base_repository import BaseRepository
from models.reading_models import ReadingPassage, ReadingQuestion

class ReadingRepository(BaseRepository):
    """Repository quản lý truy xuất bài đọc và câu hỏi đọc hiểu."""

    def get_all_passages(self, only_active: bool = True) -> List[ReadingPassage]:
        """Lấy danh sách tất cả các bài đọc kèm theo danh sách câu hỏi tương ứng."""
        pass

    def get_passage_by_id(self, passage_id: str) -> Optional[ReadingPassage]:
        """Lấy chi tiết một bài đọc theo ID và nạp danh sách câu hỏi sắp xếp theo question_order."""
        pass
```
