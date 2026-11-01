"""
Custom Exceptions Hierarchy
Định nghĩa hệ thống ngoại lệ tùy chỉnh cho toàn bộ ứng dụng theo phân tầng.
Hợp nhất và tương thích hoàn toàn giữa cấu trúc của nhóm và Module 2.
"""

from typing import Any, List, Optional, Union


class AppError(Exception):
    """Lớp ngoại lệ cơ sở cho toàn bộ ứng dụng"""
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        error_code: Optional[str] = None,
        details: Optional[Any] = None,
    ):
        super().__init__(message)
        self.message = message
        # Hỗ trợ cả 2 chuẩn đặt tên code và error_code để tương thích đồng đội
        effective_code = error_code or code
        self.code = effective_code
        self.error_code = effective_code
        self.details = details

    def __str__(self) -> str:
        return f"[{self.code}] {self.message}"


# --- Lỗi Dữ liệu & Nghiệp vụ (Domain & Validation) ---
class ValidationError(AppError):
    """Ném ra khi dữ liệu đầu vào hoặc thuộc tính thực thể vi phạm ràng buộc"""
    def __init__(self, message: str, field_name: Optional[str] = None, error_code: str = "VALIDATION_ERR"):
        super().__init__(message, code=error_code, details={"field": field_name})
        self.field_name = field_name


class EntityNotFoundError(AppError):
    """Ném ra khi không tìm thấy bản ghi trong Database"""
    def __init__(self, entity_name_or_message: str, identifier: Optional[Any] = None, error_code: str = "NOT_FOUND"):
        if identifier is not None:
            msg = f"Không tìm thấy {entity_name_or_message} với định danh: {identifier}"
            details = {"entity": entity_name_or_message, "id": identifier}
        else:
            msg = entity_name_or_message
            details = None
        super().__init__(msg, code=error_code, details=details)


# Bí danh tương thích cho code nhánh main
EntityNotFound = EntityNotFoundError


class DuplicateSubmissionError(AppError):
    """Ném ra khi học sinh nộp bài thi nhiều lần trên cùng một phiên làm bài"""
    def __init__(self, session_id: int):
        super().__init__(
            f"Phiên làm bài #{session_id} đã được nộp trước đó và không thể nộp lại.",
            code="DUPLICATE_SUBMISSION",
            details={"session_id": session_id},
        )


class InsufficientQuestionsError(AppError):
    """Ném ra khi ngân hàng câu hỏi không đủ số lượng câu hỏi yêu cầu"""
    def __init__(self, node_id: str, requested: int, available: int):
        super().__init__(
            f"Chủ đề [{node_id}] không đủ câu hỏi (yêu cầu {requested}, hiện có {available}).",
            code="INSUFFICIENT_QUESTIONS",
            details={"node_id": node_id, "requested": requested, "available": available},
        )


# --- Lỗi Cơ sở dữ liệu (Database Layer - Module 4) ---
class DatabaseError(AppError):
    """Lỗi chung tầng truy xuất CSDL"""
    def __init__(self, message: str, original_exception: Optional[Exception] = None):
        super().__init__(message, code="DATABASE_ERROR", details=str(original_exception))
        self.original_exception = original_exception


class DatabaseConnectionError(DatabaseError):
    """Lỗi mất kết nối MySQL hoặc không thể mượn kết nối từ Connection Pool"""
    def __init__(self, message: str = "Không thể kết nối tới cơ sở dữ liệu MySQL"):
        super().__init__(message)
        self.code = "DB_CONNECTION_ERROR"
        self.error_code = "DB_CONNECTION_ERROR"


# --- Lỗi Tích hợp AI (GenAI Layer - Module 2) ---
class AIServiceError(AppError):
    """Lớp lỗi cơ sở cho các thao tác gọi dịch vụ Generative AI"""
    def __init__(self, message: str, code: str = "AI_SERVICE_ERROR", details: Optional[Any] = None):
        super().__init__(message, code=code, details=details)


class AIRateLimitError(AIServiceError):
    """Lỗi giới hạn tần suất gọi API (HTTP 429 Too Many Requests)"""
    def __init__(self, message: str = "Vượt quá giới hạn tần suất gọi API AI (Rate Limit)"):
        super().__init__(message, code="AI_RATE_LIMIT")


class AIServiceUnavailableError(AIServiceError):
    """Lỗi LLM API mất kết nối, timeout hoặc nhà cung cấp bảo trì (HTTP 503)"""
    def __init__(self, message: str = "Dịch vụ AI hiện không khả dụng hoặc bị timeout"):
        super().__init__(message, code="AI_UNAVAILABLE")


class AIResponseFormatError(AIServiceError):
    """Lỗi khi LLM trả về chuỗi JSON sai cú pháp hoặc thiếu trường bắt buộc"""
    def __init__(self, message: str, raw_response: Optional[str] = None):
        super().__init__(message, code="AI_INVALID_FORMAT", details={"raw_response": raw_response})


# --- Lỗi Đồ thị tri thức (Graph & Routing - Module 1) ---
class GraphCycleError(AppError):
    """Lỗi phát hiện vòng lặp chu trình trong Đồ thị tri thức (vi phạm tính chất DAG)"""
    def __init__(self, cycle_path_or_message: Union[List[Any], str]):
        if isinstance(cycle_path_or_message, list):
            msg = f"Phát hiện chu trình trong Đồ thị tri thức: {' -> '.join(map(str, cycle_path_or_message))}"
            details = {"cycle_path": cycle_path_or_message}
        else:
            msg = str(cycle_path_or_message)
            details = None
        super().__init__(msg, code="GRAPH_CYCLE_ERR", details=details)
