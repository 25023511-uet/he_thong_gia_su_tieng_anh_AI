"""
Listening Bank Provider Module (Module Listening)
Cung cấp kiến trúc lưu trữ và truy xuất đề thi nghe linh hoạt (Pluggable Provider Pattern):
1. ListeningBankProvider (Interface / Abstract Base Class): Định nghĩa chuẩn hợp đồng chung cho kho đề.
2. JsonFileListeningProvider: Đọc và ghi đề thi từ file JSON (dùng trong giai đoạn hiện tại).
3. DatabaseListeningProvider: Lớp cổng kết nối sẵn sàng tích hợp với cơ sở dữ liệu (MySQL / PostgreSQL / SQLite)
   khi đội ngũ Database hoàn thiện schema và ORM.
4. InMemoryListeningProvider: Lưu trữ trong bộ nhớ tạm (dùng cho Unit Test / Staging).

Thiết kế này giúp `ListeningService` hoàn toàn tách biệt khỏi tầng lưu trữ (Decoupled),
khi chuyển đổi từ file JSON sang Database chỉ cần truyền `DatabaseListeningProvider` vào
mà không cần sửa bất kỳ dòng mã nào trong `ListeningService`.
"""

from __future__ import annotations

import json
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from models.listening_models import ListeningExam, ListeningQuestion, ListeningSection

logger = logging.getLogger("PrepAI.ListeningProvider")


class ListeningBankProvider(ABC):
    """
    Chuẩn hợp đồng (Interface) cho kho lưu trữ đề thi Listening.
    Mọi nguồn dữ liệu (File JSON, MySQL, MongoDB, Redis, API bên thứ 3)
    đều phải triển khai các phương thức này.
    """

    @abstractmethod
    def get_all_exams(self) -> List[ListeningExam]:
        """Lấy danh sách tất cả đề thi nghe có trong kho."""
        pass

    @abstractmethod
    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        """Lấy thông tin chi tiết một đề thi theo mã ID."""
        pass

    @abstractmethod
    def save_exam(self, exam: ListeningExam) -> bool:
        """Lưu hoặc cập nhật thông tin một đề thi vào kho."""
        pass

    @abstractmethod
    def delete_exam(self, exam_id: str) -> bool:
        """Xóa một đề thi khỏi kho theo mã ID."""
        pass

    @abstractmethod
    def search_exams(self, keyword: str) -> List[ListeningExam]:
        """Tìm kiếm đề thi theo từ khóa (tiêu đề, chủ đề, mã ID)."""
        pass


class JsonFileListeningProvider(ListeningBankProvider):
    """
    Triển khai kho đề thi Listening bằng file JSON tĩnh trên ổ đĩa.
    Được sử dụng làm giải pháp mặc định trước khi có hệ thống cơ sở dữ liệu hoàn chỉnh.
    """

    def __init__(self, file_path: Optional[str] = None):
        if file_path:
            self._file_path = file_path
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self._file_path = os.path.join(base_dir, "data", "listening_bank.json")

        self._cache: Dict[str, ListeningExam] = {}
        self.reload()

    @property
    def file_path(self) -> str:
        return self._file_path

    def reload(self) -> None:
        """Nạp lại toàn bộ dữ liệu từ file JSON vào bộ nhớ đệm (cache)."""
        self._cache.clear()
        if not os.path.exists(self._file_path):
            logger.warning(f"File ngân hàng đề nghe không tồn tại: {self._file_path}")
            return

        try:
            with open(self._file_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if isinstance(raw_data, list):
                    for item in raw_data:
                        exam = ListeningExam.from_dict(item)
                        self._cache[exam.id] = exam
                elif isinstance(raw_data, dict):
                    # Trường hợp file json bọc trong dict {"exams": [...]}
                    exams_list = raw_data.get("exams", [])
                    for item in exams_list:
                        exam = ListeningExam.from_dict(item)
                        self._cache[exam.id] = exam

            logger.info(f"JsonFileListeningProvider: Đã nạp {len(self._cache)} đề thi nghe từ {self._file_path}")
        except Exception as exc:
            logger.error(f"Lỗi khi nạp dữ liệu từ file {self._file_path}: {exc}")

    def get_all_exams(self) -> List[ListeningExam]:
        return list(self._cache.values())

    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        return self._cache.get(exam_id)

    def save_exam(self, exam: ListeningExam) -> bool:
        """Lưu hoặc cập nhật đề thi vào cache và ghi trở lại file JSON."""
        self._cache[exam.id] = exam
        try:
            os.makedirs(os.path.dirname(self._file_path), exist_ok=True)
            exams_data = [e.to_dict() for e in self._cache.values()]
            with open(self._file_path, "w", encoding="utf-8") as f:
                json.dump(exams_data, f, ensure_ascii=False, indent=2)
            logger.info(f"Đã lưu thành công đề thi '{exam.id}' vào {self._file_path}")
            return True
        except Exception as exc:
            logger.error(f"Lỗi khi ghi đề thi vào file {self._file_path}: {exc}")
            return False

    def delete_exam(self, exam_id: str) -> bool:
        if exam_id not in self._cache:
            return False
        del self._cache[exam_id]
        try:
            exams_data = [e.to_dict() for e in self._cache.values()]
            with open(self._file_path, "w", encoding="utf-8") as f:
                json.dump(exams_data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as exc:
            logger.error(f"Lỗi khi xóa đề thi khỏi file {self._file_path}: {exc}")
            return False

    def search_exams(self, keyword: str) -> List[ListeningExam]:
        kw = keyword.lower().strip()
        if not kw:
            return self.get_all_exams()
        return [
            exam for exam in self._cache.values()
            if kw in exam.id.lower() or kw in exam.title.lower() or kw in exam.category.lower()
        ]


class DatabaseListeningProvider(ListeningBankProvider):
    """
    Lớp kết nối cơ sở dữ liệu (Database Provider).
    Tích hợp trực tiếp với ListeningRepository để truy xuất đề thi nghe IELTS từ MySQL.
    Hỗ trợ cơ chế Graceful Fallback (tự động chuyển về JsonFileListeningProvider nếu database rỗng hoặc chưa sẵn sàng).

    Cách sử dụng khi có Database:
        db_provider = DatabaseListeningProvider(repository=my_listening_repo)
        listening_service = ListeningService(provider=db_provider)
    """

    def __init__(
        self,
        db_connection: Any = None,
        db_session: Any = None,
        repository: Any = None,
        fallback_provider: Optional[ListeningBankProvider] = None,
    ):
        self.db_connection = db_connection
        self.db_session = db_session
        self.repository = repository
        self.fallback_provider = fallback_provider
        self._is_ready = bool(db_connection or db_session or repository)

    def is_connected(self) -> bool:
        return self._is_ready

    def get_all_exams(self) -> List[ListeningExam]:
        if not self._is_ready:
            if self.fallback_provider:
                return self.fallback_provider.get_all_exams()
            raise NotImplementedError(
                "DatabaseListeningProvider: Cơ sở dữ liệu đề thi chưa được kết nối! "
                "Vui lòng cung cấp `db_connection` hoặc sử dụng `JsonFileListeningProvider`."
            )
        try:
            if hasattr(self.repository, "get_all_exams"):
                exams = self.repository.get_all_exams()
            elif hasattr(self.repository, "find_all_listening_exams"):
                exams = self.repository.find_all_listening_exams()
            else:
                exams = []

            if not exams and self.fallback_provider:
                logger.warning("Database chưa có đề thi Listening, tự động fallback sang JSON.")
                return self.fallback_provider.get_all_exams()
            return exams
        except Exception as e:
            logger.error(f"Lỗi khi truy vấn get_all_exams từ Database: {e}")
            if self.fallback_provider:
                return self.fallback_provider.get_all_exams()
            raise

    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        if not self._is_ready:
            if self.fallback_provider:
                return self.fallback_provider.get_exam_by_id(exam_id)
            raise NotImplementedError(
                f"DatabaseListeningProvider: Chưa thể truy vấn đề '{exam_id}' do database chưa sẵn sàng."
            )
        try:
            if hasattr(self.repository, "get_exam_by_id"):
                exam = self.repository.get_exam_by_id(exam_id)
            elif hasattr(self.repository, "find_exam_by_id"):
                exam = self.repository.find_exam_by_id(exam_id)
            else:
                exam = None

            if not exam and self.fallback_provider:
                return self.fallback_provider.get_exam_by_id(exam_id)
            return exam
        except Exception as e:
            logger.error(f"Lỗi khi truy vấn get_exam_by_id '{exam_id}' từ Database: {e}")
            if self.fallback_provider:
                return self.fallback_provider.get_exam_by_id(exam_id)
            raise

    def save_exam(self, exam: ListeningExam) -> bool:
        if not self._is_ready:
            if self.fallback_provider:
                return self.fallback_provider.save_exam(exam)
            raise NotImplementedError("DatabaseListeningProvider: Chưa cấu hình kết nối database để lưu đề thi.")
        try:
            if hasattr(self.repository, "add_exam"):
                return self.repository.add_exam(exam)
            elif hasattr(self.repository, "save_exam"):
                return self.repository.save_exam(exam)
            return False
        except Exception as e:
            logger.error(f"Lỗi khi lưu đề thi Listening vào Database: {e}")
            if self.fallback_provider:
                return self.fallback_provider.save_exam(exam)
            raise

    def delete_exam(self, exam_id: str) -> bool:
        if not self._is_ready:
            if self.fallback_provider:
                return self.fallback_provider.delete_exam(exam_id)
            raise NotImplementedError("DatabaseListeningProvider: Chưa cấu hình kết nối database để xóa đề thi.")
        try:
            if hasattr(self.repository, "delete_exam"):
                return self.repository.delete_exam(exam_id)
            return False
        except Exception as e:
            logger.error(f"Lỗi khi xóa đề thi Listening khỏi Database: {e}")
            if self.fallback_provider:
                return self.fallback_provider.delete_exam(exam_id)
            raise

    def search_exams(self, keyword: str) -> List[ListeningExam]:
        if not self._is_ready:
            if self.fallback_provider:
                return self.fallback_provider.search_exams(keyword)
            raise NotImplementedError("DatabaseListeningProvider: Chưa cấu hình kết nối database để tìm kiếm.")
        try:
            if hasattr(self.repository, "search_exams"):
                results = self.repository.search_exams(keyword)
                if results:
                    return results
                if self.fallback_provider:
                    db_has_data = False
                    if hasattr(self.repository, "get_all_exams"):
                        db_has_data = bool(self.repository.get_all_exams())
                    elif hasattr(self.repository, "find_all_listening_exams"):
                        db_has_data = bool(self.repository.find_all_listening_exams())
                    if not db_has_data:
                        return self.fallback_provider.search_exams(keyword)
                return results
            if self.fallback_provider:
                return self.fallback_provider.search_exams(keyword)
            return []
        except Exception as e:
            logger.error(f"Lỗi khi tìm kiếm đề thi từ Database: {e}")
            if self.fallback_provider:
                return self.fallback_provider.search_exams(keyword)
            raise


class InMemoryListeningProvider(ListeningBankProvider):
    """
    Kho đề thi lưu trong bộ nhớ RAM.
    Rất thuận tiện cho Unit Testing, mocking và thử nghiệm nhanh.
    """

    def __init__(self, exams: Optional[List[ListeningExam]] = None):
        self._exams: Dict[str, ListeningExam] = {}
        if exams:
            for e in exams:
                self._exams[e.id] = e

    def get_all_exams(self) -> List[ListeningExam]:
        return list(self._exams.values())

    def get_exam_by_id(self, exam_id: str) -> Optional[ListeningExam]:
        return self._exams.get(exam_id)

    def save_exam(self, exam: ListeningExam) -> bool:
        self._exams[exam.id] = exam
        return True

    def delete_exam(self, exam_id: str) -> bool:
        if exam_id in self._exams:
            del self._exams[exam_id]
            return True
        return False

    def search_exams(self, keyword: str) -> List[ListeningExam]:
        kw = keyword.lower().strip()
        if not kw:
            return self.get_all_exams()
        return [
            exam for exam in self._exams.values()
            if kw in exam.id.lower() or kw in exam.title.lower() or kw in exam.category.lower()
        ]


def create_listening_provider(
    provider_type: str = "json",
    file_path: Optional[str] = None,
    db_connection: Any = None,
    db_session: Any = None,
    repository: Any = None,
    fallback_provider: Optional[ListeningBankProvider] = None,
) -> ListeningBankProvider:
    """
    Factory helper khởi tạo ListeningBankProvider phù hợp theo cấu hình.
    Hỗ trợ các loại: 'json', 'db' (database), 'memory'.
    """
    p_type = provider_type.lower().strip()
    if p_type == "json":
        return JsonFileListeningProvider(file_path=file_path)
    elif p_type in ("db", "database"):
        return DatabaseListeningProvider(
            db_connection=db_connection,
            db_session=db_session,
            repository=repository,
            fallback_provider=fallback_provider,
        )
    elif p_type in ("memory", "in_memory"):
        return InMemoryListeningProvider()
    else:
        raise ValueError(f"Không hỗ trợ provider_type: '{provider_type}'. Các giá trị hợp lệ: 'json', 'db', 'memory'.")
