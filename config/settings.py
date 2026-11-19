"""
Application Configuration Module
Quản lý tập trung toàn bộ cấu hình hệ thống: Database, AI LLM API, Routing Algorithm.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Tự động nạp biến môi trường từ file .env nếu thư viện python-dotenv có sẵn
try:
    from dotenv import load_dotenv
    # Tìm file .env ở thư mục gốc của project
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(_env_path, override=True)
    else:
        load_dotenv(override=True)
except ImportError:
    pass


@dataclass(frozen=True)
class DBConfig:
    """Cấu hình kết nối MySQL Connection Pool (Module 4)"""
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "english_tutor_ai"
    pool_size: int = 5
    pool_name: str = "english_tutor_pool"

    @classmethod
    def from_env(cls) -> DBConfig:
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "english_tutor_ai"),
            pool_size=int(os.getenv("DB_POOL_SIZE", "5")),
            pool_name=os.getenv("DB_POOL_NAME", "english_tutor_pool"),
        )


@dataclass(frozen=True)
class AIConfig:
    """Cấu hình tích hợp LLM API - Gemini / OpenAI / Mock (Module 2)"""
    provider: str = "gemini"               # "gemini" | "openai" | "mock"
    gemini_api_key: str = ""
    openai_api_key: str = ""
    model_name: str = "gemini-3.8-flash"   # Hoặc "gpt-4o-mini"
    timeout_sec: int = 20
    max_retries: int = 2
    temperature: float = 0.4

    @classmethod
    def from_env(cls) -> AIConfig:
        provider = (os.getenv("AI_PROVIDER") or os.getenv("LLM_PROVIDER") or "dify").lower().strip()
        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        openai_key = os.getenv("OPENAI_API_KEY", "").strip()
        if provider == "openai":
            model_name = (os.getenv("OPENAI_MODEL") or os.getenv("LLM_MODEL_NAME") or "gpt-4o-mini").strip()
            if "gemini" in model_name.lower():
                model_name = "gpt-4o-mini"
        elif provider == "gemini":
            model_name = (os.getenv("GEMINI_MODEL") or os.getenv("LLM_MODEL_NAME") or "gemini-3.8-flash").strip()
        else:
            model_name = (os.getenv("LLM_MODEL_NAME") or os.getenv("OPENAI_MODEL") or os.getenv("GEMINI_MODEL") or "gpt-4o-mini").strip()
        timeout_sec = int(os.getenv("LLM_TIMEOUT_SEC", "20"))
        max_retries = int(os.getenv("LLM_MAX_RETRIES", "2"))
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.4"))

        return cls(
            provider=provider,
            gemini_api_key=gemini_key,
            openai_api_key=openai_key,
            model_name=model_name,
            timeout_sec=timeout_sec,
            max_retries=max_retries,
            temperature=temperature,
        )

    @property
    def is_mock(self) -> bool:
        """Kiểm tra nếu hệ thống đang chạy chế độ Mock LLM (offline demo)"""
        return self.provider == "mock" or (self.provider == "gemini" and not self.gemini_api_key)


@dataclass(frozen=True)
class RoutingConfig:
    """Cấu hình ngưỡng thuật toán điều hướng đồ thị & A* (Module 1)"""
    node_pass_threshold: float = 3.50     # Điểm yếu <= 3.5 là đạt chuẩn nút
    prereq_cost_threshold: float = 6.00   # Tổng điểm yếu tiên quyết <= 6.0 là đủ điều kiện mở khóa
    default_strategy: str = "ASTAR"       # "ASTAR" | "GREEDY"

    @classmethod
    def from_env(cls) -> RoutingConfig:
        return cls(
            node_pass_threshold=float(os.getenv("NODE_PASS_THRESHOLD", "3.50")),
            prereq_cost_threshold=float(os.getenv("PREREQ_COST_THRESHOLD", "6.00")),
            default_strategy=os.getenv("DEFAULT_ROUTING_STRATEGY", "ASTAR").upper().strip(),
        )


@dataclass(frozen=True)
class AppConfig:
    """Cấu hình tổng thể ứng dụng (Root Configuration)"""
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    secret_key: str = "default-secret-key-change-me"
    db: DBConfig = field(default_factory=DBConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    routing: RoutingConfig = field(default_factory=RoutingConfig)

    @classmethod
    def from_env(cls) -> AppConfig:
        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            debug=os.getenv("APP_DEBUG", "true").lower() in ("true", "1", "yes"),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            secret_key=os.getenv("SECRET_KEY", "default-secret-key-change-me"),
            db=DBConfig.from_env(),
            ai=AIConfig.from_env(),
            routing=RoutingConfig.from_env(),
        )


# Khởi tạo singleton mặc định để các module có thể import trực tiếp nếu cần
settings = AppConfig.from_env()

