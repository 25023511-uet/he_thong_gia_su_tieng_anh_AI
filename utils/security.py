"""
Security & Password Hashing Utilities Module
Cung cấp các hàm băm và kiểm tra mật khẩu an toàn cho hệ thống.
Tự động hỗ trợ bcrypt nếu có, hoặc hashlib.sha256 kết hợp salt bảo mật.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets


def hash_password(raw_password: str) -> str:
    """
    Băm mật khẩu người dùng với salt ngẫu nhiên.
    Định dạng chuỗi băm: pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>
    """
    if not raw_password or not raw_password.strip():
        raise ValueError("Mật khẩu không được để trống.")

    # Thử sử dụng bcrypt nếu có sẵn
    try:
        import bcrypt
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(raw_password.encode("utf-8"), salt)
        return hashed.decode("utf-8")
    except (ImportError, Exception):
        pass

    # Fallback tiêu chuẩn PBKDF2-HMAC-SHA256 chuẩn bảo mật của NIST
    salt_bytes = secrets.token_bytes(16)
    salt_hex = salt_bytes.hex()
    iterations = 100_000

    dk = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=raw_password.encode("utf-8"),
        salt=salt_bytes,
        iterations=iterations,
    )
    hash_hex = dk.hex()
    return f"pbkdf2_sha256${iterations}${salt_hex}${hash_hex}"


def verify_password(raw_password: str, hashed_password: str) -> bool:
    """
    Kiểm tra mật khẩu thô người dùng nhập vào so với chuỗi băm trong CSDL.
    """
    if not raw_password or not hashed_password:
        return False

    # Trường hợp chuỗi băm là bcrypt ($2a$, $2b$, $2y$)
    if hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            import bcrypt
            return bcrypt.checkpw(raw_password.encode("utf-8"), hashed_password.encode("utf-8"))
        except (ImportError, Exception):
            return False

    # Trường hợp chuỗi băm chuẩn PBKDF2-HMAC-SHA256
    if hashed_password.startswith("pbkdf2_sha256$"):
        parts = hashed_password.split("$")
        if len(parts) != 4:
            return False

        _, iter_str, salt_hex, expected_hash_hex = parts
        try:
            iterations = int(iter_str)
            salt_bytes = bytes.fromhex(salt_hex)
        except (ValueError, TypeError):
            return False

        dk = hashlib.pbkdf2_hmac(
            hash_name="sha256",
            password=raw_password.encode("utf-8"),
            salt=salt_bytes,
            iterations=iterations,
        )
        return hmac.compare_digest(dk.hex(), expected_hash_hex)

    # Trường hợp SHA-256 cơ bản (dữ liệu seed ban đầu)
    simple_hash = hashlib.sha256(raw_password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(simple_hash, hashed_password)

