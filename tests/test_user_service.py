"""
Unit Test cho User và UserService (REQ-01).
Kiểm tra Đăng ký, Đăng nhập, Băm mật khẩu và Cập nhật điểm neo điều hướng.
"""

from models.enums import UserRole
from models.user import User
from services.user_service import UserService
from utils.exceptions import ValidationError
from utils.security import hash_password, verify_password


def test_password_hashing():
    raw_pwd = "SecretPassword123"
    hashed = hash_password(raw_pwd)
    assert hashed != raw_pwd
    assert verify_password(raw_pwd, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_user_registration_and_authentication():
    service = UserService()

    # Đăng ký thành công
    user = service.register(
        username="student_01",
        raw_password="Password@123",
        full_name="Nguyễn Văn A",
        role=UserRole.STUDENT,
    )
    assert user.user_id is not None
    assert user.username == "student_01"
    assert user.full_name == "Nguyễn Văn A"
    assert user.has_completed_diagnostic is False

    # Đăng nhập đúng mật khẩu
    auth_user = service.authenticate(username="student_01", raw_password="Password@123")
    assert auth_user.user_id == user.user_id

    # Đăng nhập sai mật khẩu -> Ném ValidationError
    try:
        service.authenticate(username="student_01", raw_password="WrongPassword")
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass

    # Đăng ký trùng username -> Ném ValidationError
    try:
        service.register(username="student_01", raw_password="Password@456", full_name="Trùng tên")
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass


def test_update_learning_anchors():
    service = UserService()
    user = service.register(username="student_02", raw_password="Password@123", full_name="Lê Văn B")

    # Cập nhật target_node_id = N8 và focus_node_id = N2
    updated = service.update_learning_anchors(user.user_id, target_node_id="N8", focus_node_id="N2")
    assert updated.target_node_id == "N8"
    assert updated.focus_node_id == "N2"

    # Đánh dấu đã làm xong Diagnostic Test
    completed_diag = service.mark_diagnostic_completed(user.user_id)
    assert completed_diag.has_completed_diagnostic is True

