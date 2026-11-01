"""
Base Entity Module
Định nghĩa lớp trừu tượng cơ sở (BaseEntity) áp dụng nguyên lý Kế thừa (Inheritance)
và Trừu tượng hóa (Abstraction) cho toàn bộ các thực thể trong hệ thống.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional


class BaseEntity(ABC):
    """
    Lớp cơ sở trừu tượng cho mọi Entity trong hệ thống.
    Đảm bảo tính nhất quán về quản lý thời gian tạo/cập nhật và ép buộc
    các lớp con phải cài đặt phương thức kiểm tra hợp lệ và tuần tự hóa.
    """

    def __init__(
        self,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        now = datetime.now()
        self.created_at: datetime = created_at if created_at is not None else now
        self.updated_at: datetime = updated_at if updated_at is not None else now

    @abstractmethod
    def validate(self) -> bool:
        """
        Kiểm tra tính toàn vẹn dữ liệu của thực thể trước khi ghi xuống CSDL.
        Ném ngoại lệ ValidationError nếu dữ liệu không hợp lệ.
        Trả về True nếu dữ liệu hợp lệ.
        """
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """
        Chuyển đổi thực thể thành Dictionary phục vụ việc serialize sang JSON,
        lưu trữ vào CSDL hoặc truyền dữ liệu lên tầng Giao diện (Streamlit UI).
        """
        pass

    def mark_updated(self) -> None:
        """Cập nhật dấu thời gian chỉnh sửa mới nhất (updated_at)"""
        self.updated_at = datetime.now()

