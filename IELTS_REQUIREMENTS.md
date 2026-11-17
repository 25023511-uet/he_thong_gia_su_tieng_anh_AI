# TÀI LIỆU ĐẶC TẢ KỸ THUẬT CHI TIẾT (LOW-LEVEL TECHNICAL SPECIFICATION)
## MỞ RỘNG HỆ THỐNG GIA SƯ TIẾNG ANH AI THÀNH NỀN TẢNG LUYỆN THI IELTS TOÀN DIỆN
### (DETAILED SOFTWARE DESIGN & TECHNICAL BLUEPRINT – V1.3 ĐỒNG BỘ HẠ TẦNG SPEECH ADAPTER & PRONUNCIATION MATCHER TỪ NHÁNH TPHUC)

- **Mã dự án:** `PREPAI-IELTS-2026`
- **Phiên bản:** `v1.3.0` (Production-Ready Blueprint đồng bộ nhánh `TPhuc` & `haiphong`)
- **Tác giả:** Principal Software Architect
- **Codebase mục tiêu:** `he_thong_gia_su_tieng_anh_AI` (Branch `TPhuc`)
- **Nguyên tắc cốt lõi:** Modular Monolith, Dual-Mode Persistence (MySQL 8.0 + In-Memory Fallback), kế thừa 100% `SpeechAdapterInterface`, `PronunciationMatcher`, `BaseEntity`, `BaseController`, `BaseRepository`, `DatabaseConnectionManager`, `LLMApiAdapter`.

---

## MỤC LỤC
1. HỆ THỐNG DOMAIN MODELS & DTOS CHI TIẾT ĐẾN TỪNG THUỘC TÍNH
2. THIẾT KẾ CHI TIẾT TẦNG TRUY XUẤT CSDL (REPOSITORIES & SQL SCHEMAS – CHUẨN MYSQL 8.0)
3. THIẾT KẾ CHI TIẾT TẦNG NGHIỆP VỤ (SERVICES, DUAL-MODE FALLBACK & ALGORITHMS)
4. THIẾT KẾ CHI TIẾT TẦNG ĐIỀU PHỐI (CONTROLLERS & API CONTRACTS)
5. THIẾT KẾ CHI TIẾT TẦNG TÍCH HỢP TRÍ TUỆ NHÂN TẠO (AI ADAPTERS & PROMPTS)
6. THIẾT KẾ GIAO DIỆN STREAMLIT (`@st.fragment` & `st.audio_input`) & QUẢN LÝ SESSION STATE
7. QUY TRÌNH THỰC HIỆN TUẦN TỰ 19 BƯỚC (STEP-BY-STEP IMPLEMENTATION)
8. MA TRẬN TRUY XUẤT NGUỒN GỐC & TÁI SỬ DỤNG (TRACEABILITY & REUSABILITY)

---

## 1. HỆ THỐNG DOMAIN MODELS & DTOS CHI TIẾT ĐẾN TỪNG THUỘC TÍNH

### 1.1. Hệ thống Enumerations Mới (`models/enums.py`)
Bổ sung các Enum sau vào file `models/enums.py` hiện tại (đã đồng bộ cả `GENERAL_TRAINING` và alias `GENERAL` để tránh lỗi ánh xạ với MySQL):

```python
class IELTSSkillType(str, Enum):
    """Phân loại kỹ năng IELTS"""
    SPEAKING = "SPEAKING"
    LISTENING = "LISTENING"
    READING = "READING"
    FULL_MOCK = "FULL_MOCK"


class IELTSTestCategory(str, Enum):
    """Hình thức thi IELTS (Đồng bộ với ENUM trong MySQL 8.0)"""
    ACADEMIC = "ACADEMIC"
    GENERAL_TRAINING = "GENERAL_TRAINING"
    GENERAL = "GENERAL_TRAINING"  # Alias an toàn chống lỗi ValueError khi đọc dữ liệu


class IELTSQuestionType(str, Enum):
    """Các dạng câu hỏi chuẩn khảo thí IELTS"""
    MULTIPLE_CHOICE = "MULTIPLE_CHOICE"             # Trắc nghiệm A, B, C, D
    FILL_BLANK = "FILL_BLANK"                       # Điền từ vào chỗ trống
    TRUE_FALSE_NOT_GIVEN = "TRUE_FALSE_NOT_GIVEN"   # Đúng / Sai / Không có thông tin
    YES_NO_NOT_GIVEN = "YES_NO_NOT_GIVEN"           # Trùng quan điểm tác giả
    MATCHING_HEADINGS = "MATCHING_HEADINGS"         # Nối tiêu đề đoạn văn (i, ii, iii...)
    MATCHING_INFORMATION = "MATCHING_INFORMATION"   # Nối thông tin với đoạn (A, B, C...)
    SUMMARY_COMPLETION = "SUMMARY_COMPLETION"       # Điền từ vào đoạn tóm tắt


class IELTSAttemptStatus(str, Enum):
    """Trạng thái lượt thi IELTS"""
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    ABANDONED = "ABANDONED"


class SpeakingPartNumber(int, Enum):
    """Các phần thi Speaking"""
    PART_1 = 1   # Phỏng vấn cá nhân (4-5 phút)
    PART_2 = 2   # Độc thoại Cue Card (3-4 phút)
    PART_3 = 3   # Thảo luận chuyên sâu (4-5 phút)
```

---

### 1.2. Mở rộng Thực thể Người Dùng (`models/user.py`)
Mở rộng lớp `User` kế thừa `BaseEntity` với giá trị mặc định an toàn để không ảnh hưởng tới bất kỳ nơi nào đang khởi tạo `User(...)` cũ:
*   **Thuộc tính bổ sung trong `__init__`:**
    *   `target_ielts_band: float = 6.5`: Mục tiêu điểm IELTS của học viên (dải giá trị $[4.0, 9.0]$).
    *   `current_ielts_band: float = 0.0`: Điểm Band ước lượng hiện tại.
*   **Phương thức bổ sung:**
    ```python
    def set_ielts_target(self, target_band: float) -> None:
        """Thiết lập mục tiêu IELTS Band và đánh dấu cập nhật thời gian."""
        if not (4.0 <= float(target_band) <= 9.0):
            raise ValidationError("Mục tiêu IELTS Band phải nằm trong khoảng từ 4.0 đến 9.0", field_name="target_ielts_band")
        self.target_ielts_band = round(float(target_band), 1)
        self.mark_updated()
    ```

---

### 1.3. Các Thực thể Nghiệp vụ IELTS (`models/ielts_models.py`)
Tất cả các Entity đều kế thừa `BaseEntity` (`created_at`, `updated_at`, `validate()`, `to_dict()`, `mark_updated()`):

#### A. `IELTSExam(BaseEntity)`
Quản lý một đề thi trọn gói (Reading 3 passages, Listening 4 sections, hoặc Speaking prompt set):
*   **Thuộc tính:**
    *   `test_id: Optional[int]`
    *   `title: str` (ví dụ: *"Cambridge IELTS 18 - Academic Reading Test 1"*)
    *   `category: IELTSTestCategory` (`ACADEMIC` hoặc `GENERAL_TRAINING`)
    *   `skill_type: IELTSSkillType` (`READING`, `LISTENING`, `SPEAKING`)
    *   `time_limit_minutes: int` (Reading: 60, Listening: 30, Speaking: 15)
    *   `is_active: bool`
    *   `sections: List[IELTSSection]`
*   **Phương thức:** `add_section(section: IELTSSection) -> None`, `validate() -> bool`, `to_dict() -> Dict[str, Any]`.

#### B. `IELTSSection(BaseEntity)`
Quản lý một phần của đề thi (1 Passage trong bài Reading, 1 Section trong bài Listening, hoặc 1 Part trong Speaking):
*   **Thuộc tính:**
    *   `section_id: Optional[int]`
    *   `test_id: int`
    *   `section_order: int` (`1..3` cho Reading/Speaking; `1..4` cho Listening)
    *   `title: str`
    *   `passage_content: str` (Toàn văn bài đọc cho Reading)
    *   `audio_url: str` (Đường dẫn file âm thanh `.mp3`/`.wav` cho Listening)
    *   `audioscript_text: str` (Toàn văn lời thoại kèm mốc thời gian dẫn chứng cho Listening Review)
    *   `questions: List[IELTSQuestion]`
*   **Phương thức:** `validate() -> bool`, `to_dict() -> Dict[str, Any]`.

#### C. `IELTSQuestion(BaseEntity)`
Quản lý một câu hỏi trắc nghiệm, điền từ hoặc câu hỏi nói trong đề thi:
*   **Thuộc tính:**
    *   `question_id: Optional[int]`
    *   `section_id: int`
    *   `question_number: int` (`1..40`)
    *   `question_type: IELTSQuestionType`
    *   `prompt_text: str`
    *   `options: Dict[str, str]` (Rỗng `{}` nếu là câu điền từ `FILL_BLANK` / `SUMMARY_COMPLETION`)
    *   `accepted_answers: List[str]` (Danh sách các phương án/biến thể đáp án đúng được chấp nhận)
    *   `static_explanation: str` (Lời giải thích vị trí dẫn chứng trong bài đọc/bài nghe)
    *   `word_limit: int` (`0`: không giới hạn; `1`: *ONE WORD ONLY*; `2`: *NO MORE THAN TWO WORDS*)
*   **Phương thức:** `is_correct(user_answer: str) -> bool`, `validate() -> bool`, `to_dict(include_correct_answer: bool = True) -> Dict[str, Any]`.

#### D. `IELTSAttempt(BaseEntity)` & `IELTSAttemptAnswer(BaseEntity)`
Quản lý phiên làm bài thi thử (`attempt_id`, `user_id`, `test_id`, `skill_type`, `raw_score`, `band_score`, `status`, `started_at`, `completed_at`, `answers`) và từng câu trả lời chi tiết (`answer_id`, `attempt_id`, `question_id`, `user_answer`, `is_correct`, `ai_explanation`).

#### E. `IELTSSpeakingSession(BaseEntity)`, `IELTSSpeakingRecording(BaseEntity)` & `IELTSSkillProgress(BaseEntity)`
Lưu trữ điểm 4 tiêu chí Speaking (`fluency_score`, `lexical_score`, `grammar_score`, `pronunciation_score`, `overall_band`), danh sách nút ngữ pháp bị hổng (`linked_grammar_weak_nodes: List[str]`), bản ghi âm từng Part (`audio_file_path`, `transcript_text`, `criteria_feedback`) và thống kê tiến độ tích lũy theo kỹ năng.

---

### 1.4. Các Data Transfer Objects (DTOs) Mới (`models/ielts_dto.py`)

```python
from models.dto import SpeechTranscriptionResult

@dataclass
class STTResponseDTO:
    """Kết quả bóc tách giọng nói phục vụ chấm IELTS Speaking (tích hợp trực tiếp từ SpeechTranscriptionResult của TPhuc)"""
    transcript: str
    duration_seconds: float = 0.0
    words_per_minute: float = 0.0
    pause_count: int = 0
    raw_audio_path: str = ""
    success: bool = True
    error_message: Optional[str] = None

    @classmethod
    def from_speech_result(cls, res: SpeechTranscriptionResult, raw_audio_path: str = "") -> "STTResponseDTO":
        word_count = len(res.transcript.split()) if res.transcript else 0
        wpm = (word_count / (res.duration_seconds / 60.0)) if res.duration_seconds > 0 else 0.0
        return cls(
            transcript=res.transcript,
            duration_seconds=res.duration_seconds,
            words_per_minute=round(wpm, 1),
            pause_count=0,
            raw_audio_path=raw_audio_path,
            success=res.is_success,
            error_message=res.error_message,
        )


@dataclass
class IELTSGradingResultDTO:
    """Kết quả chấm điểm chi tiết một bài thi Reading hoặc Listening"""
    attempt_id: int
    test_id: int
    skill_type: str
    total_questions: int
    correct_count: int
    raw_score_str: str                 # ví dụ: "32/40"
    band_score: float                  # ví dụ: 7.5
    question_evaluations: List[Dict[str, Any]]
    completed_at: str


@dataclass
class SpeakingEvaluationResultDTO:
    """Kết quả Giám khảo AI đánh giá bài thi IELTS Speaking đầy đủ"""
    session_id: int
    attempt_id: int
    overall_band: float
    fluency_score: float
    lexical_score: float
    grammar_score: float
    pronunciation_score: float
    overall_feedback: str
    detailed_part_evaluations: List[Dict[str, Any]]
    linked_grammar_weak_nodes: List[str]  # e.g. ["N6", "N8"] -> Liên thông sang PrepAI DAG
    corrected_transcripts: List[Dict[str, str]]
    sample_high_band_responses: List[str]


@dataclass
class IELTSProgressSummaryDTO:
    """Tổng hợp tiến độ luyện thi IELTS của học viên"""
    user_id: int
    target_band: float
    current_overall_band: float
    reading_band: float
    listening_band: float
    speaking_band: float
    total_exams_taken: int
    recent_attempts: List[Dict[str, Any]]
```

---

## 2. THIẾT KẾ CHI TIẾT TẦNG TRUY XUẤT CSDL (REPOSITORIES & SQL SCHEMAS – CHUẨN MYSQL 8.0)

### 2.1. Script Khởi tạo CSDL Chuẩn MySQL 8.0 (`database/sql/ielts_schema.sql`)
Đã khắc phục lỗi cú pháp `ADD COLUMN IF NOT EXISTS` trên MySQL 8.0 bằng khối `PREPARE` kiểm tra `INFORMATION_SCHEMA.COLUMNS`, đồng bộ `ENUM('ACADEMIC', 'GENERAL_TRAINING')` và bổ sung dữ liệu đề thi mẫu (**Seed Data**):

```sql
-- ============================================================================
-- DDL MỞ RỘNG: PHÂN HỆ LUYỆN THI IELTS CHO HỆ THỐNG GIA SƯ TIẾNG ANH AI (MYSQL 8.0+)
-- ============================================================================

USE english_tutor_ai;

-- 1. Bổ sung cột target_ielts_band vào bảng users an toàn 100% trên MySQL 8.0
SET @dbname = DATABASE();
SET @tablename = 'users';
SET @columnname = 'target_ielts_band';
SET @preparedStatement = (SELECT IF(
  (
    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
    WHERE (TABLE_SCHEMA = @dbname)
      AND (TABLE_NAME = @tablename)
      AND (COLUMN_NAME = @columnname)
  ) > 0,
  'SELECT 1',
  'ALTER TABLE users ADD COLUMN target_ielts_band DECIMAL(2,1) NULL DEFAULT 6.5'
));
PREPARE alterIfNotExists FROM @preparedStatement;
EXECUTE alterIfNotExists;
DEALLOCATE PREPARE alterIfNotExists;

-- 2. Bảng ielts_tests: Danh mục đề thi luyện tập và thi thử trọn gói
CREATE TABLE IF NOT EXISTS ielts_tests (
    test_id INT NOT NULL AUTO_INCREMENT,
    title VARCHAR(200) NOT NULL,
    test_category ENUM('ACADEMIC', 'GENERAL_TRAINING') NOT NULL DEFAULT 'ACADEMIC',
    skill_type ENUM('SPEAKING', 'LISTENING', 'READING', 'FULL_MOCK') NOT NULL,
    time_limit_minutes INT NOT NULL DEFAULT 60,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (test_id),
    INDEX idx_ielts_tests_skill_cat (skill_type, test_category, is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng ielts_sections: Quản lý các bài đọc Passages hoặc các phần Audio Sections
CREATE TABLE IF NOT EXISTS ielts_sections (
    section_id INT NOT NULL AUTO_INCREMENT,
    test_id INT NOT NULL,
    section_order TINYINT NOT NULL COMMENT '1..3 cho Reading/Speaking, 1..4 cho Listening',
    title VARCHAR(200) NOT NULL,
    passage_content LONGTEXT NULL COMMENT 'Nội dung bài đọc cho Reading',
    audio_url VARCHAR(500) NULL COMMENT 'Đường dẫn file âm thanh cho Listening',
    audioscript_text LONGTEXT NULL COMMENT 'Toàn văn lời thoại kèm mốc thời gian dẫn chứng',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (section_id),
    UNIQUE KEY uk_test_section_order (test_id, section_order),
    CONSTRAINT fk_sections_test FOREIGN KEY (test_id)
        REFERENCES ielts_tests (test_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Bảng ielts_questions: Ngân hàng câu hỏi theo format chuẩn khảo thí IELTS
CREATE TABLE IF NOT EXISTS ielts_questions (
    question_id BIGINT NOT NULL AUTO_INCREMENT,
    section_id INT NOT NULL,
    question_number INT NOT NULL COMMENT 'Thứ tự từ 1 đến 40 trong đề thi',
    question_type ENUM(
        'MULTIPLE_CHOICE',
        'FILL_BLANK',
        'TRUE_FALSE_NOT_GIVEN',
        'YES_NO_NOT_GIVEN',
        'MATCHING_HEADINGS',
        'MATCHING_INFORMATION',
        'SUMMARY_COMPLETION'
    ) NOT NULL,
    prompt_text TEXT NOT NULL,
    options_json JSON NULL COMMENT 'Lựa chọn A, B, C, D dưới dạng JSON Object',
    accepted_answers_json JSON NOT NULL COMMENT 'Mảng chứa các xâu đáp án đúng được chấp nhận',
    static_explanation TEXT NULL COMMENT 'Giải thích vị trí bằng chứng trong bài đọc/nghe',
    word_limit TINYINT NOT NULL DEFAULT 0 COMMENT '0: không giới hạn; 1: One word; 2: No more than two words',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (question_id),
    UNIQUE KEY uk_section_question_num (section_id, question_number),
    CONSTRAINT fk_questions_section FOREIGN KEY (section_id)
        REFERENCES ielts_sections (section_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Bảng ielts_attempts: Quản lý các lượt làm bài thi thử của học viên
CREATE TABLE IF NOT EXISTS ielts_attempts (
    attempt_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    test_id INT NOT NULL,
    skill_type ENUM('SPEAKING', 'LISTENING', 'READING') NOT NULL,
    raw_score INT NOT NULL DEFAULT 0 COMMENT 'Số câu đúng thô (e.g. 32/40)',
    band_score DECIMAL(2,1) NOT NULL DEFAULT 0.0 COMMENT 'Band điểm quy đổi (1.0 - 9.0)',
    status ENUM('IN_PROGRESS', 'COMPLETED', 'ABANDONED') NOT NULL DEFAULT 'IN_PROGRESS',
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME NULL,
    PRIMARY KEY (attempt_id),
    INDEX idx_attempts_user_skill (user_id, skill_type, status),
    CONSTRAINT fk_attempts_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_attempts_test FOREIGN KEY (test_id)
        REFERENCES ielts_tests (test_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Bảng ielts_attempt_answers: Lưu chi tiết câu trả lời và kết quả đánh giá từng câu
CREATE TABLE IF NOT EXISTS ielts_attempt_answers (
    answer_id BIGINT NOT NULL AUTO_INCREMENT,
    attempt_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    user_answer TEXT NULL,
    is_correct TINYINT(1) NOT NULL DEFAULT 0,
    ai_explanation TEXT NULL COMMENT 'Lời giải thích của AI nếu học viên bấm yêu cầu',
    answered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (answer_id),
    UNIQUE KEY uk_attempt_question (attempt_id, question_id),
    CONSTRAINT fk_ans_attempt FOREIGN KEY (attempt_id)
        REFERENCES ielts_attempts (attempt_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_ans_question FOREIGN KEY (question_id)
        REFERENCES ielts_questions (question_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Bảng ielts_speaking_sessions: Chi tiết kết quả chấm thi Nói theo 4 tiêu chí
CREATE TABLE IF NOT EXISTS ielts_speaking_sessions (
    speaking_session_id BIGINT NOT NULL AUTO_INCREMENT,
    attempt_id BIGINT NOT NULL,
    user_id INT NOT NULL,
    overall_band DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    fluency_score DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    lexical_score DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    grammar_score DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    pronunciation_score DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    examiner_overall_feedback LONGTEXT NULL,
    linked_grammar_weak_nodes VARCHAR(100) NULL COMMENT 'Mã nút ngữ pháp yếu (e.g. N6,N8) để liên thông DAG',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (speaking_session_id),
    UNIQUE KEY uk_speaking_attempt (attempt_id),
    CONSTRAINT fk_speaking_attempt FOREIGN KEY (attempt_id)
        REFERENCES ielts_attempts (attempt_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_speaking_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Bảng ielts_speaking_recordings: Quản lý file âm thanh và transcript của từng Part
CREATE TABLE IF NOT EXISTS ielts_speaking_recordings (
    recording_id BIGINT NOT NULL AUTO_INCREMENT,
    speaking_session_id BIGINT NOT NULL,
    part_number TINYINT NOT NULL COMMENT '1, 2 hoặc 3',
    question_order TINYINT NOT NULL DEFAULT 1,
    cue_card_prompt TEXT NOT NULL,
    audio_file_path VARCHAR(500) NOT NULL,
    transcript_text LONGTEXT NULL,
    criteria_feedback_json JSON NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (recording_id),
    CONSTRAINT fk_rec_session FOREIGN KEY (speaking_session_id)
        REFERENCES ielts_speaking_sessions (speaking_session_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Bảng ielts_skill_progress: Bảng thống kê tổng hợp biến thiên Band điểm của học viên
CREATE TABLE IF NOT EXISTS ielts_skill_progress (
    progress_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    skill_type ENUM('SPEAKING', 'LISTENING', 'READING') NOT NULL,
    current_band DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    total_attempts INT NOT NULL DEFAULT 0,
    highest_band DECIMAL(2,1) NOT NULL DEFAULT 0.0,
    last_practiced_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (progress_id),
    UNIQUE KEY uk_user_skill_progress (user_id, skill_type),
    CONSTRAINT fk_skill_prog_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

---

### 2.2. Chi tiết Lớp `IELTSExamRepository` (`repositories/ielts_exam_repository.py`)
Hỗ trợ cả truy vấn MySQL và bộ đề mẫu In-Memory Fallback khi chạy kiểm thử offline:

```python
class IELTSExamRepository(BaseRepository):
    """Quản lý truy xuất đề thi IELTS, Sections và Questions (Hỗ trợ Dual-Mode MySQL + In-Memory)"""

    def __init__(self, db_manager=None):
        try:
            super().__init__(db_manager=db_manager)
        except Exception:
            self._db_manager = None

    def get_by_id(self, test_id: int) -> Optional[IELTSExam]:
        """Truy xuất toàn bộ thông tin đề thi kèm các Section và Question đã sắp xếp"""
        if self._db_manager is None:
            return self._get_in_memory_sample_exam(test_id)

        try:
            sql_test = "SELECT * FROM ielts_tests WHERE test_id = %s AND is_active = 1"
            rows = self.execute_query(sql_test, (test_id,))
            if not rows:
                return self._get_in_memory_sample_exam(test_id)
            t_row = rows[0]

            sql_sections = "SELECT * FROM ielts_sections WHERE test_id = %s ORDER BY section_order ASC"
            sec_rows = self.execute_query(sql_sections, (test_id,))

            sections: List[IELTSSection] = []
            for s in sec_rows:
                sql_q = "SELECT * FROM ielts_questions WHERE section_id = %s ORDER BY question_number ASC"
                q_rows = self.execute_query(sql_q, (s["section_id"],))

                questions = [
                    IELTSQuestion(
                        question_id=q["question_id"],
                        section_id=q["section_id"],
                        question_number=q["question_number"],
                        question_type=IELTSQuestionType(q["question_type"]),
                        prompt_text=q["prompt_text"],
                        options=json.loads(q["options_json"]) if q.get("options_json") else {},
                        accepted_answers=json.loads(q["accepted_answers_json"]) if q.get("accepted_answers_json") else [],
                        static_explanation=q.get("static_explanation", ""),
                        word_limit=q.get("word_limit", 0),
                    )
                    for q in q_rows
                ]

                sections.append(
                    IELTSSection(
                        section_id=s["section_id"],
                        test_id=s["test_id"],
                        section_order=s["section_order"],
                        title=s["title"],
                        passage_content=s.get("passage_content", ""),
                        audio_url=s.get("audio_url", ""),
                        audioscript_text=s.get("audioscript_text", ""),
                        questions=questions,
                    )
                )

            return IELTSExam(
                test_id=t_row["test_id"],
                title=t_row["title"],
                category=IELTSTestCategory(t_row["test_category"]),
                skill_type=IELTSSkillType(t_row["skill_type"]),
                time_limit_minutes=t_row["time_limit_minutes"],
                is_active=bool(t_row["is_active"]),
                sections=sections,
            )
        except Exception:
            return self._get_in_memory_sample_exam(test_id)
```

---

### 2.3. Chi tiết Lớp `IELTSAttemptRepository` (`repositories/ielts_attempt_repository.py`)
**Đã sửa lỗi `lastrowid`:** Sử dụng `cursor.lastrowid` để lấy đúng khóa chính tự tăng của lượt thi thay vì lấy nhầm `rowcount`:

```python
class IELTSAttemptRepository(BaseRepository):
    """Quản lý các phiên thi của học viên, nộp bài và lưu vết câu trả lời"""

    def __init__(self, db_manager=None):
        self._in_memory_attempts: Dict[int, IELTSAttempt] = {}
        self._next_attempt_id: int = 1
        try:
            super().__init__(db_manager=db_manager)
        except Exception:
            self._db_manager = None

    def execute_insert(self, sql: str, params: tuple = (), cursor=None) -> int:
        """Thực thi lệnh INSERT và trả về chính xác cursor.lastrowid (Khóa chính tự tăng)"""
        if cursor is not None:
            cursor.execute(sql, params)
            return int(cursor.lastrowid or 0)

        conn = self._db_manager.get_connection()
        local_cursor = conn.cursor()
        try:
            local_cursor.execute(sql, params)
            conn.commit()
            return int(local_cursor.lastrowid or 0)
        except Exception as e:
            conn.rollback()
            raise DatabaseError(f"Lỗi INSERT dữ liệu SQL: {e}") from e
        finally:
            local_cursor.close()
            conn.close()

    def create_attempt(self, attempt: IELTSAttempt, cursor=None) -> IELTSAttempt:
        if self._db_manager is None:
            attempt.attempt_id = self._next_attempt_id
            self._in_memory_attempts[self._next_attempt_id] = attempt
            self._next_attempt_id += 1
            return attempt

        sql = """
            INSERT INTO ielts_attempts (user_id, test_id, skill_type, raw_score, band_score, status, started_at)
            VALUES (%s, %s, %s, %s, %s, %s, NOW())
        """
        params = (
            attempt.user_id,
            attempt.test_id,
            attempt.skill_type.value,
            attempt.raw_score,
            attempt.band_score,
            attempt.status.value,
        )
        attempt_id = self.execute_insert(sql, params, cursor=cursor)
        attempt.attempt_id = attempt_id
        self._in_memory_attempts[attempt_id] = attempt
        return attempt

    def get_by_id(self, attempt_id: int) -> Optional[IELTSAttempt]:
        if attempt_id in self._in_memory_attempts:
            return self._in_memory_attempts[attempt_id]
        if self._db_manager is None:
            return None
        rows = self.execute_query("SELECT * FROM ielts_attempts WHERE attempt_id = %s", (attempt_id,))
        if not rows:
            return None
        r = rows[0]
        return IELTSAttempt(
            attempt_id=r["attempt_id"],
            user_id=r["user_id"],
            test_id=r["test_id"],
            skill_type=IELTSSkillType(r["skill_type"]),
            raw_score=r["raw_score"],
            band_score=float(r["band_score"]),
            status=IELTSAttemptStatus(r["status"]),
        )

    def save_attempt_answers(self, answers: List[IELTSAttemptAnswer], cursor=None) -> bool:
        if self._db_manager is None:
            return True
        sql = """
            INSERT INTO ielts_attempt_answers (attempt_id, question_id, user_answer, is_correct, ai_explanation, answered_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
            ON DUPLICATE KEY UPDATE
                user_answer = VALUES(user_answer),
                is_correct = VALUES(is_correct),
                ai_explanation = VALUES(ai_explanation)
        """
        for ans in answers:
            params = (
                ans.attempt_id,
                ans.question_id,
                ans.user_answer,
                1 if ans.is_correct else 0,
                ans.ai_explanation,
            )
            self.execute_write(sql, params, cursor=cursor)
        return True

    def finalize_attempt(self, attempt_id: int, raw_score: int, band_score: float, cursor=None) -> bool:
        if attempt_id in self._in_memory_attempts:
            self._in_memory_attempts[attempt_id].mark_completed(band_score)
            self._in_memory_attempts[attempt_id].raw_score = raw_score
        if self._db_manager is None:
            return True
        sql = """
            UPDATE ielts_attempts 
            SET raw_score = %s, band_score = %s, status = 'COMPLETED', completed_at = NOW()
            WHERE attempt_id = %s
        """
        return self.execute_write(sql, (raw_score, band_score, attempt_id), cursor=cursor) > 0
```

---

## 3. THIẾT KẾ CHI TIẾT TẦNG NGHIỆP VỤ (SERVICES, DUAL-MODE FALLBACK & ALGORITHMS)

### 3.1. Dịch vụ Quy đổi Thang điểm Chuẩn (`services/ielts_band_calculator.py`)
Cài đặt thuật toán chuyển đổi điểm số chính xác và quy tắc làm tròn Band:

```python
class IELTSBandCalculator:
    """Bộ máy tính toán điểm IELTS Band chuẩn quốc tế"""

    @staticmethod
    def calculate_reading_academic_band(raw_score: int, total_questions: int = 40) -> float:
        """
        Quy đổi điểm thô Reading Academic sang Band Score (1.0 - 9.0).
        Nếu đề luyện tập ngắn có ít hơn 40 câu (ví dụ đề mini 10 câu), tự động quy đổi tỷ lệ tương đương sang thang 40.
        """
        if total_questions > 0 and total_questions != 40:
            scaled_score = int(round((raw_score / total_questions) * 40))
        else:
            scaled_score = raw_score

        clamped = max(0, min(40, scaled_score))
        if clamped >= 39: return 9.0
        if clamped >= 37: return 8.5
        if clamped >= 35: return 8.0
        if clamped >= 33: return 7.5
        if clamped >= 30: return 7.0
        if clamped >= 27: return 6.5
        if clamped >= 23: return 6.0
        if clamped >= 19: return 5.5
        if clamped >= 15: return 5.0
        if clamped >= 13: return 4.5
        if clamped >= 10: return 4.0
        if clamped >= 8:  return 3.5
        if clamped >= 6:  return 3.0
        if clamped >= 4:  return 2.5
        return 2.0

    @staticmethod
    def calculate_listening_band(raw_score: int, total_questions: int = 40) -> float:
        """Quy đổi điểm thô Listening sang Band Score (1.0 - 9.0)"""
        if total_questions > 0 and total_questions != 40:
            scaled_score = int(round((raw_score / total_questions) * 40))
        else:
            scaled_score = raw_score

        clamped = max(0, min(40, scaled_score))
        if clamped >= 39: return 9.0
        if clamped >= 37: return 8.5
        if clamped >= 35: return 8.0
        if clamped >= 32: return 7.5
        if clamped >= 30: return 7.0
        if clamped >= 26: return 6.5
        if clamped >= 23: return 6.0
        if clamped >= 18: return 5.5
        if clamped >= 16: return 5.0
        if clamped >= 13: return 4.5
        if clamped >= 10: return 4.0
        if clamped >= 8:  return 3.5
        if clamped >= 6:  return 3.0
        if clamped >= 4:  return 2.5
        return 2.0

    @staticmethod
    def round_overall_band(average_score: float) -> float:
        """
        Quy tắc làm tròn Band điểm IELTS chính thức:
        - Phần thập phân < 0.25 -> làm tròn xuống 0.0
        - Phần thập phân >= 0.25 và < 0.75 -> làm tròn thành 0.5
        - Phần thập phân >= 0.75 -> làm tròn lên 1.0
        """
        integer_part = int(average_score)
        decimal_part = average_score - integer_part

        if decimal_part < 0.25:
            rounded_decimal = 0.0
        elif decimal_part < 0.75:
            rounded_decimal = 0.5
        else:
            rounded_decimal = 1.0

        return float(integer_part + rounded_decimal)
```

---

### 3.2. Dịch vụ Chấm điểm Đọc hiểu (`services/ielts_reading_service.py`)
**Đã cập nhật Dual-Mode Persistence:** Tự động lưu qua MySQL Transaction khi DB khả dụng, và chạy mượt trên In-Memory khi chạy `pytest` hoặc demo không bật MySQL:

```python
class IELTSReadingService:
    def __init__(self, exam_repo=None, attempt_repo=None, progress_repo=None):
        self._exam_repo = exam_repo or IELTSExamRepository()
        self._attempt_repo = attempt_repo or IELTSAttemptRepository()
        self._progress_repo = progress_repo

    @staticmethod
    def normalize_answer(raw_ans: str) -> str:
        """Làm sạch khoảng trắng dư thừa, ký tự đặc biệt và chuyển về chữ thường"""
        if not raw_ans:
            return ""
        text = str(raw_ans).strip().lower()
        text = re.sub(r"\s+", " ", text)
        return text

    def grade_reading_attempt(self, attempt_id: int, submitted_answers: Dict[int, str]) -> IELTSGradingResultDTO:
        attempt = self._attempt_repo.get_by_id(attempt_id)
        if not attempt:
            raise EntityNotFoundError("IELTSAttempt", attempt_id)

        exam = self._exam_repo.get_by_id(attempt.test_id)
        if not exam:
            raise EntityNotFoundError("IELTSExam", attempt.test_id)

        all_questions = [q for sec in exam.sections for q in sec.questions]
        correct_count = 0
        answer_entities: List[IELTSAttemptAnswer] = []
        evaluations: List[Dict[str, Any]] = []

        for q in all_questions:
            user_raw = submitted_answers.get(q.question_id, "")
            user_clean = self.normalize_answer(user_raw)

            word_count = len(user_clean.split()) if user_clean else 0
            is_correct = False

            if user_clean and (q.word_limit == 0 or word_count <= q.word_limit):
                normalized_accepted = [self.normalize_answer(a) for a in q.accepted_answers]
                if user_clean in normalized_accepted:
                    is_correct = True
                    correct_count += 1

            ans_entity = IELTSAttemptAnswer(
                attempt_id=attempt_id,
                question_id=q.question_id,
                user_answer=user_raw,
                is_correct=is_correct,
                ai_explanation=q.static_explanation,
            )
            answer_entities.append(ans_entity)

            evaluations.append({
                "question_id": q.question_id,
                "question_number": q.question_number,
                "question_type": q.question_type.value,
                "user_answer": user_raw,
                "accepted_answers": q.accepted_answers,
                "is_correct": is_correct,
                "static_explanation": q.static_explanation,
            })

        band_score = IELTSBandCalculator.calculate_reading_academic_band(
            raw_score=correct_count,
            total_questions=len(all_questions),
        )

        # Lưu vào MySQL Transaction nếu kết nối DB khả dụng, ngược lại lưu In-Memory an toàn
        if getattr(self._attempt_repo, "_db_manager", None) is not None:
            try:
                conn_mgr = DatabaseConnectionManager.get_instance()
                with conn_mgr.transaction() as cursor:
                    self._attempt_repo.save_attempt_answers(answer_entities, cursor=cursor)
                    self._attempt_repo.finalize_attempt(attempt_id, correct_count, band_score, cursor=cursor)
            except Exception:
                self._attempt_repo.finalize_attempt(attempt_id, correct_count, band_score)
        else:
            self._attempt_repo.finalize_attempt(attempt_id, correct_count, band_score)

        return IELTSGradingResultDTO(
            attempt_id=attempt_id,
            test_id=exam.test_id,
            skill_type="READING",
            total_questions=len(all_questions),
            correct_count=correct_count,
            raw_score_str=f"{correct_count}/{len(all_questions)}",
            band_score=band_score,
            question_evaluations=evaluations,
            completed_at=datetime.now().isoformat(),
        )
```

---

### 3.3. Dịch vụ Giám khảo AI & Cầu nối Ngữ pháp (`services/ielts_speaking_service.py`)
Xử lý pipeline âm thanh (kế thừa `SpeechAdapterInterface` và `PronunciationMatcher` từ nhánh `TPhuc`) và liên thông sang Đồ thị tri thức DAG (`N1..N8`):

```python
class IELTSSpeakingService:
    def __init__(
        self,
        speaking_repo=None,
        attempt_repo=None,
        audio_storage=None,
        speech_adapter: Optional[SpeechAdapterInterface] = None,
        llm_adapter: Optional[LLMApiAdapter] = None,
        pronunciation_matcher: Optional[PronunciationMatcher] = None,
        nav_service=None,
    ):
        self._speaking_repo = speaking_repo
        self._attempt_repo = attempt_repo or IELTSAttemptRepository()
        self._audio_storage = audio_storage or AudioStorageService()
        # Tái sử dụng tầng Speech Adapter từ nhánh TPhuc (hỗ trợ cả Whisper API và Mock offline)
        self._speech_adapter = speech_adapter or SpeechAdapterFactory.get_adapter()
        # Tái sử dụng LLM Adapter để chấm điểm Rubric 4 tiêu chí
        self._llm_adapter = llm_adapter or get_llm_adapter()
        # Tái sử dụng thuật toán so khớp phát âm siêu tốc (<5ms) từ TPhuc
        self._pronunciation_matcher = pronunciation_matcher or PronunciationMatcher()
        self._nav_service = nav_service

    @staticmethod
    def extract_grammar_nodes_from_feedback(grammar_errors: List[Dict[str, str]]) -> List[str]:
        """
        Cầu nối thông minh: Ánh xạ lỗi ngữ pháp trong bài nói sang 8 nút Đồ thị Tri thức (KnowledgeGraph):
        - Sai to be / hòa hợp chủ vị -> N1
        - Sai trợ động từ do/does/did -> N2
        - Sai phân từ 2 / irregular verbs -> N3
        - Sai thì hiện tại đơn -> N4
        - Sai thì hiện tại tiếp diễn -> N5
        - Sai quá khứ đơn -> N6
        - Sai hiện tại hoàn thành -> N7
        - Sai câu bị động -> N8
        """
        detected_nodes = set()
        for err in grammar_errors:
            err_type = (err.get("type", "") + " " + err.get("error", "")).lower()
            if "to be" in err_type or "subject-verb" in err_type:
                detected_nodes.add("N1")
            if "auxiliary" in err_type or "do/does/did" in err_type or "question form" in err_type:
                detected_nodes.add("N2")
            if "irregular" in err_type or "past participle" in err_type:
                detected_nodes.add("N3")
            if "present continuous" in err_type:
                detected_nodes.add("N5")
            if "present simple" in err_type:
                detected_nodes.add("N4")
            if "past simple" in err_type or "past tense" in err_type:
                detected_nodes.add("N6")
            if "present perfect" in err_type:
                detected_nodes.add("N7")
            if "passive" in err_type:
                detected_nodes.add("N8")
        return sorted(list(detected_nodes))
```

---

## 4. THIẾT KẾ CHI TIẾT TẦNG ĐIỀU PHỐI (CONTROLLERS & API CONTRACTS)

Mọi Controller đều kế thừa `BaseController` (`controllers/base.py`) và thực thi an toàn qua `_safe_execute()`:
*   `IELTSReadingController`: `get_exam_detail(test_id)`, `start_exam_attempt(user_id, test_id)`, `submit_reading_answers(attempt_id, answers_dict)`.
*   `IELTSListeningController`: `get_exam_detail(test_id)`, `start_exam_attempt(user_id, test_id)`, `submit_listening_answers(attempt_id, answers_dict)`.
*   `IELTSSpeakingController`: `save_part_audio(user_id, attempt_id, part_num, audio_bytes)`, `complete_and_evaluate_test(attempt_id, user_id, recordings_payload)`.

---

## 5. THIẾT KẾ CHI TIẾT TẦNG TÍCH HỢP TRÍ TUỆ NHÂN TẠO (AI ADAPTERS & PROMPTS)

### 5.1. Tái sử dụng Tầng Speech-to-Text Adapter (`ai/adapters.py`)
Tận dụng kiến trúc **`SpeechAdapterInterface`** đã được xây dựng sẵn trên nhánh **`TPhuc`**, không nhồi nhét STT vào `LLMApiAdapter` nhằm tuân thủ nguyên tắc Single Responsibility:
1. **STT Engine (`SpeechAdapterInterface`):**
   * Sử dụng `OpenAIWhisperAdapter` khi online để bóc tách giọng nói bài thi IELTS Speaking thành văn bản tiếng Anh.
   * Sử dụng `MockSpeechAdapter` khi chạy unit tests hoặc chạy offline mà không cần API key.
   * Lấy adapter qua Factory: `speech_adapter = SpeechAdapterFactory.get_adapter()`.
2. **LLM Evaluation Engine (`LLMApiAdapter`):**
   * Đánh giá ma trận Rubric 4 tiêu chí (Fluency, Lexical, Grammar, Pronunciation) thông qua `LLMApiAdapter.call_api_explain(prompt)` hoặc `call_api_speaking_evaluation(prompt)`:

```python
class LLMApiAdapter(ABC):
    # Các hàm cũ giữ nguyên: call_api_explain, call_api_generate_quiz, call_api_chat...

    def call_api_speaking_evaluation(self, prompt: str) -> LLMResponse:
        """Gửi prompt kèm tiêu chí Band Descriptors yêu cầu AI chấm điểm bài thi Nói IELTS"""
        return self.call_api_explain(prompt)
```

---

## 6. THIẾT KẾ GIAO DIỆN STREAMLIT (`@st.fragment` & `st.audio_input`) & QUẢN LÝ SESSION STATE

### 6.1. Quản lý Trạng thái Session (`ui/state_manager.py`)
Bổ sung các khóa trạng thái độc lập cho từng phòng thi để học viên chuyển qua lại không bị mất bài đang làm:

```python
# Các khóa mới trong st.session_state:
"active_page": "DASHBOARD" | "QUIZ" | "PROGRESS" | "IELTS_READING" | "IELTS_LISTENING" | "IELTS_SPEAKING"
"ielts_reading_attempt_id": Optional[int]
"ielts_reading_answers": Dict[int, str]
"ielts_listening_attempt_id": Optional[int]
"ielts_listening_answers": Dict[int, str]
"ielts_speaking_attempt_id": Optional[int]
"ielts_speaking_current_part": int (1, 2, 3)
"ielts_speaking_recorded_parts": Dict[int, str]  # part_num -> audio_file_path
"ielts_speaking_evaluation_result": Optional[SpeakingEvaluationResultDTO]
```

---

### 6.2. Thiết kế Giao diện Phòng Nghe & Phòng Đọc với `@st.fragment` (`ui/ielts_listening_view.py` & `ui/ielts_reading_view.py`)
Để khắc phục triệt để hiện tượng Streamlit rerun làm ngắt quãng file âm thanh `st.audio()` đang phát hoặc làm cuộn lại bài đọc:

```python
class IELTSListeningView:
    def render(self, user_id: int) -> None:
        # 1. Trình phát Audio cố định ở tầng ngoài (Không bị rerun khi chọn đáp án)
        st.audio(current_section.audio_url, format="audio/mp3")

        # 2. Bọc vùng câu hỏi trong @st.fragment
        self._render_questions_fragment(user_id, exam, attempt_id)

    @st.fragment
    def _render_questions_fragment(self, user_id: int, exam: IELTSExam, attempt_id: int) -> None:
        """Mọi thao tác chọn radio / điền text bên trong hàm này chỉ rerun cục bộ, không chạm tới st.audio()"""
        # Render 4 tabs Section 1..4 và nút Nộp bài
```

---

### 6.3. Thiết kế Giao diện Phòng Nói AI với `st.audio_input` (`ui/ielts_speaking_view.py`)
Sử dụng component thu âm gốc `st.audio_input()` của Streamlit (không phụ thuộc WebRTC C++):

```python
audio_file = st.audio_input(
    f"🎙️ Nhấn biểu tượng Micro để ghi âm câu trả lời Part {current_part}",
    key=f"speaking_mic_part_{current_part}",
)
if audio_file is not None:
    audio_bytes = audio_file.getvalue()
    res = self.speaking_controller.save_part_audio(
        user_id=user_id,
        attempt_id=attempt_id,
        part_num=current_part,
        audio_bytes=audio_bytes,
    )
```

Khi có kết quả chấm điểm (`SpeakingEvaluationResultDTO`), nếu `linked_grammar_weak_nodes` khác rỗng (ví dụ `["N6", "N8"]`), hiển thị **Callout Box Cầu nối Ngữ pháp**:
- Khi học viên bấm nút **`👉 Ôn tập ngay chuyên đề bị hổng trên Đồ thị Tri thức`**, hệ thống gán `st.session_state["selected_target_node_id"] = weak_nodes[0]`, gọi `SessionStateManager.navigate_to("DASHBOARD")` và `st.rerun()`.

---

## 7. QUY TRÌNH THỰC HIỆN TUẦN TỰ 19 BƯỚC (STEP-BY-STEP IMPLEMENTATION)

1.  **Bước 1 (`database/sql/ielts_schema.sql`):** Thực thi script SQL tạo 8 bảng `ielts_*` và mở rộng cột `target_ielts_band` bằng khối `PREPARE` chuẩn MySQL 8.0.
2.  **Bước 2 (`models/enums.py`, `models/ielts_models.py`, `models/ielts_dto.py`):** Bổ sung Enums, 8 Entity classes kế thừa `BaseEntity` và 4 DTO classes.
3.  **Bước 3 (`models/user.py`, `repositories/user_repository.py`):** Mở rộng `User` entity (`target_ielts_band = 6.5`) và thêm hàm `update_ielts_target()` vào `UserRepository`.
4.  **Bước 4 (`services/ielts_band_calculator.py`):** Viết bộ máy quy đổi Raw Score sang Band Score và viết test case kiểm thử `tests/test_ielts_band_calculator.py`.
5.  **Bước 5 (`repositories/ielts_exam_repository.py`, `ielts_attempt_repository.py`):** Viết các lớp Repository hỗ trợ Dual-Mode (MySQL + In-Memory Fallback) và dùng `cursor.lastrowid` trong `execute_insert()`.
6.  **Bước 6 (`services/ielts_reading_service.py`):** Viết service chấm điểm bài đọc theo chuỗi xác định (`normalize_answer` & kiểm tra `word_limit`).
7.  **Bước 7 (`controllers/ielts_reading_controller.py`):** Viết controller điều phối phân hệ Reading kế thừa `BaseController`.
8.  **Bước 8 (`ui/ielts_reading_view.py`):** Viết giao diện Split-View kết hợp `@st.fragment` trên Streamlit.
9.  **Bước 9 (`services/audio_storage_service.py`):** Viết service tiếp nhận, xác thực và lưu trữ file ghi âm WAV/WebM/MP3 vào thư mục `uploads/audio/`.
10. **Bước 10 (`services/ielts_listening_service.py`):** Viết service chấm điểm bài nghe (chuẩn hóa số, giờ, chính tả Anh–Anh/Anh–Mỹ) và truy vết dẫn chứng audioscript.
11. **Bước 11 (`controllers/ielts_listening_controller.py`):** Viết controller điều phối phân hệ Listening kế thừa `BaseController`.
12. **Bước 12 (`ui/ielts_listening_view.py`):** Viết giao diện phòng nghe tích hợp `st.audio()` cố định ở trên và `@st.fragment` cho câu hỏi ở dưới.
13. **Bước 13 (`ai/adapters.py`, `ai/prompt_builder.py`, `ai/validator.py`):** Tái sử dụng `SpeechAdapterInterface` & `SpeechAdapterFactory` từ nhánh `TPhuc` phục vụ STT; bổ sung `build_ielts_speaking_evaluation_prompt()` vào `PromptBuilder` và `validate_ielts_speaking_feedback()` vào `AIResponseValidator`.
14. **Bước 14 (`services/ielts_speaking_service.py`):** Viết Giám khảo AI chấm 4 tiêu chí chuẩn IELTS Band Descriptors kết hợp `PronunciationMatcher` từ `TPhuc`.
15. **Bước 15 (`services/ielts_speaking_service.py` - Bridge):** Viết thuật toán `extract_grammar_nodes_from_feedback()` ánh xạ lỗi ngữ pháp sang mã nút `N1..N8` của `KnowledgeGraph`.
16. **Bước 16 (`controllers/ielts_speaking_controller.py`):** Viết Controller điều phối thu âm và chấm thi Speaking.
17. **Bước 17 (`ui/ielts_speaking_view.py`):** Hoàn thiện View phòng thi Nói ảo 3 Parts sử dụng `st.audio_input()` và nút điều hướng Cầu nối Ngữ pháp.
18. **Bước 18 (`app/container.py`, `ui/state_manager.py`, `main.py`):** Đăng ký 3 Controller mới vào `AppContainer`, bổ sung các mục điều hướng IELTS trên Sidebar và định tuyến hiển thị.
19. **Bước 19 (`tests/`):** Chạy toàn bộ bộ kiểm thử tự động, bảo đảm **58 test cũ** (bao gồm toàn bộ bài test phân hệ của `TPhuc`) và toàn bộ **test IELTS mới** đều đạt `PASSED 100%`.

---

## 8. MA TRẬN TRUY XUẤT NGUỒN GỐC & TÁI SỬ DỤNG (TRACEABILITY & REUSABILITY)

| Mã Yêu cầu | Entity / DTO liên quan | Service phụ trách | Controller phụ trách | Thành phần Tái sử dụng từ Codebase (`haiphong` & `TPhuc`) |
| :--- | :--- | :--- | :--- | :--- |
| `REQ-IELTS-01` | `User` (mở rộng) | `UserService` | `AuthController` | Bảng `users`, `utils/security.py` |
| `REQ-IELTS-02` | 8 Entities `ielts_*` | *N/A (Database)* | *N/A* | `database/connection.py` (Pool & Transaction) |
| `REQ-IELTS-03` | *File metadata* | `AudioStorageService` | `IELTSSpeakingController` | Thư mục tĩnh `uploads/audio/` |
| `REQ-IELTS-04` | *N/A* | `IELTSBandCalculator` | Các IELTS Controllers | Thuật toán toán học chuẩn IELTS |
| `REQ-IELTS-05` | `IELTSExam`, `IELTSSection` | `IELTSReadingService` | `IELTSReadingController` | `BaseController`, CSS Tokens trong `state_manager.py` |
| `REQ-IELTS-06` | `IELTSQuestion`, `IELTSAttempt` | `IELTSReadingService` | `IELTSReadingController` | `BaseRepository`, Dual-Mode In-Memory Fallback |
| `REQ-IELTS-07` | `IELTSAttemptAnswer` | `AITutorService` | `IELTSReadingController` | `services/ai_tutor_service.py` |
| `REQ-IELTS-08` | `IELTSSection` | `IELTSListeningService`| `IELTSListeningController`| `BaseController`, `st.audio()` + `@st.fragment` |
| `REQ-IELTS-09` | `IELTSQuestion`, `IELTSAttempt` | `IELTSListeningService`| `IELTSListeningController`| Logic chuẩn hóa chuỗi |
| `REQ-IELTS-10` | `IELTSSection` (Audioscript) | `IELTSListeningService`| `IELTSListeningController`| `BaseRepository` |
| `REQ-IELTS-11` | `IELTSSpeakingRecording` | `AudioStorageService` | `IELTSSpeakingController` | `st.audio_input()` & Streamlit Session State |
| `REQ-IELTS-12` | `STTResponseDTO` | `ai/adapters.py` (STT) | `IELTSSpeakingController` | **`SpeechAdapterInterface` (`OpenAIWhisperAdapter`, `MockSpeechAdapter`) từ `TPhuc`** |
| `REQ-IELTS-13` | `IELTSSpeakingSession` | `IELTSSpeakingService` | `IELTSSpeakingController` | `app/container.py` |
| `REQ-IELTS-14` | `SpeakingEvaluationResultDTO` | `IELTSSpeakingService` | `IELTSSpeakingController` | `PromptBuilder`, `AIResponseValidator`, **`PronunciationMatcher` từ `TPhuc`** |
| `REQ-IELTS-15` | `IELTSSpeakingSession` | `NavigationService` | `IELTSSpeakingController` | **`KnowledgeGraph` DAG & $A^*$ Search (`N1..N8`)** |
