"""
Controllers Package (Application Layer - Module 3)
Chứa bộ 5 Controllers điều phối luồng người dùng theo mô hình Modular Layered Architecture:
1. AuthController (REQ-01)
2. NavigationController (REQ-04, REQ-05)
3. DashboardController (REQ-10)
4. QuizController (REQ-06, REQ-08, REQ-09)
5. TutorController (REQ-07)
"""

from controllers.auth_controller import AuthController
from controllers.base import BaseController
from controllers.dashboard_controller import DashboardController
from controllers.listening_controller import ListeningController
from controllers.navigation_controller import NavigationController
from controllers.quiz_controller import QuizController
from controllers.reading_controller import ReadingController
from controllers.speaking_controller import SpeakingController
from controllers.tutor_controller import TutorController

__all__ = [
    "BaseController",
    "AuthController",
    "NavigationController",
    "DashboardController",
    "QuizController",
    "ReadingController",
    "ListeningController",
    "SpeakingController",
    "TutorController",
]
