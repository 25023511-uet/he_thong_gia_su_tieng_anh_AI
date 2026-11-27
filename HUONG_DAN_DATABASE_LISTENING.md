# HƯỚNG DẪN DÀNH CHO KỸ SƯ DATABASE: MODULE IELTS LISTENING
**Dự án**: PrepAI English – Hệ thống Gia sư Tiếng Anh Thông minh  
**Người nhận nhiệm vụ**: Kỹ sư Cơ sở dữ liệu (Database Engineer)  
**Mục tiêu**: Thiết kế schema CSDL và seed kho đề thi Listening chuẩn khảo thí 40 câu hỏi (4 Recordings x 10 câu hỏi) từ `data/listening_bank.json` vào MySQL.  
**Trạng thái phía Service**: Backend đã hoàn thiện theo mẫu **Pluggable Bank Provider Pattern** (`services/listening_provider.py`). Khi bạn kết nối DB, chỉ cần hoàn thiện `DatabaseListeningProvider` là hệ thống chạy ngay, không cần sửa đổi logic chấm điểm hay AI.

---

## 1. Thiết Kế Bảng Cơ Sở Dữ Liệu (Database Schema)

Hệ thống IELTS Listening gồm 4 bảng chính:

```mermaid
erDiagram
    LISTENING_EXAMS ||--|{ LISTENING_SECTIONS : contains
    LISTENING_SECTIONS ||--|{ LISTENING_QUESTIONS : contains
    LISTENING_EXAMS ||--o{ LISTENING_ATTEMPTS : tracks

    LISTENING_EXAMS {
        string id PK "VD: listening_ielts_01"
        string title "Tiêu đề đề thi"
        string category "IELTS Academic / General"
        int time_limit_minutes "Thời gian làm bài (phút, mặc định 30)"
        datetime created_at
    }

    LISTENING_SECTIONS {
        string section_id PK "VD: lis_01_rec_01"
        string exam_id FK "Khóa ngoại tới listening_exams"
        int section_order "Thứ tự Recording: 1, 2, 3, 4"
        string title "Tiêu đề phần nghe"
        string audio_url "Đường dẫn file audio (.mp3)"
        text audioscript_text "Toàn văn lời thoại kèm mốc [mm:ss]"
        int question_count "Số lượng câu hỏi (mặc định 10)"
        json tags "Các thẻ dạng bài, VD: ['#[Listening] Note/Form Completion', '#[Listening] Table Completion']"
    }

    LISTENING_QUESTIONS {
        string id PK "VD: lis_01_q01"
        string section_id FK "Khóa ngoại tới listening_sections"
        int section_order "Thứ tự recording: 1, 2, 3, 4"
        int question_order "Thứ tự câu hỏi trong recording"
        string type "FORM_COMPLETION, NOTE_COMPLETION, TABLE_COMPLETION, MULTIPLE_CHOICE, MATCHING, MAP_PLAN_DIAGRAM_LABELLING, SHORT_ANSWER"
        text stem "Nội dung câu hỏi"
        json options "JSON các lựa chọn {A: '...', B: '...'}"
        json correct_answers "Mảng các đáp án hợp lệ: ['15th', '15', 'fifteenth']"
        text explanation "Lời giải thích & trích dẫn từ audioscript"
        string timestamp "Mốc thời gian xuất hiện: '00:30'"
        int word_limit "Giới hạn số từ cho dạng điền từ (1, 2, 3)"
    }

    LISTENING_ATTEMPTS {
        string id PK "Mã lượt làm bài"
        int user_id FK "Khóa ngoại tới users"
        string exam_id FK "Mã đề thi"
        int total_questions "Tổng số câu (10 câu nếu làm lẻ, 40 câu nếu làm full)"
        int correct_count "Số câu đúng"
        float score_10 "Điểm thang 10"
        float band_score "Điểm IELTS Band (0.0 - 9.0)"
        int time_taken_seconds "Thời gian hoàn thành (giây)"
        json user_answers "Chi tiết bài nộp của học viên"
        datetime completed_at "Thời gian nộp bài"
    }
```

---

## 2. Câu Lệnh Tạo Bảng SQL Chuẩn (MySQL DDL)

```sql
CREATE TABLE IF NOT EXISTS listening_exams (
    id VARCHAR(64) PRIMARY KEY COMMENT 'Mã đề thi: listening_ielts_01',
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100) DEFAULT 'IELTS Academic / General',
    time_limit_minutes INT DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS listening_sections (
    section_id VARCHAR(64) PRIMARY KEY COMMENT 'Mã phần nghe: lis_01_rec_01',
    exam_id VARCHAR(64) NOT NULL,
    section_order INT NOT NULL COMMENT '1, 2, 3, hoặc 4',
    title VARCHAR(255) NOT NULL,
    audio_url VARCHAR(500) NOT NULL,
    audioscript_text LONGTEXT NOT NULL,
    question_count INT NOT NULL DEFAULT 10 COMMENT 'Số câu hỏi trong recording',
    tags JSON NULL COMMENT 'Mảng tags JSON: ["#[Listening] Note/Form Completion", "#[Listening] Table Completion"]',
    FOREIGN KEY (exam_id) REFERENCES listening_exams(id) ON DELETE CASCADE,
    INDEX idx_exam_order (exam_id, section_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS listening_questions (
    id VARCHAR(64) NOT NULL COMMENT 'Mã câu hỏi: lis_01_q01',
    section_id VARCHAR(64) NOT NULL,
    section_order INT NOT NULL DEFAULT 1,
    question_order INT NOT NULL DEFAULT 1,
    type VARCHAR(50) NOT NULL COMMENT 'FORM_COMPLETION, NOTE_COMPLETION, TABLE_COMPLETION, MULTIPLE_CHOICE, MATCHING, MAP_PLAN_DIAGRAM_LABELLING, SHORT_ANSWER',
    stem TEXT NOT NULL,
    options JSON NULL,
    correct_answers JSON NOT NULL COMMENT 'Mảng đáp án đúng chuẩn hóa: ["mountain bike", "mountain"]',
    explanation TEXT NULL,
    timestamp VARCHAR(20) NULL COMMENT 'Mốc mm:ss trong audio',
    word_limit INT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_listening_section_order (section_id, question_order),
    CONSTRAINT fk_listening_question_section FOREIGN KEY (section_id)
        REFERENCES listening_sections (section_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS listening_attempts (
    id VARCHAR(64) NOT NULL,
    user_id INT NOT NULL,
    exam_id VARCHAR(64) NOT NULL,
    total_questions INT NOT NULL,
    correct_count INT NOT NULL,
    score_10 DECIMAL(3, 1) NOT NULL,
    band_score DECIMAL(2, 1) NOT NULL,
    time_taken_seconds INT NULL,
    user_answers JSON NOT NULL,
    completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_listening_attempt_user (user_id),
    INDEX idx_listening_attempt_exam (exam_id),
    CONSTRAINT fk_listening_attempt_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_listening_attempt_exam FOREIGN KEY (exam_id)
        REFERENCES listening_exams (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

## 3. Seed Dữ Liệu Từ File `data/listening_bank.json`

File nguồn đã được tạo sẵn đầy đủ 4 Recordings với 40 câu hỏi, thẻ tags và lời giải:  
📁 [data/listening_bank.json](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/data/listening_bank.json)

**Các bước seed dữ liệu**:
1. Lặp qua các đề thi trong file JSON và `INSERT INTO listening_exams`.
2. Lặp qua `sections`: chèn `section_id`, `section_order`, `title`, `audio_url`, `audioscript_text`, `question_count` và `json.dumps(tags)` vào `listening_sections`.
3. Lặp qua `questions`: chèn các câu hỏi vào `listening_questions`.

---

## 4. Cách Tích Hợp Vào Backend (`services/listening_provider.py`)

Kỹ sư Database chỉ cần hoàn thiện lớp `DatabaseListeningProvider` trong [services/listening_provider.py](file:///c:/Users/admin/GiaSluAI/he_thong_gia_su_tieng_anh_AI/services/listening_provider.py):

```python
from services.listening_provider import DatabaseListeningProvider
from services.listening_service import ListeningService

# 1. Khởi tạo Database provider kết nối MySQL Repository
db_provider = DatabaseListeningProvider(repository=my_listening_repo)

# 2. Truyền vào ListeningService:
listening_service = ListeningService(provider=db_provider)

# Hoặc hoán đổi nóng lúc chạy:
listening_service.switch_provider(db_provider)
```
Mọi tính năng chấm điểm, quy đổi Band Score IELTS và Gia sư AI phân tích bẫy nghe sẽ hoạt động ngay lập tức!
