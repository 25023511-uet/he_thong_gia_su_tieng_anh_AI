# TÀI LIỆU HƯỚNG DẪN BÀN GIAO & PHÂN CHIA MODULE CHO CÁC AI AGENT
## DỰ ÁN: MỞ RỘNG NỀN TẢNG LUYỆN THI IELTS (PREPAI IELTS EXPANSION – V1.3)
### (AI AGENTS HANDOVER & MODULAR IMPLEMENTATION GUIDE – ĐỒNG BỘ HẠ TẦNG SPEECH ADAPTER & PRONUNCIATION TỪ NHÁNH TPHUC)

- **Mục tiêu:** Cung cấp tài liệu cô đọng, rõ ràng về kiến trúc và nhiệm vụ kỹ thuật để các AI Agent khác có thể tiếp nhận và lập trình độc lập theo từng phân hệ trên **branch `TPhuc` / `haiphong`** mà không bị xung đột.
- **Mô hình kiến trúc:** Modular Monolith (Pluggable Sub-domains) + Dual-Mode Persistence (MySQL 8.0 + In-Memory Fallback).
- **Codebase hiện tại:** Đang hoạt động ổn định trên branch `TPhuc` với **58/58 bài test tự động PASSED 100%**.

---

## 1. NGUYÊN TẮC CỐT LÕI BẮT BUỘC CHO MỌI AI AGENT (GOLDEN RULES)

Mọi AI khi tiếp nhận lập trình bất kỳ module nào đều phải tuân thủ nghiêm ngặt **7 quy tắc vàng** sau:

1. **Quy tắc Controller (`BaseController`):** Mọi Controller mới đều phải kế thừa `BaseController` (`controllers/base.py`) và bọc toàn bộ logic trong `self._safe_execute("action_name", func)`. Kết quả trả về luôn là `ServiceResponse[T]`.
2. **Quy tắc Entity (`BaseEntity`):** Mọi Entity miền nghiệp vụ mới đều phải kế thừa `BaseEntity` (`models/base.py`) và cài đặt 2 phương thức trừu tượng: `validate() -> bool` và `to_dict() -> Dict[str, Any]`.
3. **Quy tắc Repository (`BaseRepository`) & Lấy `lastrowid` chính xác:** Mọi thao tác với CSDL đều kế thừa `BaseRepository` (`repositories/base_repository.py`). **Lưu ý quan trọng:** Hàm `BaseRepository.execute_write()` hiện trả về `cursor.rowcount` (số dòng bị tác động = 1), **không phải `cursor.lastrowid`**. Do đó khi `INSERT` bản ghi cần lấy khóa chính tự tăng (`attempt_id`, `speaking_session_id`), bắt buộc phải dùng hàm `execute_insert()` lấy `cursor.lastrowid`.
4. **Quy tắc Dual-Mode (MySQL + In-Memory Fallback):** Giống như các Service hiện có trên codebase, mọi `IELTS*Service` và `IELTS*Repository` phải bọc kết nối MySQL an toàn và có sẵn **bộ đề mẫu In-Memory (1 đề Reading, 1 đề Listening, 1 đề Speaking)** để khi chạy `pytest` hoặc demo trên máy chưa bật MySQL Server thì ứng dụng vẫn hoạt động trơn tru 100%, không văng `DatabaseConnectionError`.
5. **Quy tắc Tái sử dụng Tầng Giọng nói (Speech Adapter & Pronunciation Matcher):** Không nhồi nhét STT vào `LLMApiAdapter`. Bắt buộc tái sử dụng `SpeechAdapterInterface`, `OpenAIWhisperAdapter`, `MockSpeechAdapter`, `SpeechAdapterFactory.get_adapter()` và `PronunciationMatcher` đã được bạn Phúc xây dựng hoàn chỉnh trong `ai/adapters.py` và `ai/pronunciation_matcher.py`.
6. **Bảo vệ 100% Codebase Cũ:** Tuyệt đối không xóa, không đổi tên, không chạy lệnh `ALTER TABLE` phá vỡ các bảng CSDL cũ. Toàn bộ **58 test cases hiện tại** trong thư mục `tests/` phải luôn luôn `PASSED`.
7. **Chi phí AI tối ưu:** Phân hệ **Reading và Listening bắt buộc chấm điểm bằng code Python thuần (Deterministic)**, không dùng LLM token. LLM (Gemini 2.5 Flash / Dify / OpenAI) chỉ được gọi cho phân hệ **Speaking** hoặc khi học viên chủ động bấm nút *"Giải thích câu sai"*.

---

## 2. PHÂN CHIA THIẾT KẾ THEO 5 MODULE LẬP TRÌNH ĐỘC LẬP

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                        TỔNG THỂ 5 MODULE CHO AI AGENT                       │
├───────────────────┬─────────────────────────────────────────────────────────┤
│ MODULE 1 (CORE)   │ CSDL Mới (MySQL 8.0 Safe), Models, DTOs, Band Calculator│
│ MODULE 2 (READING)│ Giao diện Split-View (@st.fragment), Chấm T/F/NG, Điền từ│
│ MODULE 3 (LISTEN) │ Trình phát audio chống giật (@st.fragment), Audioscript │
│ MODULE 4 (SPEAK)  │ Thu âm st.audio_input, Bóc STT, Chấm 4 Tiêu chí, Cầu DAG│
│ MODULE 5 (SHELL)  │ Ghép nối AppContainer, Sidebar & Bảng tiến độ tổng hợp  │
└───────────────────┴─────────────────────────────────────────────────────────┘
```

---

### MODULE 1: HẠ TẦNG DỮ LIỆU & DỊCH VỤ DÙNG CHUNG (SHARED FOUNDATION)
> **Dành cho AI phụ trách:** Database Migration, Base Models, Repositories và Tiện ích âm thanh.

#### A. Database Layer
*   **File cần tạo:** `database/sql/ielts_schema.sql`
*   **Nhiệm vụ:**
    *   Tạo 8 bảng mới với tiền tố `ielts_`: `ielts_tests`, `ielts_sections`, `ielts_questions`, `ielts_attempts`, `ielts_attempt_answers`, `ielts_speaking_sessions`, `ielts_speaking_recordings`, `ielts_skill_progress`.
    *   **Lưu ý tương thích MySQL 8.0:** Không dùng `ALTER TABLE users ADD COLUMN IF NOT EXISTS...` trần (vì cú pháp đó của MariaDB, gây lỗi `Syntax Error 1064` trên MySQL 8.0). Sử dụng khối `PREPARE` kiểm tra `INFORMATION_SCHEMA.COLUMNS` trước khi thêm cột `target_ielts_band DECIMAL(2,1) NULL DEFAULT 6.5`.
    *   **Đồng bộ Enum:** Cột `test_category` trong bảng `ielts_tests` sử dụng `ENUM('ACADEMIC', 'GENERAL_TRAINING')` khớp 100% với Python Enum `IELTSTestCategory`.
    *   Kèm sẵn dữ liệu khởi tạo mẫu (**Seed Data**) cho tối thiểu 1 đề Reading, 1 đề Listening và 1 đề Speaking trong `ielts_schema.sql`.

#### B. Model & Repository Layer
*   **File cần tạo/sửa:**
    *   `models/enums.py` (sửa nhẹ): Thêm các Enum `IELTSSkillType`, `IELTSTestCategory` (có cả `GENERAL_TRAINING = "GENERAL_TRAINING"` và alias `GENERAL = "GENERAL_TRAINING"`), `IELTSQuestionType`, `IELTSAttemptStatus`, `SpeakingPartNumber`.
    *   `models/ielts_models.py` (tạo mới): Khai báo 8 Entities kế thừa `BaseEntity` (`IELTSExam`, `IELTSSection`, `IELTSQuestion`, `IELTSAttempt`, `IELTSAttemptAnswer`, `IELTSSpeakingSession`, `IELTSSpeakingRecording`, `IELTSSkillProgress`).
    *   `models/ielts_dto.py` (tạo mới): Khai báo `IELTSExamDetailDTO`, `IELTSGradingResultDTO`, `SpeakingEvaluationResultDTO`, `STTResponseDTO`, `IELTSProgressSummaryDTO`.
    *   `repositories/ielts_exam_repository.py` (tạo mới): Lấy danh sách đề thi, lấy chi tiết đề kèm toàn bộ Sections và Questions (có bộ đề mẫu In-Memory fallback nếu chưa kết nối MySQL).
    *   `repositories/ielts_attempt_repository.py` (tạo mới): Lưu lượt thi với hàm `execute_insert()` trả về đúng `cursor.lastrowid` cho `attempt.attempt_id`, và lưu câu trả lời trong một Transaction an toàn (`save_attempt_answers`).

#### C. Service Layer
*   **File cần tạo:**
    *   `services/ielts_band_calculator.py`: Logic quy đổi điểm thô (0–40) sang Band score (1.0–9.0) cho Reading, Listening và thuật toán làm tròn chuẩn IELTS (`.25` làm tròn lên `.5`; `.75` làm tròn lên `1.0`).
    *   `services/audio_storage_service.py`: Lưu file âm thanh WAV/WebM/MP3 vào thư mục `uploads/audio/`, kiểm tra dung lượng $\le 25\text{ MB}$.

#### D. Checklist Kiểm thử cho Module 1:
- [ ] Chạy file `ielts_schema.sql` trên MySQL 8.0 không báo lỗi cú pháp `1064`.
- [ ] Kiểm tra `create_attempt()` trả về đúng `attempt_id` tăng dần (`1, 2, 3...`), không bị kẹt ở giá trị `rowcount = 1`.
- [ ] Viết `tests/test_ielts_band_calculator.py` kiểm tra các mốc điểm quy đổi biên (`39 câu -> 9.0`; `23 câu -> 6.0`...).
- [ ] Chạy `python -m pytest` bảo đảm 39 test cũ vẫn pass 100%.

---

### MODULE 2: PHÂN HỆ IELTS READING (READING PRACTICE ROOM)
> **Dành cho AI phụ trách:** Giao diện đọc hiểu Split-View, bộ chấm điểm xác định không tốn token AI.

#### A. Database & Model Interaction
*   Đọc dữ liệu từ `ielts_tests` (loại `READING`), `ielts_sections` (chứa `passage_content`), và `ielts_questions` (hoặc từ kho đề mẫu In-Memory nếu chạy offline).
*   Ghi kết quả vào `ielts_attempts` và `ielts_attempt_answers`.

#### B. Service Layer
*   **File cần tạo:** `services/ielts_reading_service.py`
*   **Nhiệm vụ nghiệp vụ:**
    *   Hàm `normalize_answer(ans: str) -> str`: Cắt khoảng trắng thừa, đưa về chữ thường.
    *   Hàm `grade_reading_attempt(attempt_id: int, submitted_answers: Dict[int, str]) -> IELTSGradingResultDTO`:
        *   Duyệt qua toàn bộ câu hỏi của đề thi.
        *   Kiểm tra giới hạn số từ (`word_limit`): Nếu đề yêu cầu *"NO MORE THAN TWO WORDS"* (`word_limit=2`) mà học viên điền 3 từ thì tự động chấm sai.
        *   So khớp chuỗi với danh sách đáp án hợp lệ trong `accepted_answers`.
        *   Tính tổng điểm thô, gọi `IELTSBandCalculator` để lấy Band điểm.
        *   Nếu MySQL khả dụng: Mở Transaction qua `DatabaseConnectionManager.get_instance().transaction()` để lưu đồng thời điểm và toàn bộ câu trả lời; nếu chạy chế độ In-Memory: lưu vào `_in_memory_attempts`.

#### C. Controller Layer
*   **File cần tạo:** `controllers/ielts_reading_controller.py`
*   **Nhiệm vụ:** Kế thừa `BaseController`, cung cấp các hàm bọc trong `_safe_execute()`:
    *   `get_exam_detail(test_id: int) -> ServiceResponse[IELTSExam]` (ẩn đáp án đúng khi đang làm bài).
    *   `start_exam_attempt(user_id: int, test_id: int) -> ServiceResponse[IELTSAttempt]`.
    *   `submit_reading_answers(attempt_id: int, answers_dict: Dict[int, str]) -> ServiceResponse[IELTSGradingResultDTO]`.

#### D. UI Layer (Presentation)
*   **File cần tạo:** `ui/ielts_reading_view.py`
*   **Nhiệm vụ:**
    *   Layout chia 2 cột Streamlit (`st.columns([1, 1], gap="large")`): Cột trái (`st.container(height=620)`) cuộn bài đọc Passage; cột phải hiển thị danh sách câu hỏi.
    *   **Chống giật giao diện bằng `@st.fragment`:** Bọc cột câu hỏi và thanh Question Palette bên trong `@st.fragment` để mỗi lần học viên chọn đáp án không làm cuộn lại vị trí đang đọc ở cột Passage bên trái.
    *   Khi nộp bài xong: Chuyển sang chế độ xem lại (Review Mode), tô màu xanh lá cho câu đúng, màu đỏ cho câu sai và hiển thị giải thích vị trí dẫn chứng.

#### E. Checklist Kiểm thử cho Module 2:
- [ ] Chấm đúng các dạng: True/False/Not Given, Trắc nghiệm, Điền từ (kể cả khi chạy pytest không bật MySQL).
- [ ] Điền quá số từ quy định (`word_limit`) tự động bị tính là sai.
- [ ] Nộp bài xong hiển thị đúng Band Score quy đổi.

---

### MODULE 3: PHÂN HỆ IELTS LISTENING (LISTENING PRACTICE ROOM)
> **Dành cho AI phụ trách:** Trình phát âm thanh không bị ngắt quãng, chia 4 Sections, Audioscript Evidence.

#### A. Database & Model Interaction
*   Đọc dữ liệu từ `ielts_sections` (chứa `audio_url` và `audioscript_text`) và `ielts_questions`.

#### B. Service Layer
*   **File cần tạo:** `services/ielts_listening_service.py`
*   **Nhiệm vụ nghiệp vụ:**
    *   Hàm `normalize_listening_answer(ans: str) -> str`: Chuẩn hóa các biến thể số (ví dụ: `15th` vs `fifteenth`), giờ (`9:30 am` vs `9.30am`), chính tả Anh–Anh và Anh–Mỹ (`colour` vs `color`, `centre` vs `center`).
    *   Hàm `grade_listening_attempt(attempt_id: int, submitted_answers: Dict[int, str]) -> IELTSGradingResultDTO`: Chấm điểm tự động và tính Band Score Listening.
    *   Hàm `get_section_audioscript(section_id: int) -> Dict[str, Any]`: Trích xuất toàn văn lời thoại kèm vị trí dẫn chứng đáp án.

#### C. Controller Layer
*   **File cần tạo:** `controllers/ielts_listening_controller.py`
*   **Nhiệm vụ:** Kế thừa `BaseController`:
    *   `get_exam_detail(test_id: int) -> ServiceResponse[IELTSExam]`.
    *   `start_exam_attempt(user_id: int, test_id: int) -> ServiceResponse[IELTSAttempt]`.
    *   `submit_listening_answers(attempt_id: int, answers_dict: Dict[int, str]) -> ServiceResponse[IELTSGradingResultDTO]`.

#### D. UI Layer (Presentation)
*   **File cần tạo:** `ui/ielts_listening_view.py`
*   **Nhiệm vụ:**
    *   Đặt trình phát âm thanh `st.audio()` ở khung cố định phía trên cùng.
    *   **Bắt buộc dùng `@st.fragment` (hoặc `st.form`) cho khu vực câu hỏi:** Bọc toàn bộ 4 tabs câu hỏi (Section 1, 2, 3, 4) bên trong hàm được trang trí bởi `@st.fragment`. Điều này đảm bảo khi học viên tích chọn đáp án hoặc gõ từ vào ô trống thì Streamlit chỉ rerun bên trong fragment câu hỏi, **tuyệt đối không làm trình phát `st.audio()` ở phía trên bị dừng hoặc tua lại từ đầu**.
    *   Sau khi nộp bài: Mở khóa tab **Audioscript & Dẫn chứng**, làm nổi bật câu thoại chứa đáp án đúng.

#### E. Checklist Kiểm thử cho Module 3:
- [ ] Âm thanh `st.audio()` phát liên tục, không bị reset về `00:00` khi học viên chọn đáp án ở bên dưới.
- [ ] Chấm điểm chính xác các biến thể số, giờ và từ vựng Anh–Anh / Anh–Mỹ.

---

### MODULE 4: PHÂN HỆ IELTS SPEAKING & GIÁM KHẢO AI (AI EXAMINER & BRIDGE)
> **Dành cho AI phụ trách:** Thu âm microphone chuẩn Streamlit, Tái sử dụng Speech Adapter từ nhánh `TPhuc`, Chấm 4 tiêu chí IELTS và liên thông Đồ thị tri thức DAG.

#### A. Speech-to-Text (STT) & AI Infrastructure
*   **File liên quan:** `ai/adapters.py`
*   **Nhiệm vụ:**
    *   **Tái sử dụng 100% tầng Speech Adapter có sẵn từ nhánh `TPhuc`:**
        *   Sử dụng `SpeechAdapterInterface.transcribe(audio_bytes)` và `SpeechAdapterFactory.get_adapter()` để gỡ băng giọng nói của thí sinh thành `SpeechTranscriptionResult`.
        *   Không viết lại STT hay nhồi nhét phương thức STT vào `LLMApiAdapter`.
        *   Khi chạy unit test hoặc offline, hệ thống tự động fallback sang `MockSpeechAdapter`.
    *   **Tầng LLM Examiner:** Sử dụng `LLMApiAdapter.call_api_explain(prompt)` để chấm bài thi Nói theo ma trận Rubric IELTS Band Descriptors.
*   **File cần sửa:** `ai/prompt_builder.py` & `ai/validator.py`
    *   Thêm hàm `build_ielts_speaking_evaluation_prompt(interview_transcript: str) -> str`: Nạp ma trận Rubric 4 tiêu chí chuẩn Hội đồng Anh (FC, LR, GRA, PR) và ép khuôn đầu ra JSON nghiêm ngặt.
    *   Thêm hàm `validate_ielts_speaking_feedback(raw_response: str) -> Dict[str, Any]` trong `AIResponseValidator` để parse an toàn kết quả JSON từ LLM.
    *   *(Tùy chọn nâng cao)*: Tái sử dụng `PronunciationMatcher` từ `ai/pronunciation_matcher.py` của `TPhuc` để chấm điểm định lượng tiêu chí Pronunciation (PR).

#### B. Service Layer & Cầu Nối Ngữ Pháp (Grammar Bridge)
*   **File cần tạo:** `services/ielts_speaking_service.py`
*   **Nhiệm vụ nghiệp vụ:**
    *   Hàm `evaluate_full_speaking_session(attempt_id, user_id, part_recordings) -> SpeakingEvaluationResultDTO`:
        1. Gọi `self._speech_adapter.transcribe(audio_bytes)` bóc transcript từng Part từ mảng bytes âm thanh.
        2. Gửi transcript và rubric lên LLM Adapter để nhận kết quả chấm 4 tiêu chí.
        3. Phân tích lỗi ngữ pháp để tìm các nút bị hổng (`N1` đến `N8` của `KnowledgeGraph`).
        4. Lưu kết quả vào bảng `ielts_speaking_sessions` (hoặc bộ nhớ In-Memory nếu chạy offline).
    *   Hàm `extract_grammar_nodes_from_feedback(grammar_errors: List[Dict]) -> List[str]`:
        *   Sai chia động từ To Be $\rightarrow$ gán nhãn `N1`.
        *   Sai trợ động từ Do/Does/Did $\rightarrow$ gán nhãn `N2`.
        *   Sai động từ bất quy tắc V3/V-ed $\rightarrow$ gán nhãn `N3`.
        *   Sai thì hiện tại đơn / tiếp diễn $\rightarrow$ gán nhãn `N4`, `N5`.
        *   Sai thì quá khứ đơn $\rightarrow$ gán nhãn `N6`.
        *   Sai thì hiện tại hoàn thành $\rightarrow$ gán nhãn `N7`.
        *   Sai cấu trúc câu bị động $\rightarrow$ gán nhãn `N8`.

#### C. Controller Layer
*   **File cần tạo:** `controllers/ielts_speaking_controller.py`
*   **Nhiệm vụ:** Kế thừa `BaseController`:
    *   `save_part_audio(user_id, attempt_id, part_num, audio_bytes) -> ServiceResponse[str]`.
    *   `complete_and_evaluate_test(attempt_id, user_id, recordings_payload) -> ServiceResponse[SpeakingEvaluationResultDTO]`.

#### D. UI Layer (Presentation)
*   **File cần tạo:** `ui/ielts_speaking_view.py`
*   **Nhiệm vụ:**
    *   **Thu âm giọng nói bằng `st.audio_input()` gốc của Streamlit:** Sử dụng trực tiếp `audio_val = st.audio_input("🎙️ Nhấn biểu tượng Micro để ghi âm câu trả lời")` (kèm fallback `st.file_uploader` cho file `.wav`/`.mp3`). Tuyệt đối **không** dùng `streamlit-webrtc` để tránh lỗi build thư viện C++ trên Windows.
    *   Điều phối lần lượt qua 3 phần:
        *   *Part 1:* Phỏng vấn các câu hỏi ngắn.
        *   *Part 2:* Cue Card có hướng dẫn chuẩn bị 1 phút và độc thoại 2 phút.
        *   *Part 3:* Thảo luận phản biện chuyên sâu.
    *   Màn hình kết quả thi: Hiển thị Overall Band (ví dụ 6.5) và điểm 4 tiêu chí; hiển thị **Callout Box Cầu nối Ngữ pháp**:  
        *“Bạn bị mất điểm GRA do nhầm lẫn ở Thì Quá khứ đơn (N6) và Câu bị động (N8). Bấm vào đây để Gia sư AI hướng dẫn ôn tập ngay trên Đồ thị tri thức!”* $\rightarrow$ Click vào sẽ tự động gán `selected_target_node_id` và chuyển hướng sang hệ thống gia sư ngữ pháp $A^*$.

#### E. Checklist Kiểm thử cho Module 4:
- [ ] Thu âm qua `st.audio_input()` mượt mà, file `.wav` lưu đúng thư mục `uploads/audio/`.
- [ ] AI trả về đúng định dạng JSON 4 tiêu chí, có fallback an toàn nếu mất mạng.
- [ ] Cầu nối ngữ pháp trích xuất chính xác mã nút `N1`..`N8` và điều hướng đúng sang hệ thống gia sư cũ.

---

### MODULE 5: TÍCH HỢP SHELL & BẢNG TIẾN ĐỘ TỔNG HỢP (INTEGRATION)
> **Dành cho AI phụ trách:** Ghép nối các Controller vào Container, mở rộng thanh điều hướng Sidebar và Bảng theo dõi tiến độ.

#### A. Dependency Injection Container
*   **File cần sửa:** `app/container.py`
*   **Nhiệm vụ:**
    *   Khởi tạo các Repository và Service IELTS mới.
    *   Khởi tạo 3 Controllers mới: `ielts_reading_controller`, `ielts_listening_controller`, `ielts_speaking_controller`.
    *   Đóng gói vào đối tượng `AppContainer` (giữ nguyên 5 controller cũ).

#### B. Streamlit App Shell
*   **File cần sửa:** `ui/state_manager.py` và `main.py`
*   **Nhiệm vụ:**
    *   Mở rộng `SessionStateManager.navigate_to(page)` chấp nhận các trang mới: `"DASHBOARD"`, `"QUIZ"`, `"PROGRESS"`, `"IELTS_READING"`, `"IELTS_LISTENING"`, `"IELTS_SPEAKING"`.
    *   Khởi tạo các khóa state riêng biệt cho từng phòng thi (`ielts_reading_state`, `ielts_listening_state`, `ielts_speaking_state`) để học viên chuyển tab không bị mất bài đang làm dở.
    *   Thêm các mục điều hướng mới trên Sidebar bên trái:
        *   🏠 **Tổng quan & Lộ trình Ngữ pháp** (`DASHBOARD`)
        *   ✍️ **Phòng Luyện tập Ngữ pháp** (`QUIZ`)
        *   📖 **IELTS Reading Room** (`IELTS_READING`)
        *   🎧 **IELTS Listening Room** (`IELTS_LISTENING`)
        *   🎙️ **IELTS Speaking AI Room** (`IELTS_SPEAKING`)

---

## 3. THỨ TỰ PHỐI HỢP TRIỂN KHAI GIỮA CÁC AI (EXECUTION ORDER)

```mermaid
flowchart LR
    M1["AI 1: Module 1 (Database, Models, DTOs & Band Calc)"] --> M2["AI 2: Module 2 (IELTS Reading)"]
    M1 --> M3["AI 3: Module 3 (IELTS Listening)"]
    M1 --> M4["AI 4: Module 4 (IELTS Speaking & AI Bridge)"]
    M2 --> M5["AI 5: Module 5 (Tích hợp Container, main.py & Pytest)"]
    M3 --> M5
    M4 --> M5
```

1. **AI 1 hoàn thành Module 1 trước:** Tạo xong `ielts_schema.sql`, `models/ielts_models.py`, `models/ielts_dto.py`, `repositories/ielts_*` và `services/ielts_band_calculator.py`.
2. **AI 2, AI 3, AI 4 chạy song song:**
   * AI 2 làm phân hệ Reading (`ielts_reading_service.py`, `ielts_reading_controller.py`, `ielts_reading_view.py`).
   * AI 3 làm phân hệ Listening (`ielts_listening_service.py`, `ielts_listening_controller.py`, `ielts_listening_view.py`).
   * AI 4 làm phân hệ Speaking & AI (`ai/adapters.py`, `ai/prompt_builder.py`, `ielts_speaking_service.py`, `ielts_speaking_controller.py`, `ielts_speaking_view.py`).
3. **AI 5 làm bước tích hợp cuối cùng:** Ghép nối vào `app/container.py`, `ui/state_manager.py`, `main.py` và chạy toàn bộ test suite kiểm thử.
