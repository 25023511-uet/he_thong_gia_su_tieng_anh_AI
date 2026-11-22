"""
UI Package (Presentation Layer)
Chứa các thành phần giao diện Streamlit: SessionStateManager, AuthView, DashboardView, QuizView, GraphVisualizer, FloatingChatbotWidget, ChatTutorView.
"""

from ui.auth_view import AuthView
from ui.chat_view import ChatTutorView
from ui.chatbot_widget import FloatingChatbotWidget
from ui.dashboard_view import DashboardView
from ui.graph_visualizer import GraphVisualizer
from ui.quiz_view import QuizView
from ui.reading_view import ReadingView
from ui.speaking_view import SpeakingView
from ui.state_manager import SessionStateManager

__all__ = [
    "SessionStateManager",
    "AuthView",
    "DashboardView",
    "QuizView",
    "ReadingView",
    "GraphVisualizer",
    "FloatingChatbotWidget",
    "ChatTutorView",
    "SpeakingView",
]
