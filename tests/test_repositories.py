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
from repositories.ai_log_repository import AILogRepository
from repositories.knowledge_node_repository import KnowledgeGraphRepository, KnowledgeNodeRepository
from repositories.prerequisite_repository import PrerequisiteRepository
from repositories.quiz_session_repository import QuizSessionRepository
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


if __name__ == "__main__":
    unittest.main()
