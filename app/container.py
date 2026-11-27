"""
Application Dependency Injection & Bootstrap Container Module
Quản lý cấu hình môi trường (.env), kết nối CSDL MySQL & nạp seed data, khởi tạo Repositories,
tiêm phụ thuộc (Dependency Injection) các Core Services dùng chung vào bộ 5 Controllers
theo mô hình Modular Layered Architecture (Module 4 & Architecture Spec).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Optional

from config.settings import AppConfig

logger = logging.getLogger("PrepAI.Container")


class AppContainer:
    """
    Dependency Injection Container trung tâm của ứng dụng.
    Lưu giữ các instance của bộ 5 Controllers, các Core Services, Repositories và SpeakingService.
    """

    def __init__(
        self,
        config: Optional[AppConfig] = None,
        auth_controller: Optional[Any] = None,
        dashboard_controller: Optional[Any] = None,
        navigation_controller: Optional[Any] = None,
        quiz_controller: Optional[Any] = None,
        reading_controller: Optional[Any] = None,
        listening_controller: Optional[Any] = None,
        speaking_controller: Optional[Any] = None,
        tutor_controller: Optional[Any] = None,
        # Core Services
        user_service: Optional[Any] = None,
        progress_service: Optional[Any] = None,
        navigation_service: Optional[Any] = None,
        diagnostic_service: Optional[Any] = None,
        grading_service: Optional[Any] = None,
        ai_tutor_service: Optional[Any] = None,
        speaking_service: Optional[Any] = None,
        reading_service: Optional[Any] = None,
        listening_service: Optional[Any] = None,
        # Repositories
        user_repo: Optional[Any] = None,
        question_repo: Optional[Any] = None,
        quiz_repo: Optional[Any] = None,
        progress_repo: Optional[Any] = None,
        path_repo: Optional[Any] = None,
        reading_repo: Optional[Any] = None,
        listening_repo: Optional[Any] = None,
        ai_log_repo: Optional[Any] = None,
        kg_repo: Optional[Any] = None,
    ) -> None:
        self.config: AppConfig = config or AppConfig.from_env()
        # Controllers
        self.auth_controller: Any = auth_controller
        self.dashboard_controller: Any = dashboard_controller
        self.navigation_controller: Any = navigation_controller
        self.quiz_controller: Any = quiz_controller
        self.reading_controller: Any = reading_controller
        self.listening_controller: Any = listening_controller
        self.speaking_controller: Any = speaking_controller
        self.tutor_controller: Any = tutor_controller
        # Services
        self.user_service: Any = user_service
        self.progress_service: Any = progress_service
        self.navigation_service: Any = navigation_service
        self.diagnostic_service: Any = diagnostic_service
        self.grading_service: Any = grading_service
        self.ai_tutor_service: Any = ai_tutor_service
        self.speaking_service: Any = speaking_service
        self.reading_service: Any = reading_service
        self.listening_service: Any = listening_service
        # Repositories
        self.user_repo: Any = user_repo
        self.question_repo: Any = question_repo
        self.quiz_repo: Any = quiz_repo
        self.progress_repo: Any = progress_repo
        self.path_repo: Any = path_repo
        self.reading_repo: Any = reading_repo
        self.listening_repo: Any = listening_repo
        self.ai_log_repo: Any = ai_log_repo
        self.kg_repo: Any = kg_repo


def bootstrap_application(config: Optional[AppConfig] = None) -> AppContainer:
    """
    Khởi tạo và kết nối các thành phần của hệ thống:
    1. Nạp cấu hình ứng dụng từ môi trường (.env) và đồng bộ biến môi trường AI_PROVIDER / LLM_PROVIDER.
    2. Khởi tạo CSDL MySQL & nạp dữ liệu gốc (schema.sql & seed_questions.sql).
    3. Khởi tạo tầng Data Access (Repositories).
    4. Tiêm Repositories vào tầng Nghiệp vụ (Core Services).
    5. Tiêm Core Services vào bộ 5 Controllers.
    6. Khởi tạo SpeakingService (Speaking Coaching).
    7. Đóng gói vào đối tượng AppContainer.
    """
    # Đồng bộ AI_PROVIDER và LLM_PROVIDER tránh bất đồng bộ giữa các module
    if "AI_PROVIDER" not in os.environ and "LLM_PROVIDER" in os.environ:
        os.environ["AI_PROVIDER"] = os.environ["LLM_PROVIDER"]
    elif "LLM_PROVIDER" not in os.environ and "AI_PROVIDER" in os.environ:
        os.environ["LLM_PROVIDER"] = os.environ["AI_PROVIDER"]

    app_config = config or AppConfig.from_env()

    # 1. Tự động kiểm tra và nạp CSDL & Seed Data nếu có kết nối MySQL
    try:
        from database.initializer import DatabaseInitializer
        DatabaseInitializer.ensure_schema_and_seed()
    except Exception as exc:
        logger.debug(f"Không thể chạy DatabaseInitializer tại bootstrap: {exc}")

    # 2. Khởi tạo các Repositories (Data Access Layer - Module 4)
    user_repo = None
    question_repo = None
    quiz_repo = None
    progress_repo = None
    history_repo = None
    path_repo = None
    ai_log_repo = None
    reading_repo = None
    listening_repo = None
    kg_repo = None

    try:
        from repositories.user_repository import UserRepository
        from repositories.question_repository import QuestionRepository
        from repositories.quiz_session_repository import QuizSessionRepository
        from repositories.user_progress_repository import UserProgressRepository
        from repositories.weakness_history_repository import WeaknessHistoryRepository
        from repositories.learning_path_repository import LearningPathRepository
        from repositories.ai_log_repository import AILogRepository
        from repositories.reading_repository import ReadingRepository
        from repositories.listening_repository import ListeningRepository
        from repositories.knowledge_node_repository import KnowledgeNodeRepository

        user_repo = UserRepository()
        question_repo = QuestionRepository()
        quiz_repo = QuizSessionRepository()
        progress_repo = UserProgressRepository()
        history_repo = WeaknessHistoryRepository()
        path_repo = LearningPathRepository()
        ai_log_repo = AILogRepository()
        reading_repo = ReadingRepository()
        listening_repo = ListeningRepository()
        kg_repo = KnowledgeNodeRepository()
        logger.info("Đã kết nối và khởi tạo thành công 10 Repositories CSDL MySQL.")
    except Exception as exc:
        logger.warning(f"Không thể khởi tạo Repositories MySQL, chuyển sang chế độ in-memory: {exc}")

    # 3. Khởi tạo Đồ thị tri thức DAG 8 nút dùng chung (ưu tiên đọc từ CSDL nếu khả dụng)
    try:
        from models.graph_models import KnowledgeGraph
        shared_graph = (
            KnowledgeGraph.from_repository(kg_repo)
            if kg_repo is not None
            else KnowledgeGraph.create_default_8_node_graph()
        )
    except Exception:
        shared_graph = None

    # 4. Khởi tạo các Core Services và tiêm Repositories
    user_service = None
    progress_service = None
    nav_service = None
    diagnostic_service = None
    grading_service = None
    ai_tutor_service = None

    try:
        from services.user_service import UserService
        from services.progress_service import ProgressService
        from services.navigation_service import NavigationService
        from services.diagnostic_service import DiagnosticService
        from services.grading_service import QuizGradingService
        from services.ai_tutor_service import AITutorService

        local_user_file = Path(__file__).resolve().parent.parent / "data" / "local_users.json"
        user_service = UserService(user_repo=user_repo, storage_path=local_user_file)
        progress_service = ProgressService(
            graph=shared_graph,
            progress_repo=progress_repo,
            history_repo=history_repo,
        )
        nav_service = NavigationService(
            graph=shared_graph,
            progress_service=progress_service,
            path_repo=path_repo,
        )
        diagnostic_service = DiagnosticService(
            question_repo=question_repo,
            quiz_repo=quiz_repo,
            progress_repo=progress_repo,
        )
        grading_service = QuizGradingService(
            quiz_repo=quiz_repo,
            progress_repo=progress_repo,
        )
        ai_tutor_service = AITutorService(
            question_repo=question_repo,
            ai_log_repo=ai_log_repo,
        )
    except Exception as exc:
        logger.warning(f"Lỗi khởi tạo Services: {exc}")

    # 5. Khởi tạo Controllers và tiêm Services
    auth_ctrl = None
    dash_ctrl = None
    nav_ctrl = None
    quiz_ctrl = None
    tutor_ctrl = None

    try:
        from controllers.auth_controller import AuthController
        auth_ctrl = AuthController(user_service=user_service) if user_service else AuthController()
    except Exception as exc:
        logger.debug(f"AuthController chưa sẵn sàng: {exc}")

    try:
        from controllers.dashboard_controller import DashboardController
        dash_ctrl = DashboardController(
            progress_service=progress_service,
            navigation_service=nav_service,
            user_service=user_service,
            graph=shared_graph,
        )
    except Exception as exc:
        logger.debug(f"DashboardController chưa sẵn sàng: {exc}")

    try:
        from controllers.navigation_controller import NavigationController
        nav_ctrl = NavigationController(
            navigation_service=nav_service,
            progress_service=progress_service,
            user_service=user_service,
            graph=shared_graph,
        )
    except Exception as exc:
        logger.debug(f"NavigationController chưa sẵn sàng: {exc}")

    try:
        from controllers.quiz_controller import QuizController
        quiz_ctrl = QuizController(
            diagnostic_service=diagnostic_service,
            grading_service=grading_service,
            ai_tutor_service=ai_tutor_service,
            progress_service=progress_service,
            navigation_service=nav_service,
            user_service=user_service,
        )
    except Exception as exc:
        logger.debug(f"QuizController chưa sẵn sàng: {exc}")

    try:
        from controllers.tutor_controller import TutorController
        tutor_ctrl = TutorController(ai_tutor_service=ai_tutor_service) if ai_tutor_service else TutorController()
    except Exception as exc:
        logger.debug(f"TutorController chưa sẵn sàng: {exc}")

    # 6. Khởi tạo SpeakingService / SpeakingController & Reading / Listening Modules
    speaking_srv = None
    speaking_ctrl = None
    try:
        from services.speaking_service import SpeakingService
        from controllers.speaking_controller import SpeakingController
        speaking_srv = SpeakingService(ai_log_repo=ai_log_repo)
        speaking_ctrl = SpeakingController(speaking_service=speaking_srv)
    except Exception as exc:
        logger.warning(f"Lỗi khởi tạo SpeakingService / SpeakingController: {exc}", exc_info=True)

    reading_srv = None
    reading_ctrl = None
    try:
        from services.reading_service import ReadingService
        from controllers.reading_controller import ReadingController
        reading_srv = ReadingService(reading_repo=reading_repo)
        reading_ctrl = ReadingController(reading_service=reading_srv)
    except Exception as exc:
        logger.warning(f"Lỗi khởi tạo ReadingService / ReadingController: {exc}", exc_info=True)

    listening_srv = None
    listening_ctrl = None
    try:
        from services.listening_service import ListeningService
        from controllers.listening_controller import ListeningController
        listening_srv = ListeningService(repository=listening_repo)
        listening_ctrl = ListeningController(listening_service=listening_srv)
    except Exception as exc:
        logger.warning(f"Lỗi khởi tạo ListeningService / ListeningController: {exc}", exc_info=True)

    # 7. Đóng gói vào đối tượng AppContainer
    container = AppContainer(
        config=app_config,
        auth_controller=auth_ctrl,
        dashboard_controller=dash_ctrl,
        navigation_controller=nav_ctrl,
        quiz_controller=quiz_ctrl,
        reading_controller=reading_ctrl,
        listening_controller=listening_ctrl,
        speaking_controller=speaking_ctrl,
        tutor_controller=tutor_ctrl,
        user_service=user_service,
        progress_service=progress_service,
        navigation_service=nav_service,
        diagnostic_service=diagnostic_service,
        grading_service=grading_service,
        ai_tutor_service=ai_tutor_service,
        speaking_service=speaking_srv,
        reading_service=reading_srv,
        listening_service=listening_srv,
        user_repo=user_repo,
        question_repo=question_repo,
        quiz_repo=quiz_repo,
        progress_repo=progress_repo,
        path_repo=path_repo,
        reading_repo=reading_repo,
        listening_repo=listening_repo,
        ai_log_repo=ai_log_repo,
        kg_repo=kg_repo,
    )
    return container

