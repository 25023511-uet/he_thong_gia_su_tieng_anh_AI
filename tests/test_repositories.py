"""
Unit Tests cho Tầng Data Access (Repositories & Database - Module 4)
Kiểm thử các nghiệp vụ CSDL:
1. QuizSessionRepository: Lưu bài nộp và Transaction atomic (commit/rollback)
2. AILogRepository: Ghi log và xuất nhật ký AI phục vụ REQ-12 / Sản phẩm 3
3. KnowledgeGraphRepository & PrerequisiteRepository: Truy vấn đồ thị DAG và tiên quyết theo Hợp đồng INT-04
4. DatabaseInitializer: Nạp schema DDL và Seed Data ngân hàng câu hỏi
5. UserService: Cơ chế Offline Fallback Storage bảo toàn tài khoản khi không có MySQL
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from database.initializer import DatabaseInitializer
from models.listening_models import ListeningExam, ListeningQuestion, ListeningSection
from models.reading_models import ReadingPassage, ReadingQuestion
from repositories.ai_log_repository import AILogRepository
from repositories.knowledge_node_repository import KnowledgeGraphRepository, KnowledgeNodeRepository
from repositories.listening_repository import ListeningRepository
from repositories.prerequisite_repository import PrerequisiteRepository
from repositories.quiz_session_repository import QuizSessionRepository
from repositories.reading_repository import ReadingRepository
from services.user_service import UserService
from utils.exceptions import DatabaseError, ValidationError


class TestRepositories(unittest.TestCase):
    """Kiểm thử bộ Repositories và Tầng CSDL (Module 4)"""

    def setUp(self):
        from contextlib import contextmanager

        self.mock_db = MagicMock()
        self.mock_conn = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_db.get_connection.return_value = self.mock_conn
        self.mock_conn.cursor.return_value = self.mock_cursor

        @contextmanager
        def mock_transaction():
            self.mock_conn.start_transaction()
            try:
                yield self.mock_cursor
                self.mock_conn.commit()
            except Exception as e:
                self.mock_conn.rollback()
                raise DatabaseError(f"Transaction thất bại, đã rollback: {e}") from e

        self.mock_db.transaction = mock_transaction

    # =========================================================================
    # 1. QUIZ SESSION REPOSITORY & TRANSACTIONS
    # =========================================================================
    def test_quiz_session_save_submission_success(self):
        """Kiểm tra save_submission ghi thành công đồng thời cả session và answers trong 1 transaction"""
        repo = QuizSessionRepository(db_manager=self.mock_db)

        # Mock execute_write trả về rowcount / ID
        with patch.object(repo, "execute_write", return_value=1) as mock_write:
            answers = [
                {
                    "question_id": 101,
                    "user_answer": "A",
                    "is_correct": True,
                    "explanation": "Chính xác thì hiện tại đơn",
                },
                {
                    "question_id": 102,
                    "user_answer": "C",
                    "is_correct": False,
                    "explanation": "Cần dùng thì quá khứ hoàn thành",
                },
            ]
            result = repo.save_submission(
                session_id=1,
                score=5.0,
                correct_count=1,
                answers=answers,
            )

            self.assertTrue(result)
            self.mock_conn.commit.assert_called_once()
            self.mock_conn.rollback.assert_not_called()
            # 1 lần cập nhật session + 2 lần chèn answers = 3 lần execute_write
            self.assertEqual(mock_write.call_count, 3)

    def test_quiz_session_save_submission_atomic_rollback(self):
        """Kiểm tra save_submission tự động rollback toàn bộ khi có lỗi xảy ra ở chi tiết answers"""
        repo = QuizSessionRepository(db_manager=self.mock_db)

        # Giả lập lỗi ở câu trả lời thứ 2
        with patch.object(
            repo,
            "execute_write",
            side_effect=[1, 1, Exception("Lỗi ghi dữ liệu câu trả lời 2")],
        ):
            answers = [
                {"question_id": 101, "user_answer": "A", "is_correct": True},
                {"question_id": 102, "user_answer": "B", "is_correct": False},
            ]

            with self.assertRaises(DatabaseError) as ctx:
                repo.save_submission(
                    session_id=1,
                    score=5.0,
                    correct_count=1,
                    answers=answers,
                )

            self.assertIn("rollback", str(ctx.exception).lower())
            self.mock_conn.rollback.assert_called_once()
            self.mock_conn.commit.assert_not_called()

    # =========================================================================
    # 2. AI LOG REPOSITORY & EXPORT LOGS (REQ-12)
    # =========================================================================
    def test_ai_log_get_logs_for_export(self):
        """Kiểm tra get_logs_for_export trả về đúng cấu trúc chuẩn bị xuất báo cáo môn học"""
        repo = AILogRepository(db_manager=self.mock_db)

        dummy_logs = [
            {
                "log_id": 1,
                "user_id": 10,
                "prompt_type": "CHAT",
                "prompt_text": "Giải thích thì quá khứ đơn",
                "response_text": "Thì quá khứ đơn diễn tả hành động đã xảy ra...",
                "model_name": "gemini-1.5-flash",
                "latency_ms": 320,
                "created_at": "2026-11-17 10:00:00",
            },
            {
                "log_id": 2,
                "user_id": 10,
                "prompt_type": "GEN_QUIZ",
                "prompt_text": "Sinh 5 câu hỏi N1",
                "response_text": '{"questions": [...]}',
                "model_name": "gemini-1.5-flash",
                "latency_ms": 540,
                "created_at": "2026-11-17 10:05:00",
            },
        ]

        with patch.object(repo, "execute_query", return_value=dummy_logs) as mock_query:
            logs = repo.get_logs_for_export(limit=50)

            self.assertEqual(len(logs), 2)
            self.assertEqual(logs[0]["prompt_type"], "CHAT")
            self.assertEqual(logs[1]["model_name"], "gemini-1.5-flash")
            mock_query.assert_called_once()
            args, _ = mock_query.call_args
            self.assertIn("SELECT", args[0])
            self.assertIn("ORDER BY created_at DESC", args[0])

    # =========================================================================
    # 3. KNOWLEDGE GRAPH REPOSITORY & INT-04 CONTRACT
    # =========================================================================
    def test_knowledge_graph_get_prerequisites_int04(self):
        """Kiểm tra get_prerequisites trả về đúng kiểu list[str] theo Hợp đồng INT-04"""
        repo = KnowledgeGraphRepository(db_manager=self.mock_db)

        # Giả lập CSDL trả về các dòng prereq_node_id cho N8
        db_rows = [{"prereq_node_id": "N1"}, {"prereq_node_id": "N3"}, {"prereq_node_id": "N4"}]

        with patch.object(repo, "execute_query", return_value=db_rows):
            prereqs = repo.get_prerequisites("N8")

            self.assertIsInstance(prereqs, list)
            self.assertEqual(prereqs, ["N1", "N3", "N4"])

    def test_prerequisite_repository_queries(self):
        """Kiểm tra PrerequisiteRepository dùng đúng bảng node_prerequisites và cột prereq_node_id"""
        repo = PrerequisiteRepository(db_manager=self.mock_db)

        with patch.object(repo, "execute_query", return_value=[{"prereq_node_id": "N2"}]) as mock_q:
            ids = repo.get_prerequisite_ids("N5")
            self.assertEqual(ids, ["N2"])
            sql = mock_q.call_args[0][0]
            self.assertIn("node_prerequisites", sql)
            self.assertIn("prereq_node_id", sql)

    # =========================================================================
    # 4. DATABASE INITIALIZER & SCHEMA SEED
    # =========================================================================
    def test_database_initializer_paths_and_parsing(self):
        """Kiểm tra đường dẫn file DDL schema.sql và seed_questions.sql tồn tại và đọc hợp lệ"""
        schema_path = DatabaseInitializer.get_default_schema_path()
        questions_path = DatabaseInitializer.get_default_questions_seed_path()

        self.assertTrue(schema_path.is_file(), f"Không tìm thấy schema.sql tại {schema_path}")
        self.assertTrue(questions_path.is_file(), f"Không tìm thấy seed_questions.sql tại {questions_path}")

        schema_content = schema_path.read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS knowledge_nodes", schema_content)
        self.assertIn("CREATE TABLE IF NOT EXISTS node_prerequisites", schema_content)
        self.assertIn("CREATE TABLE IF NOT EXISTS quiz_sessions", schema_content)
        self.assertIn("CREATE TABLE IF NOT EXISTS quiz_answers", schema_content)

    # =========================================================================
    # 5. USER SERVICE OFFLINE FILE STORAGE
    # =========================================================================
    def test_user_service_offline_persistence_lifecycle(self):
        """Kiểm thử vòng đời tài khoản offline: Đăng ký -> Lưu file -> Giả lập tắt app khởi động lại -> Đăng nhập"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            storage_file = Path(tmp_dir) / "test_local_users.json"

            # 1. Khởi chạy UserService lần 1 (Chế độ offline không MySQL)
            service1 = UserService(user_repo=None, storage_path=storage_file)

            # Đăng ký tài khoản mới
            user1 = service1.register(
                username="student_offline",
                raw_password="MyStrongPassword@123",
                full_name="Nguyễn Văn Offline",
            )
            self.assertEqual(user1.username, "student_offline")
            self.assertFalse(user1.has_completed_diagnostic)

            # Cập nhật điểm neo & hoàn thành khảo sát
            service1.update_learning_anchors(user1.user_id, target_node_id="N8", focus_node_id="N3")
            service1.mark_diagnostic_completed(user1.user_id)

            # Xác nhận file JSON đã được tạo trên đĩa
            self.assertTrue(storage_file.exists())
            file_data = json.loads(storage_file.read_text(encoding="utf-8"))
            self.assertEqual(len(file_data.get("users", [])), 1)

            # 2. Khởi chạy UserService lần 2 (Giả lập tắt máy / restart ứng dụng Streamlit)
            service2 = UserService(user_repo=None, storage_path=storage_file)

            # Kiểm tra tài khoản tự động được phục hồi từ file
            restored_user = service2.get_user_by_username("student_offline")
            self.assertIsNotNone(restored_user)
            self.assertEqual(restored_user.user_id, user1.user_id)
            self.assertEqual(restored_user.full_name, "Nguyễn Văn Offline")
            self.assertEqual(restored_user.target_node_id, "N8")
            self.assertEqual(restored_user.focus_node_id, "N3")
            self.assertTrue(restored_user.has_completed_diagnostic)

            # Đăng nhập thành công với mật khẩu đúng
            authenticated_user = service2.authenticate("student_offline", "MyStrongPassword@123")
            self.assertEqual(authenticated_user.user_id, user1.user_id)

            # Đăng nhập thất bại với mật khẩu sai -> ném ngoại lệ
            with self.assertRaises(ValidationError):
                service2.authenticate("student_offline", "WrongPassword!")

            # Không cho phép đăng ký trùng username đã lưu
            with self.assertRaises(ValidationError):
                service2.register("student_offline", "NewPass@1234", "Tên khác")

    # =========================================================================
    # 6. READING REPOSITORY & PASSAGE RETRIEVAL
    # =========================================================================
    def test_reading_repository_get_all_passages(self):
        """Kiểm tra ReadingRepository.get_all_passages nạp danh sách bài đọc kèm câu hỏi"""
        repo = ReadingRepository(db_manager=self.mock_db)

        dummy_passages = [
            {
                "passage_id": "reading_01",
                "title": "Follow your nose",
                "topic": "Psychology",
                "level": "IELTS 6.5 - 7.5",
                "passage_text": "Sample text for reading 01",
                "tags": '["#[Reading] Multiple Choice"]',
                "supported_types": '["MATCHING_HEADINGS", "MULTIPLE_CHOICE"]',
                "is_active": 1,
            }
        ]
        dummy_questions = [
            {
                "question_id": "r1_q1",
                "passage_id": "reading_01",
                "question_order": 1,
                "question_type": "MULTIPLE_CHOICE",
                "stem": "What is the main topic?",
                "option_a": "Sight",
                "option_b": "Smell",
                "option_c": "Touch",
                "option_d": "Taste",
                "correct_option": "B",
                "explanation": "Paragraph 1 mentions olfaction.",
            }
        ]

        with patch.object(repo, "execute_query", side_effect=[dummy_passages, dummy_questions]):
            passages = repo.get_all_passages()
            self.assertEqual(len(passages), 1)
            p = passages[0]
            self.assertEqual(p.id, "reading_01")
            self.assertEqual(p.title, "Follow your nose")
            self.assertEqual(p.tags, ["#[Reading] Multiple Choice"])
            self.assertEqual(len(p.questions), 1)
            q = p.questions[0]
            self.assertEqual(q.id, "r1_q1")
            self.assertEqual(q.correct_option, "B")
            self.assertEqual(q.options["B"], "Smell")

    def test_reading_repository_get_passage_by_id(self):
        """Kiểm tra ReadingRepository.get_passage_by_id truy vấn đúng bài đọc cụ thể"""
        repo = ReadingRepository(db_manager=self.mock_db)

        dummy_p_rows = [
            {
                "passage_id": "reading_02",
                "title": "Water Treatment",
                "topic": "Environment",
                "level": "IELTS 7.0",
                "passage_text": "Reed bed system details...",
                "tags": '["#[Reading] True/False"]',
                "supported_types": '["TRUE_FALSE_NOT_GIVEN"]',
                "is_active": 1,
            }
        ]
        dummy_q_rows = [
            {
                "question_id": "r2_q1",
                "passage_id": "reading_02",
                "question_order": 1,
                "question_type": "TRUE_FALSE_NOT_GIVEN",
                "stem": "Reed beds require chemicals.",
                "option_a": "TRUE",
                "option_b": "FALSE",
                "option_c": "NOT GIVEN",
                "option_d": None,
                "correct_option": "B",
                "explanation": "No chemicals needed.",
            }
        ]

        with patch.object(repo, "execute_query", side_effect=[dummy_p_rows, dummy_q_rows]):
            passage = repo.get_passage_by_id("reading_02")
            self.assertIsNotNone(passage)
            self.assertEqual(passage.id, "reading_02")
            self.assertEqual(passage.tags, ["#[Reading] True/False"])
            self.assertEqual(len(passage.questions), 1)
            self.assertEqual(passage.questions[0].correct_option, "B")
            self.assertNotIn("D", passage.questions[0].options)

    def test_reading_repository_fill_in_the_blank_and_options_json(self):
        """Kiểm tra ReadingRepository đọc đúng câu hỏi điền từ và options_json mở rộng"""
        repo = ReadingRepository(db_manager=self.mock_db)
        dummy_passages = [
            {
                "passage_id": "cam21_r01_p1",
                "test_id": "cam21_reading_test_01",
                "test_title": "Cambridge 21 Test 1",
                "passage_number": 1,
                "title": "Urban Architecture",
                "topic": "Architecture",
                "level": "IELTS Academic",
                "passage_text": "Sample text",
                "tags": '["#[Reading] Summary Completion"]',
                "supported_types": '["SUMMARY_COMPLETION"]',
                "is_active": 1,
            }
        ]
        dummy_questions = [
            {
                "question_id": "cam21_r01_q08",
                "passage_id": "cam21_r01_p1",
                "question_order": 8,
                "question_type": "SUMMARY_COMPLETION",
                "stem": "Manufacturing of [8] ...",
                "option_a": "",
                "option_b": "",
                "option_c": "",
                "option_d": None,
                "options_json": "{}",
                "correct_option": "cast iron",
                "explanation": "Paragraph A states cast iron.",
            }
        ]
        with patch.object(repo, "execute_query", side_effect=[dummy_passages, dummy_questions]):
            passages = repo.get_all_passages()
            self.assertEqual(len(passages), 1)
            p = passages[0]
            self.assertEqual(p.test_id, "cam21_reading_test_01")
            self.assertEqual(p.test_title, "Cambridge 21 Test 1")
            self.assertEqual(len(p.questions), 1)
            q = p.questions[0]
            self.assertEqual(q.correct_option, "cast iron")
            self.assertEqual(q.type, "SUMMARY_COMPLETION")

    def test_reading_repository_add_passage_transaction(self):
        """Kiểm tra thêm mới bài đọc và câu hỏi trong một Transaction an toàn"""
        repo = ReadingRepository(db_manager=self.mock_db)

        q1 = ReadingQuestion(
            id="test_q1",
            type="MULTIPLE_CHOICE",
            stem="Test question stem",
            options={"A": "Alpha", "B": "Beta", "C": "Gamma", "D": "Delta"},
            correct_option="A",
            explanation="Explanation test",
        )
        passage = ReadingPassage(
            id="test_p1",
            title="Test Passage Title",
            topic="General Science",
            level="IELTS 6.5",
            passage="Test passage body paragraph...",
            tags=["#[Reading] Multiple Choice"],
            questions=[q1],
            supported_types=["MULTIPLE_CHOICE"],
        )

        with patch.object(repo, "execute_write", return_value=1) as mock_write:
            result = repo.add_passage(passage)
            self.assertTrue(result)
            self.mock_conn.commit.assert_called_once()
            # 1 lần ghi passage + 1 lần ghi question = 2 lần execute_write
            self.assertEqual(mock_write.call_count, 2)

    # =========================================================================
    # 7. LISTENING REPOSITORY (IELTS LISTENING)
    # =========================================================================
    def test_listening_repository_get_all_exams(self):
        """Kiểm tra ListeningRepository.get_all_exams nạp đầy đủ danh sách đề thi kèm sections và câu hỏi"""
        repo = ListeningRepository(db_manager=self.mock_db)

        dummy_exams = [
            {
                "id": "listening_ielts_01",
                "title": "Practice Test 1",
                "category": "IELTS Academic",
                "time_limit_minutes": 30,
            }
        ]
        dummy_sections = [
            {
                "section_id": "lis_01_rec_01",
                "exam_id": "listening_ielts_01",
                "section_order": 1,
                "title": "Recording 1",
                "audio_url": "data/audio/rec1.mp3",
                "audioscript_text": "Audioscript text...",
                "question_count": 10,
                "tags": '["#[Listening] Note/Form Completion"]',
            }
        ]
        dummy_questions = [
            {
                "id": "lis_01_q01",
                "section_id": "lis_01_rec_01",
                "section_order": 1,
                "question_order": 1,
                "type": "FORM_COMPLETION",
                "stem": "First name: ...",
                "options": "{}",
                "correct_answers": '["Jenny", "jenny"]',
                "explanation": "At 00:18, she spells Jenny.",
                "timestamp": "00:18",
                "word_limit": 1,
            }
        ]

        with patch.object(repo, "execute_query", side_effect=[dummy_exams, dummy_sections, dummy_questions]):
            exams = repo.get_all_exams()
            self.assertEqual(len(exams), 1)
            e = exams[0]
            self.assertEqual(e.id, "listening_ielts_01")
            self.assertEqual(e.title, "Practice Test 1")
            self.assertEqual(len(e.sections), 1)
            sec = e.sections[0]
            self.assertEqual(sec.section_id, "lis_01_rec_01")
            self.assertEqual(sec.tags, ["#[Listening] Note/Form Completion"])
            self.assertEqual(len(sec.questions), 1)
            q = sec.questions[0]
            self.assertEqual(q.id, "lis_01_q01")
            self.assertEqual(q.correct_answers, ["Jenny", "jenny"])
            self.assertEqual(q.timestamp, "00:18")

    def test_listening_repository_get_exam_by_id(self):
        """Kiểm tra ListeningRepository.get_exam_by_id truy vấn đúng đề thi chi tiết"""
        repo = ListeningRepository(db_manager=self.mock_db)

        dummy_exam_rows = [
            {
                "id": "listening_ielts_01",
                "title": "Practice Test 1",
                "category": "IELTS Academic",
                "time_limit_minutes": 30,
            }
        ]
        dummy_section_rows = [
            {
                "section_id": "lis_01_rec_01",
                "exam_id": "listening_ielts_01",
                "section_order": 1,
                "title": "Recording 1",
                "audio_url": "data/audio/rec1.mp3",
                "audioscript_text": "Audioscript text...",
                "question_count": 10,
                "tags": '["#[Listening] Table Completion"]',
            }
        ]
        dummy_question_rows = [
            {
                "id": "lis_01_q02",
                "section_id": "lis_01_rec_01",
                "section_order": 1,
                "question_order": 2,
                "type": "FORM_COMPLETION",
                "stem": "Date: ...",
                "options": "{}",
                "correct_answers": '["15th", "15"]',
                "explanation": "Self correction at 00:30.",
                "timestamp": "00:30",
                "word_limit": 1,
            }
        ]

        with patch.object(repo, "execute_query", side_effect=[dummy_exam_rows, dummy_section_rows, dummy_question_rows]):
            exam = repo.get_exam_by_id("listening_ielts_01")
            self.assertIsNotNone(exam)
            self.assertEqual(exam.id, "listening_ielts_01")
            self.assertEqual(len(exam.sections), 1)
            self.assertEqual(exam.sections[0].questions[0].id, "lis_01_q02")
            self.assertIn("15th", exam.sections[0].questions[0].correct_answers)

    def test_listening_repository_add_exam_transaction(self):
        """Kiểm tra thêm mới hoặc cập nhật đề thi, sections và câu hỏi trong một Transaction"""
        repo = ListeningRepository(db_manager=self.mock_db)

        q1 = ListeningQuestion(
            id="test_q1",
            section_order=1,
            type="FORM_COMPLETION",
            stem="Test Question Stem",
            options={},
            correct_answers=["answer1"],
            explanation="Explanation",
            timestamp="00:10",
            word_limit=1,
        )
        sec1 = ListeningSection(
            section_id="test_sec1",
            section_order=1,
            title="Test Section 1",
            audio_url="test.mp3",
            audioscript_text="Speaker...",
            question_count=1,
            tags=["#[Listening] Note/Form Completion"],
            questions=[q1],
        )
        exam = ListeningExam(
            id="test_exam1",
            title="Test Exam",
            category="IELTS Academic",
            time_limit_minutes=30,
            sections=[sec1],
        )

        with patch.object(repo, "execute_write", return_value=1) as mock_write:
            result = repo.add_exam(exam)
            self.assertTrue(result)
            self.mock_conn.commit.assert_called_once()
            # 1 lần ghi exam + 1 lần ghi section + 1 lần ghi question = 3 lần execute_write
            self.assertEqual(mock_write.call_count, 3)

    def test_listening_repository_save_attempt(self):
        """Kiểm tra lưu kết quả thi nghe listening_attempts"""
        repo = ListeningRepository(db_manager=self.mock_db)
        attempt_data = {
            "id": "attempt_001",
            "user_id": 10,
            "exam_id": "listening_ielts_01",
            "total_questions": 40,
            "correct_count": 32,
            "score_10": 8.0,
            "band_score": 7.5,
            "time_taken_seconds": 1650,
            "user_answers": {"lis_01_q01": "Jenny"},
        }

        with patch.object(repo, "execute_write", return_value=1) as mock_write:
            res = repo.save_attempt(attempt_data)
            self.assertTrue(res)
            mock_write.assert_called_once()
            args, _ = mock_write.call_args
            sql, params = args[0], args[1]
            self.assertIn("INSERT INTO listening_attempts", sql)
            self.assertEqual(sql.count("%s"), len(params))
            self.assertEqual(len(params), 9)
            self.assertEqual(params[0], "attempt_001")
            self.assertEqual(params[1], 10)
            self.assertEqual(params[6], 7.5)

    def test_database_initializer_listening_seed(self):
        """Kiểm tra DatabaseInitializer nhận diện seed_listening.sql và tự seed khi bảng listening_exams rỗng"""
        listening_seed = DatabaseInitializer.get_default_listening_seed_path()
        self.assertTrue(listening_seed.is_file(), f"Không tìm thấy seed_listening.sql tại {listening_seed}")

        with (
            patch.object(DatabaseInitializer, "is_database_initialized", return_value=True),
            patch.object(DatabaseInitializer, "has_questions_data", return_value=True),
            patch.object(DatabaseInitializer, "has_reading_data", return_value=True),
            patch.object(DatabaseInitializer, "has_listening_data", return_value=False),
            patch.object(DatabaseInitializer, "run_schema_script", return_value=True) as mock_run_script,
        ):
            ok = DatabaseInitializer.ensure_schema_and_seed(db_manager=self.mock_db)
            self.assertTrue(ok)
            mock_run_script.assert_called_once()
            _, kwargs = mock_run_script.call_args
            self.assertEqual(kwargs.get("schema_path"), listening_seed)

    def test_reading_repository_infers_passage_number(self):
        """Kiểm tra ReadingRepository suy luận đúng passage_number từ tiêu đề hoặc passage_id"""
        repo = ReadingRepository(db_manager=self.mock_db)
        p1 = repo._map_to_passage_entity(
            {"passage_id": "r_custom_1", "title": "Passage 2: The Nature of Yawning", "passage_text": "Body"}
        )
        p3 = repo._map_to_passage_entity(
            {"passage_id": "reading_03", "title": "History of Telegraph", "passage_text": "Body"}
        )
        self.assertEqual(p1.passage_number, 2)
        self.assertEqual(p3.passage_number, 3)

    # =========================================================================
    # 8. REGRESSION TESTS CHO CÁC LỖI ĐÃ SỬA (CRITICAL / HIGH / MEDIUM)
    # =========================================================================
    def test_reading_repository_fill_blank_empty_options_and_matching_a_to_f(self):
        """Đảm bảo câu điền từ Cam21 trả về options={} (không sinh radio rỗng) và câu A-F giữ đủ 6 options"""
        repo = ReadingRepository(db_manager=self.mock_db)

        fill_q = repo._map_to_question_entity(
            {
                "question_id": "cam21_r01_q08",
                "question_type": "SUMMARY_COMPLETION",
                "stem": "Mass manufacturing of [8] ...",
                "option_a": "",
                "option_b": "",
                "option_c": "",
                "option_d": None,
                "options_json": "{}",
                "correct_option": "cast iron",
                "explanation": "Paragraph A",
            }
        )
        self.assertEqual(fill_q.options, {})
        self.assertEqual(fill_q.correct_option, "cast iron")

        heading_q = repo._map_to_question_entity(
            {
                "question_id": "cam21_r01_q14",
                "question_type": "MATCHING_HEADINGS",
                "stem": "Choose heading for Section A",
                "option_a": "i",
                "option_b": "ii",
                "option_c": "iii",
                "option_d": "iv",
                "options_json": '{"A": "i", "B": "ii", "C": "iii", "D": "iv", "E": "v", "F": "vi"}',
                "correct_option": "A",
                "explanation": "Section A",
            }
        )
        self.assertEqual(len(heading_q.options), 6)
        self.assertEqual(heading_q.options["F"], "vi")

    def test_reading_question_from_dict_parses_options_json_string(self):
        """Kiểm tra ReadingQuestion.from_dict parse được chuỗi JSON ở options_json"""
        q = ReadingQuestion.from_dict(
            {
                "id": "q_json_str",
                "type": "MATCHING_HEADINGS",
                "stem": "Heading?",
                "options_json": '{"A": "i", "B": "ii", "E": "v"}',
                "correct_option": "E",
                "explanation": "Exp",
            }
        )
        self.assertEqual(q.options, {"A": "i", "B": "ii", "E": "v"})

    def test_database_initializer_split_sql_with_semicolons_in_strings(self):
        """Kiểm tra _split_sql_statements không cắt gãy câu lệnh khi văn bản có dấu ;"""
        sql_text = """
        -- Comment có dấu ; cần bỏ qua
        USE english_tutor_ai;
        INSERT INTO reading_passages (passage_id, passage_text) VALUES
        ('p1', 'Paragraph A; line end;\nNext line with \\'quote\\' and ;');
        /* Block comment ; */
        SELECT 1;
        """
        stmts = DatabaseInitializer._split_sql_statements(sql_text)
        self.assertEqual(len(stmts), 3)
        self.assertTrue(stmts[0].startswith("USE english_tutor_ai"))
        self.assertIn("Paragraph A; line end;", stmts[1])
        self.assertEqual(stmts[2], "SELECT 1")

    def test_schema_sql_contains_all_ai_enums_and_reading_attempts(self):
        """Kiểm tra schema.sql đồng bộ đủ 5 giá trị AIInteractionType và bảng reading_attempts"""
        schema_content = DatabaseInitializer.get_default_schema_path().read_text(encoding="utf-8")
        for enum_val in ("EXPLAIN_ERROR", "GENERATE_QUIZ", "CHATBOT_QUERY", "CHAT_TUTOR", "SPEAKING_COACH"):
            self.assertIn(enum_val, schema_content)
        self.assertIn("CREATE TABLE IF NOT EXISTS reading_attempts", schema_content)

    def test_ai_log_repository_save_alias(self):
        """Kiểm tra AILogRepository.save hoạt động như alias của log_interaction"""
        from models.enums import AIInteractionType, ValidationStatus
        from models.quiz_models import AIInteractionLog

        repo = AILogRepository(db_manager=self.mock_db)
        entry = AIInteractionLog(
            log_code="SPK-20261126-ABCDEF",
            user_id=1,
            interaction_type=AIInteractionType.SPEAKING_COACH,
            model_name="gemini-2.5-flash",
            prompt_text="Read aloud",
            raw_response="{}",
            validation_status=ValidationStatus.SUCCESS,
            latency_ms=100,
        )
        with patch.object(repo, "execute_write", return_value=42) as mock_write:
            new_id = repo.save(entry)
            self.assertEqual(new_id, 42)
            mock_write.assert_called_once()

    def test_tier1_nodes_stay_unlocked_and_persisted_on_diagnostic_failure(self):
        """Kiểm tra nút Tier 1 (N1..N3) không bị khóa trong DB dù học sinh sai hết ở Diagnostic"""
        from services.diagnostic_service import DiagnosticService
        from services.progress_service import ProgressService
        from models.progress import UserProgress

        mock_prog_repo = MagicMock()
        diag_service = DiagnosticService(progress_repo=mock_prog_repo)
        session = diag_service.create_diagnostic_session(user_id=5, per_node_limit=2)
        for idx, q in enumerate(session.questions, start=1):
            q.question_id = idx

        # Chọn sai tất cả các câu
        wrong_answers = {
            q.question_id: ("A" if q.correct_option != "A" else "B")
            for q in session.questions
        }
        diag_service.set_initial_weakness(user_id=5, session=session, submitted_answers=wrong_answers)
        mock_prog_repo.bulk_upsert_progress.assert_called_once()
        saved_entities = mock_prog_repo.bulk_upsert_progress.call_args[0][0]
        by_node = {p.node_id: p for p in saved_entities}
        self.assertTrue(by_node["N1"].is_unlocked)
        self.assertTrue(by_node["N2"].is_unlocked)
        self.assertTrue(by_node["N3"].is_unlocked)
        self.assertFalse(by_node["N4"].is_unlocked)

        # Kiểm tra ProgressService.evaluate_and_unlock_nodes cũng persist nút Tier 1 đang bị khóa nhầm
        mock_prog_repo.reset_mock()
        mock_prog_repo.get_by_user.return_value = [
            UserProgress(user_id=5, node_id="N1", weakness_score=10.0, is_unlocked=False),
            UserProgress(user_id=5, node_id="N2", weakness_score=10.0, is_unlocked=True),
            UserProgress(user_id=5, node_id="N3", weakness_score=10.0, is_unlocked=True),
        ]
        prog_svc = ProgressService(progress_repo=mock_prog_repo)
        unlocked = prog_svc.evaluate_and_unlock_nodes(user_id=5)
        self.assertIn("N1", unlocked)
        mock_prog_repo.upsert_progress.assert_called()
        persisted_n1 = mock_prog_repo.upsert_progress.call_args[0][0]
        self.assertEqual(persisted_n1.node_id, "N1")
        self.assertTrue(persisted_n1.is_unlocked)

    def test_quiz_session_save_submission_accepts_legacy_and_standard_keys(self):
        """Kiểm tra save_submission đọc đúng cả user_answer/explanation và selected_option/ai_explanation"""
        repo = QuizSessionRepository(db_manager=self.mock_db)
        with patch.object(repo, "execute_write", return_value=1) as mock_write:
            answers = [
                {"question_id": 101, "user_answer": "a", "is_correct": True, "explanation": "Legacy exp"},
                {"question_id": 102, "selected_option": "", "is_correct": False, "ai_explanation": "New exp"},
            ]
            repo.save_submission(session_id=1, score=50.0, correct_count=1, answers=answers)
            first_ans_params = mock_write.call_args_list[1][0][1]
            second_ans_params = mock_write.call_args_list[2][0][1]
            self.assertEqual(first_ans_params[3], "A")
            self.assertEqual(first_ans_params[5], "Legacy exp")
            self.assertIsNone(second_ans_params[3])
            self.assertEqual(second_ans_params[5], "New exp")

    def test_question_repository_bulk_insert_atomic_and_assigns_ids(self):
        """Kiểm tra bulk_insert_questions chạy trong 1 transaction và gán lại question_id"""
        from models.quiz_models import Question
        from repositories.question_repository import QuestionRepository

        repo = QuestionRepository(db_manager=self.mock_db)
        qs = [
            Question("N1", "Q1?", {"A": "1", "B": "2", "C": "3", "D": "4"}, "A", "Exp1"),
            Question("N1", "Q2?", {"A": "1", "B": "2", "C": "3", "D": "4"}, "B", "Exp2"),
        ]
        with patch.object(repo, "execute_write", side_effect=[501, 502]) as mock_write:
            ok = repo.bulk_insert_questions(qs)
            self.assertTrue(ok)
            self.mock_conn.commit.assert_called_once()
            self.assertEqual(mock_write.call_count, 2)
            self.assertEqual(qs[0].question_id, 501)
            self.assertEqual(qs[1].question_id, 502)

    def test_listening_provider_search_fallback_and_switch_provider(self):
        """Kiểm tra DatabaseListeningProvider.search_exams fallback sang JSON khi DB rỗng và switch_provider đồng bộ _repository"""
        from services.listening_provider import DatabaseListeningProvider, InMemoryListeningProvider
        from services.listening_service import ListeningService

        empty_repo = MagicMock()
        empty_repo.search_exams.return_value = []
        empty_repo.get_all_exams.return_value = []

        svc = ListeningService(repository=empty_repo)
        found = svc.search_exams("Cambridge")
        self.assertGreaterEqual(len(found), 1)

        new_repo = MagicMock()
        new_provider = DatabaseListeningProvider(repository=new_repo)
        svc.switch_provider(new_provider)
        self.assertIs(svc._get_repository(), new_repo)

        mem_provider = InMemoryListeningProvider([])
        svc.switch_provider(mem_provider)
        self.assertIsNone(svc._get_repository())

    def test_navigation_service_saves_real_snapshot_and_skips_duplicate_path(self):
        """Kiểm tra NavigationService lưu snapshot_weakness thực tế và không ghi trùng active path"""
        from models.learning_path import LearningPath
        from services.navigation_service import NavigationService
        from services.progress_service import ProgressService

        prog_svc = ProgressService()
        prog_svc.initialize_default_progress(user_id=9)
        prog_svc.update_weakness_score(user_id=9, node_id="N1", new_score=7.25)

        mock_path_repo = MagicMock()
        mock_path_repo.get_active_path.return_value = None
        nav_svc = NavigationService(progress_service=prog_svc, path_repo=mock_path_repo)

        res = nav_svc.route_decision(user_id=9, target_node_id="N8")
        mock_path_repo.save_learning_path.assert_called_once()
        saved_path: LearningPath = mock_path_repo.save_learning_path.call_args[0][0]
        snap_by_node = {s.node_id: s.snapshot_weakness for s in saved_path.steps}
        self.assertEqual(snap_by_node.get("N1"), 7.25)

        # Gọi lại với active path giống hệt -> không được ghi trùng
        mock_path_repo.save_learning_path.reset_mock()
        mock_path_repo.get_active_path.return_value = LearningPath(
            user_id=9,
            target_node_id="N8",
            focus_node_id=res.focus_node_id,
            ordered_node_ids=res.ordered_node_ids,
            is_target_unlocked=res.is_target_unlocked,
        )
        nav_svc.route_decision(user_id=9, target_node_id="N8")
        mock_path_repo.save_learning_path.assert_not_called()

    def test_knowledge_graph_from_repository_and_fallback(self):
        """Kiểm tra KnowledgeGraph.from_repository đọc từ DB và fallback an toàn khi DB lỗi"""
        from models.graph_models import KnowledgeGraph

        mock_kg_repo = MagicMock()
        mock_kg_repo.get_all_nodes.return_value = [
            {"node_id": "N1", "node_name": "Node 1", "level_tier": 1, "description": "D1", "pass_threshold": 3.5},
            {"node_id": "N2", "node_name": "Node 2", "level_tier": 2, "description": "D2", "pass_threshold": 3.5},
        ]
        mock_kg_repo.get_all_prerequisite_edges.return_value = [
            {"node_id": "N2", "prereq_node_id": "N1"},
        ]
        g = KnowledgeGraph.from_repository(mock_kg_repo)
        self.assertEqual(set(g.get_all_nodes().keys()), {"N1", "N2"})
        self.assertEqual(g.get_prerequisites("N2"), ["N1"])

        # Fallback về đồ thị 8 nút mặc định khi DB lỗi
        broken_repo = MagicMock()
        broken_repo.get_all_nodes.side_effect = RuntimeError("DB down")
        g_fb = KnowledgeGraph.from_repository(broken_repo)
        self.assertEqual(len(g_fb.get_all_nodes()), 8)

    def test_reading_explain_fill_blank_normalization_and_attempts_persistence(self):
        """Kiểm tra ReadingService.explain_question_with_ai chuẩn hóa điền từ và lưu/đọc reading_attempts"""
        from ai.adapters import MockLLMAdapter
        from controllers.reading_controller import ReadingController
        from models.dto import ChatResponseDTO
        from services.reading_service import ReadingService

        mock_repo = MagicMock()
        mock_repo.get_all_passages.return_value = []
        mock_repo.save_attempt.return_value = True
        mock_repo.get_user_attempts.return_value = [{"id": "r_attempt_1", "band_score": 8.5}]

        adapter = MockLLMAdapter(latency_ms=0)
        svc = ReadingService(reading_repo=mock_repo, llm_adapter=adapter)
        cam21 = svc.get_test_by_id("cam21_reading_test_01")
        self.assertIsNotNone(cam21)
        p1 = cam21.passages[0]

        with patch.object(
            adapter,
            "call_api_chat",
            return_value=ChatResponseDTO(answer="### 🔍 Phân tích Lời giải:\nChuẩn rồi.", success=True),
        ):
            expl = svc.explain_question_with_ai(
                passage=p1,
                question_id="cam21_r01_q08",
                user_answer="  CAST   IRON ",
            )
            self.assertTrue(expl.is_correct)

        ctrl = ReadingController(reading_service=svc)
        grade_res = ctrl.grade_full_test(
            test=cam21,
            user_answers={"cam21_r01_q08": "cast iron"},
            time_taken_seconds=600,
            user_id=7,
        )
        self.assertTrue(grade_res.success)
        mock_repo.save_attempt.assert_called_once()
        saved_payload = mock_repo.save_attempt.call_args[0][0]
        self.assertEqual(saved_payload["user_id"], 7)
        self.assertEqual(saved_payload["test_id"], "cam21_reading_test_01")

        hist = ctrl.get_user_attempts(7)
        self.assertTrue(hist.success)
        self.assertEqual(len(hist.data), 1)
        self.assertFalse(ctrl.get_user_attempts(0).success)


if __name__ == "__main__":
    unittest.main()

