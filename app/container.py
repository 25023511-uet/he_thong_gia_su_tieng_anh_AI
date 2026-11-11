"""
Application Dependency Injection & Bootstrap Container Module
Quản lý khởi tạo cấu hình, dịch vụ dùng chung và bộ 5 Controllers theo mô hình Modular Layered Architecture.
"""

from __future__ import annotations

import logging
import os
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
    ) -> None:
        self.config: AppConfig = config or AppConfig.from_env()
        self.auth_controller: Any = auth_controller
        self.dashboard_controller: Any = dashboard_controller
        self.navigation_controller: Any = navigation_controller
        self.quiz_controller: Any = quiz_controller
        self.tutor_controller: Any = tutor_controller


def bootstrap_application(config: Optional[AppConfig] = None) -> AppContainer:
    """
    Khởi tạo và kết nối các thành phần của hệ thống:
    1. Đồng bộ và chuẩn hóa cấu hình môi trường (.env).
    2. Khởi tạo các Core Services dùng chung (Shared Singleton Services).
    3. Tiêm các Core Services vào bộ 5 Controllers để đồng bộ dữ liệu toàn hệ thống.
    4. Đóng gói vào đối tượng AppContainer.
    """
    # Đồng bộ AI_PROVIDER và LLM_PROVIDER tránh bất đồng bộ giữa các module
    if "AI_PROVIDER" not in os.environ and "LLM_PROVIDER" in os.environ:
        os.environ["AI_PROVIDER"] = os.environ["LLM_PROVIDER"]
    elif "LLM_PROVIDER" not in os.environ and "AI_PROVIDER" in os.environ:
        os.environ["LLM_PROVIDER"] = os.environ["AI_PROVIDER"]

    app_config = config or AppConfig.from_env()

    # 1. Khởi tạo các Service cốt lõi dùng chung (Shared Singleton Services)
    shared_user_service = None
    shared_progress_service = None
    shared_nav_service = None
    shared_tutor_service = None
    shared_diagnostic_service = None
    shared_grading_service = None
    knowledge_graph = None

    try:
        from models.graph_models import KnowledgeGraph
        knowledge_graph = KnowledgeGraph.create_default_8_node_graph()
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo KnowledgeGraph dùng chung: {exc}")

    try:
        from services.user_service import UserService
        shared_user_service = UserService()
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo UserService dùng chung: {exc}")

    try:
        from services.progress_service import ProgressService
        shared_progress_service = ProgressService(graph=knowledge_graph)
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo ProgressService dùng chung: {exc}")

    try:
        from services.navigation_service import NavigationService
        if shared_progress_service:
            shared_nav_service = NavigationService(graph=knowledge_graph, progress_service=shared_progress_service)
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo NavigationService dùng chung: {exc}")

    try:
        from services.ai_tutor_service import AITutorService
        shared_tutor_service = AITutorService()
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo AITutorService dùng chung: {exc}")

    try:
        from services.diagnostic_service import DiagnosticService
        shared_diagnostic_service = DiagnosticService()
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo DiagnosticService dùng chung: {exc}")

    try:
        from services.grading_service import QuizGradingService
        shared_grading_service = QuizGradingService()
    except Exception as exc:
        logger.debug(f"Không thể khởi tạo QuizGradingService dùng chung: {exc}")

    # 2. Khởi tạo bộ 5 Controllers với các Shared Services được tiêm vào (Dependency Injection)
    auth_ctrl = None
    dash_ctrl = None
    nav_ctrl = None
    quiz_ctrl = None
    tutor_ctrl = None

    try:
        from controllers.auth_controller import AuthController
        auth_ctrl = AuthController(user_service=shared_user_service) if shared_user_service else AuthController()
    except Exception as exc:
        logger.debug(f"AuthController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.dashboard_controller import DashboardController
        dash_ctrl = DashboardController(
            progress_service=shared_progress_service,
            navigation_service=shared_nav_service,
            user_service=shared_user_service,
            graph=knowledge_graph,
        )
    except Exception as exc:
        logger.debug(f"DashboardController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.navigation_controller import NavigationController
        nav_ctrl = NavigationController(
            navigation_service=shared_nav_service,
            progress_service=shared_progress_service,
            user_service=shared_user_service,
            graph=knowledge_graph,
        )
    except Exception as exc:
        logger.debug(f"NavigationController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.quiz_controller import QuizController
        quiz_ctrl = QuizController(
            diagnostic_service=shared_diagnostic_service,
            grading_service=shared_grading_service,
            ai_tutor_service=shared_tutor_service,
            progress_service=shared_progress_service,
            navigation_service=shared_nav_service,
            user_service=shared_user_service,
        )
    except Exception as exc:
        logger.debug(f"QuizController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    try:
        from controllers.tutor_controller import TutorController
        tutor_ctrl = TutorController(ai_tutor_service=shared_tutor_service) if shared_tutor_service else TutorController()
    except Exception as exc:
        logger.debug(f"TutorController chưa sẵn sàng hoặc đang khởi tạo stub: {exc}")

    # 3. Đóng gói vào đối tượng AppContainer
    container = AppContainer(
        config=app_config,
        auth_controller=auth_ctrl,
        dashboard_controller=dash_ctrl,
        navigation_controller=nav_ctrl,
        quiz_controller=quiz_ctrl,
        tutor_controller=tutor_ctrl,
    )
    return container
