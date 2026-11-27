-- ============================================================================
-- DDL SCRIPT: HỆ THỐNG GIA SƯ TIẾNG ANH THÔNG MINH (MYSQL 8.0+)
-- ============================================================================
CREATE DATABASE IF NOT EXISTS english_tutor_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE english_tutor_ai;

-- 1. Bảng knowledge_nodes: Danh mục các nút kiến thức trên Đồ thị tri thức
CREATE TABLE IF NOT EXISTS knowledge_nodes (
    node_id VARCHAR(20) NOT NULL,
    node_name VARCHAR(150) NOT NULL,
    level_tier TINYINT NOT NULL COMMENT '1: Nền tảng gốc, 2: Ứng dụng cơ bản, 3: Phức hợp',
    description TEXT NULL,
    pass_threshold DECIMAL(4,2) NOT NULL DEFAULT 3.50,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (node_id),
    CONSTRAINT chk_node_tier CHECK (level_tier BETWEEN 1 AND 3),
    CONSTRAINT chk_node_threshold CHECK (pass_threshold BETWEEN 0.00 AND 10.00),
    INDEX idx_nodes_tier (level_tier)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Bảng node_prerequisites: Quan hệ tiên quyết giữa các nút (DAG Edges)
CREATE TABLE IF NOT EXISTS node_prerequisites (
    node_id VARCHAR(20) NOT NULL COMMENT 'Nút đích (cần học sau)',
    prereq_node_id VARCHAR(20) NOT NULL COMMENT 'Nút tiên quyết (phải qua trước)',
    PRIMARY KEY (node_id, prereq_node_id),
    CONSTRAINT fk_prereq_node FOREIGN KEY (node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE,
    CONSTRAINT fk_prereq_parent FOREIGN KEY (prereq_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE RESTRICT,
    CONSTRAINT chk_no_self_loop CHECK (node_id <> prereq_node_id),
    INDEX idx_prereq_parent (prereq_node_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng users: Hồ sơ học sinh và Điểm neo điều hướng (target_node, focus_node)
CREATE TABLE IF NOT EXISTS users (
    user_id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role ENUM('STUDENT', 'ADMIN') NOT NULL DEFAULT 'STUDENT',
    has_completed_diagnostic TINYINT(1) NOT NULL DEFAULT 0,
    target_node_id VARCHAR(20) NULL,
    focus_node_id VARCHAR(20) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    UNIQUE KEY uk_users_username (username),
    CONSTRAINT fk_users_target_node FOREIGN KEY (target_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT fk_users_focus_node FOREIGN KEY (focus_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Bảng user_progress: Quản lý Điểm yếu (Weakness Score) và trạng thái mở khóa
CREATE TABLE IF NOT EXISTS user_progress (
    progress_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    node_id VARCHAR(20) NOT NULL,
    weakness_score DECIMAL(4,2) NOT NULL DEFAULT 5.00 COMMENT 'Thang 0.00 - 10.00, càng cao càng yếu',
    is_unlocked TINYINT(1) NOT NULL DEFAULT 0,
    attempts_count INT NOT NULL DEFAULT 0,
    last_practiced_at DATETIME NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (progress_id),
    UNIQUE KEY uk_user_node (user_id, node_id),
    INDEX idx_progress_weakness (user_id, weakness_score),
    CONSTRAINT fk_progress_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_progress_node FOREIGN KEY (node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_weakness_range CHECK (weakness_score BETWEEN 0.00 AND 10.00)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Bảng questions: Ngân hàng câu hỏi trắc nghiệm (Tĩnh & AI Sinh tạo)
CREATE TABLE IF NOT EXISTS questions (
    question_id BIGINT NOT NULL AUTO_INCREMENT,
    node_id VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option CHAR(1) NOT NULL,
    difficulty TINYINT NOT NULL DEFAULT 1,
    source_type ENUM('BANK_STATIC', 'AI_GENERATED') NOT NULL DEFAULT 'BANK_STATIC',
    static_explanation TEXT NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (question_id),
    INDEX idx_questions_node_src (node_id, source_type, is_active),
    CONSTRAINT fk_questions_node FOREIGN KEY (node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_correct_option CHECK (correct_option IN ('A', 'B', 'C', 'D')),
    CONSTRAINT chk_question_diff CHECK (difficulty BETWEEN 1 AND 3)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Bảng quiz_sessions: Phiên làm bài kiểm tra đầu vào / bài ôn tập
CREATE TABLE IF NOT EXISTS quiz_sessions (
    session_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    quiz_type ENUM('DIAGNOSTIC', 'REMEDIAL_AI', 'TOPIC_PRACTICE') NOT NULL,
    target_node_id VARCHAR(20) NULL,
    status ENUM('IN_PROGRESS', 'COMPLETED', 'ABANDONED') NOT NULL DEFAULT 'IN_PROGRESS',
    total_questions INT NOT NULL,
    correct_count INT NOT NULL DEFAULT 0,
    score_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    submitted_at DATETIME NULL,
    PRIMARY KEY (session_id),
    INDEX idx_sessions_user_status (user_id, status, started_at),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_sessions_node FOREIGN KEY (target_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Bảng quiz_answers: Chi tiết câu hỏi trong phiên thi, lựa chọn của học sinh & lời giải thích AI
CREATE TABLE IF NOT EXISTS quiz_answers (
    answer_id BIGINT NOT NULL AUTO_INCREMENT,
    session_id BIGINT NOT NULL,
    question_id BIGINT NOT NULL,
    question_order INT NOT NULL DEFAULT 1,
    selected_option CHAR(1) NULL,
    is_correct TINYINT(1) NOT NULL DEFAULT 0,
    ai_explanation TEXT NULL,
    answered_at DATETIME NULL,
    PRIMARY KEY (answer_id),
    UNIQUE KEY uk_session_question (session_id, question_id),
    CONSTRAINT fk_answers_session FOREIGN KEY (session_id)
        REFERENCES quiz_sessions (session_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_answers_question FOREIGN KEY (question_id)
        REFERENCES questions (question_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT chk_selected_option CHECK (selected_option IS NULL OR selected_option IN ('A', 'B', 'C', 'D'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Bảng weakness_history: Lịch sử biến thiên điểm yếu theo thời gian
CREATE TABLE IF NOT EXISTS weakness_history (
    history_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    node_id VARCHAR(20) NOT NULL,
    session_id BIGINT NULL,
    old_score DECIMAL(4,2) NOT NULL,
    new_score DECIMAL(4,2) NOT NULL,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (history_id),
    INDEX idx_hist_user_node_time (user_id, node_id, recorded_at),
    CONSTRAINT fk_hist_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_hist_node FOREIGN KEY (node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_hist_session FOREIGN KEY (session_id)
        REFERENCES quiz_sessions (session_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Bảng learning_paths & learning_path_steps: Lộ trình học được đề xuất bởi thuật toán
CREATE TABLE IF NOT EXISTS learning_paths (
    path_id BIGINT NOT NULL AUTO_INCREMENT,
    user_id INT NOT NULL,
    target_node_id VARCHAR(20) NOT NULL,
    focus_node_id VARCHAR(20) NOT NULL,
    algorithm_used VARCHAR(30) NOT NULL DEFAULT 'ASTAR',
    total_cost DECIMAL(6,2) NOT NULL DEFAULT 0.00,
    is_target_unlocked TINYINT(1) NOT NULL DEFAULT 0,
    decision_message TEXT NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (path_id),
    INDEX idx_paths_user_active (user_id, is_active, created_at),
    CONSTRAINT fk_paths_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_paths_target FOREIGN KEY (target_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_paths_focus FOREIGN KEY (focus_node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS learning_path_steps (
    step_id BIGINT NOT NULL AUTO_INCREMENT,
    path_id BIGINT NOT NULL,
    step_order INT NOT NULL,
    node_id VARCHAR(20) NOT NULL,
    snapshot_weakness DECIMAL(4,2) NOT NULL,
    step_status ENUM('PENDING', 'CURRENT_FOCUS', 'COMPLETED') NOT NULL DEFAULT 'PENDING',
    PRIMARY KEY (step_id),
    UNIQUE KEY uk_path_step_order (path_id, step_order),
    CONSTRAINT fk_steps_path FOREIGN KEY (path_id)
        REFERENCES learning_paths (path_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_steps_node FOREIGN KEY (node_id)
        REFERENCES knowledge_nodes (node_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Bảng ai_interaction_logs: Nhật ký tương tác LLM runtime & dữ liệu xuất Sản phẩm 3
CREATE TABLE IF NOT EXISTS ai_interaction_logs (
    log_id BIGINT NOT NULL AUTO_INCREMENT,
    log_code VARCHAR(30) NOT NULL,
    user_id INT NULL,
    interaction_type ENUM('EXPLAIN_ERROR', 'GENERATE_QUIZ', 'CHATBOT_QUERY', 'CHAT_TUTOR', 'SPEAKING_COACH') NOT NULL,
    model_name VARCHAR(50) NOT NULL,
    prompt_text LONGTEXT NOT NULL,
    raw_response LONGTEXT NULL,
    validation_status ENUM('SUCCESS', 'INVALID_JSON', 'API_ERROR', 'FALLBACK_STATIC') NOT NULL,
    latency_ms INT NOT NULL DEFAULT 0,
    notes TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (log_id),
    UNIQUE KEY uk_ailog_code (log_code),
    INDEX idx_ailog_type_status (interaction_type, validation_status),
    CONSTRAINT fk_ailog_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Bảng reading_passages: Lưu trữ danh mục bài đọc IELTS
CREATE TABLE IF NOT EXISTS reading_passages (
    passage_id VARCHAR(50) NOT NULL COMMENT 'Mã định danh bài đọc, ví dụ: reading_01, reading_02, reading_03',
    test_id VARCHAR(64) NOT NULL DEFAULT 'ielts_actual_test_01' COMMENT 'Mã đề thi Full Test (VD: ielts_actual_test_01, cam21_test_01)',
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

-- 12. Bảng reading_questions: Lưu trữ các câu hỏi đi kèm từng bài đọc
CREATE TABLE IF NOT EXISTS reading_questions (
    question_id VARCHAR(50) NOT NULL COMMENT 'Mã câu hỏi, ví dụ: r1_q01, r1_q02...',
    passage_id VARCHAR(50) NOT NULL COMMENT 'Khóa ngoại tham chiếu đến reading_passages',
    question_order INT NOT NULL DEFAULT 1 COMMENT 'Thứ tự hiển thị câu hỏi trong bài đọc',
    question_type VARCHAR(50) NOT NULL COMMENT 'MULTIPLE_CHOICE, MATCHING_FEATURES, SHORT_ANSWER, SUMMARY_COMPLETION, MATCHING_HEADINGS, TRUE_FALSE_NOT_GIVEN, YES_NO_NOT_GIVEN',
    stem TEXT NOT NULL COMMENT 'Nội dung câu hỏi',
    option_a TEXT NOT NULL COMMENT 'Nội dung phương án A',
    option_b TEXT NOT NULL COMMENT 'Nội dung phương án B',
    option_c TEXT NOT NULL COMMENT 'Nội dung phương án C',
    option_d TEXT NULL COMMENT 'Nội dung phương án D (có thể NULL)',
    options_json JSON NULL COMMENT 'Mảng JSON hoặc Dict đầy đủ các lựa chọn khi có nhiều hơn 4 phương án hoặc câu điền từ',
    correct_option VARCHAR(255) NOT NULL COMMENT 'Đáp án đúng: A/B/C/D hoặc cụm từ/con số đáp án điền từ',
    explanation TEXT NOT NULL COMMENT 'Dẫn chứng trích dẫn và lời giải thích tiếng Việt chuẩn có sẵn trong đề bài',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (question_id),
    INDEX idx_reading_passage_order (passage_id, question_order),
    CONSTRAINT fk_reading_question_passage FOREIGN KEY (passage_id)
        REFERENCES reading_passages (passage_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Bảng listening_exams: Lưu trữ thông tin đề thi nghe IELTS
CREATE TABLE IF NOT EXISTS listening_exams (
    id VARCHAR(64) NOT NULL COMMENT 'Mã định danh đề thi nghe: listening_ielts_01',
    title VARCHAR(255) NOT NULL COMMENT 'Tiêu đề đề thi',
    category VARCHAR(100) NOT NULL DEFAULT 'IELTS Academic / General' COMMENT 'Phân loại đề thi',
    time_limit_minutes INT NOT NULL DEFAULT 30 COMMENT 'Thời gian làm bài quy định (phút)',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Bảng listening_sections: Lưu trữ từng phần nghe (Recordings 1-4)
CREATE TABLE IF NOT EXISTS listening_sections (
    section_id VARCHAR(64) NOT NULL COMMENT 'Mã phần nghe: lis_01_rec_01',
    exam_id VARCHAR(64) NOT NULL COMMENT 'Khóa ngoại tham chiếu đến listening_exams',
    section_order INT NOT NULL COMMENT 'Thứ tự phần nghe: 1, 2, 3, hoặc 4',
    title VARCHAR(255) NOT NULL COMMENT 'Tiêu đề phần nghe',
    audio_url VARCHAR(500) NOT NULL COMMENT 'Đường dẫn file audio nghe (.mp3)',
    audioscript_text LONGTEXT NOT NULL COMMENT 'Toàn văn lời thoại kèm mốc thời gian [mm:ss]',
    question_count INT NOT NULL DEFAULT 10 COMMENT 'Số lượng câu hỏi trong recording (chuẩn 10 câu)',
    tags JSON NULL COMMENT 'Mảng JSON các tags dạng bài: ["#[Listening] Note/Form Completion"]',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (section_id),
    INDEX idx_exam_section_order (exam_id, section_order),
    CONSTRAINT fk_listening_section_exam FOREIGN KEY (exam_id)
        REFERENCES listening_exams (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Bảng listening_questions: Lưu trữ các câu hỏi đi kèm từng recording
CREATE TABLE IF NOT EXISTS listening_questions (
    id VARCHAR(64) NOT NULL COMMENT 'Mã câu hỏi: lis_01_q01',
    section_id VARCHAR(64) NOT NULL COMMENT 'Khóa ngoại tham chiếu đến listening_sections',
    section_order INT NOT NULL DEFAULT 1 COMMENT 'Thứ tự section (1-4)',
    question_order INT NOT NULL DEFAULT 1 COMMENT 'Thứ tự câu hỏi trong recording hoặc đề thi',
    type VARCHAR(50) NOT NULL COMMENT 'FORM_COMPLETION, NOTE_COMPLETION, TABLE_COMPLETION, MULTIPLE_CHOICE, MATCHING, MAP_PLAN_DIAGRAM_LABELLING, SHORT_ANSWER',
    stem TEXT NOT NULL COMMENT 'Nội dung câu hỏi / gợi ý điền từ',
    options JSON NULL COMMENT 'Mảng JSON hoặc Dict các phương án trắc nghiệm',
    correct_answers JSON NOT NULL COMMENT 'Mảng JSON chứa các biến thể đáp án đúng: ["15", "15th", "fifteenth"]',
    explanation TEXT NULL COMMENT 'Lời giải thích và dẫn chứng trích xuất từ audioscript',
    timestamp VARCHAR(20) NULL COMMENT 'Mốc thời gian phát âm trong audio [mm:ss]',
    word_limit INT NULL DEFAULT 1 COMMENT 'Giới hạn số lượng từ cho phép',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    INDEX idx_listening_section_order (section_id, question_order),
    CONSTRAINT fk_listening_question_section FOREIGN KEY (section_id)
        REFERENCES listening_sections (section_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. Bảng listening_attempts: Lưu trữ kết quả lượt làm bài thi nghe của học viên
CREATE TABLE IF NOT EXISTS listening_attempts (
    id VARCHAR(64) NOT NULL COMMENT 'Mã lượt làm bài: UUID hoặc attempt_xxx',
    user_id INT NOT NULL COMMENT 'Khóa ngoại tham chiếu người dùng',
    exam_id VARCHAR(64) NOT NULL COMMENT 'Khóa ngoại tham chiếu đề thi',
    total_questions INT NOT NULL COMMENT 'Tổng số câu chấm điểm (10 nếu làm lẻ, 40 nếu làm full)',
    correct_count INT NOT NULL COMMENT 'Số câu trả lời đúng',
    score_10 DECIMAL(3, 1) NOT NULL COMMENT 'Điểm quy đổi thang 10',
    band_score DECIMAL(2, 1) NOT NULL COMMENT 'Điểm IELTS Band (0.0 - 9.0)',
    time_taken_seconds INT NULL COMMENT 'Thời gian hoàn thành bài thi (giây)',
    user_answers JSON NOT NULL COMMENT 'Chi tiết bài làm nộp của học viên (JSON)',
    completed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Thời gian nộp bài',
    PRIMARY KEY (id),
    INDEX idx_listening_attempt_user (user_id),
    INDEX idx_listening_attempt_exam (exam_id),
    CONSTRAINT fk_listening_attempt_user FOREIGN KEY (user_id)
        REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_listening_attempt_exam FOREIGN KEY (exam_id)
        REFERENCES listening_exams (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. Bảng reading_attempts: Lưu trữ kết quả lượt làm bài thi đọc hiểu của học viên
CREATE TABLE IF NOT EXISTS reading_attempts (
    id VARCHAR(64) NOT NULL COMMENT 'Mã lượt làm bài: UUID hoặc attempt_xxx',
    user_id INT NOT NULL COMMENT 'Khóa ngoại tham chiếu người dùng',
    test_id VARCHAR(64) NOT NULL COMMENT 'Mã đề thi Reading (VD: ielts_actual_test_01, cam21_reading_test_01)',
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

-- ============================================================================
-- SEED DATA: 8 NÚT KIẾN THỨC TIẾNG ANH & QUAN HỆ TIÊN QUYẾT
-- ============================================================================
INSERT INTO knowledge_nodes (node_id, node_name, level_tier, description, pass_threshold) VALUES
('N1', 'Động từ "To Be" (am/is/are/was/were)', 1, 'Cách chia và sử dụng động từ To Be ở hiện tại và quá khứ.', 3.50),
('N2', 'Trợ động từ (Do/Does/Did & Have/Has)', 1, 'Cách dùng trợ động từ trong câu phủ định và nghi vấn.', 3.50),
('N3', 'Động từ Bất quy tắc & Phân từ 2 (V3/V-ed)', 1, 'Bảng động từ bất quy tắc và cách thành lập Past Participle.', 3.50),
('N4', 'Thì Hiện tại đơn (Present Simple)', 2, 'Cấu trúc, dấu hiệu nhận biết và cách dùng thì Hiện tại đơn.', 3.50),
('N5', 'Thì Hiện tại tiếp diễn (Present Continuous)', 2, 'Cấu trúc S + am/is/are + V-ing diễn tả hành động đang xảy ra.', 3.50),
('N6', 'Thì Quá khứ đơn (Past Simple)', 2, 'Cấu trúc và cách dùng thì Quá khứ đơn với V2/V-ed và Did.', 3.50),
('N7', 'Thì Hiện tại hoàn thành (Present Perfect)', 3, 'Cấu trúc S + have/has + V3/V-ed và các dấu hiệu since/for/already/yet.', 3.50),
('N8', 'Câu bị động cơ bản (Passive Voice)', 3, 'Cấu trúc S + be + V3/V-ed chuyển đổi từ câu chủ động sang bị động.', 3.50)
ON DUPLICATE KEY UPDATE node_name = VALUES(node_name);

INSERT IGNORE INTO node_prerequisites (node_id, prereq_node_id) VALUES
('N4', 'N1'), ('N4', 'N2'),
('N5', 'N1'),
('N6', 'N1'), ('N6', 'N2'),
('N7', 'N2'), ('N7', 'N3'),
('N8', 'N1'), ('N8', 'N3'), ('N8', 'N4');
