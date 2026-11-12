"""
Application Dependency Injection & Bootstrap Container Module
Quản lý khởi tạo cấu hình, dịch vụ và bộ 5 Controllers theo mô hình Modular Layered Architecture.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from config.settings import AppConfig

logger = logging.getLogger("PrepAI.Container")


class AppContainer:
    """
    Dependency Injection Container trung tâm của ứng dụng.
    Lưu giữ các instance của bộ 5 Controllers và các dịch vụ dùng chung.
    """

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        auth_controller: Optional[Any] = None,
        dashboard_controller: Optional[Any] = None,
        navigation_controller: Optional[Any] = None,
        quiz_controller: Optional[Any] = None,
        tutor_controller: Optional[Any] = None,
        speaking_service: Optional[Any] = None,
    ) -> None:
        self.config: AppConfig = config or AppConfig.from_env()
        self.auth_controller: Any = auth_controller
        self.dashboard_controller: Any = dashboard_controller
        self.navigation_controller: Any = navigation_controller
        self.quiz_controller: Any = quiz_controller
        self.tutor_controller: Any = tutor_controller
        self.speaking_service: Any = speaking_service


def bootstrap_application(config: Optional[AppConfig] = None) -> AppContainer:
    # Dong bo AI_PROVIDER va LLM_PROVIDER tranh bat dong bo giua cac module
    import os
    if "AI_PROVIDER" not in os.environ and "LLM_PROVIDER" in os.environ:
        os.environ["AI_PROVIDER"] = os.environ["LLM_PROVIDER"]
    elif "LLM_PROVIDER" not in os.environ and "AI_PROVIDER" in os.environ:
        os.environ["LLM_PROVIDER"] = os.environ["AI_PROVIDER"]

    """
    Khởi tạo và kết nối các thành phần của hệ thống:
    1. Nạp cấu hình ứng dụng từ môi trường (.env).
    2. Khởi tạo Controllers hoặc các Fallback Handler nếu đang phát triển từng phần.
    3. Đóng gói vào đối tượng AppContainer.
    """
    app_config = config or AppConfig.from_env()

    auth_ctrl = None
    dash_ctrl = None
    nav_ctrl = None
    quiz_ctrl = None
    tutor_ctrl = None

    # Thử nạp các Controllers nếu đã được triển khai trong tầng controllers/
    try:
        from controllers.auth_controller import AuthController
        auth_ctrl = AuthController()
    except Exception as exc:
        logger.debug(f"AuthController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.dashboard_controller import DashboardController
        dash_ctrl = DashboardController()
    except Exception as exc:
        logger.debug(f"DashboardController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.navigation_controller import NavigationController
        nav_ctrl = NavigationController()
    except Exception as exc:
        logger.debug(f"NavigationController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.quiz_controller import QuizController
        quiz_ctrl = QuizController()
    except Exception as exc:
        logger.debug(f"QuizController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.tutor_controller import TutorController
        tutor_ctrl = TutorController()
    except Exception as exc:
        logger.debug(f"TutorController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    speaking_srv = None
    try:
        from services.speaking_service import SpeakingService
        speaking_srv = SpeakingService()
    except Exception as exc:
        logger.debug(f"SpeakingService chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    container = AppContainer(
        config=app_config,
        auth_controller=auth_ctrl,
        dashboard_controller=dash_ctrl,
        navigation_controller=nav_ctrl,
        quiz_controller=quiz_ctrl,
        tutor_controller=tutor_ctrl,
        speaking_service=speaking_srv,
    )
    return container
