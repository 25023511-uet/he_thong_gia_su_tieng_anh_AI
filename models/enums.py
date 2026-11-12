"""
System Enumerations Module
Định nghĩa tập hợp các hằng số phân loại (Enum) dùng chung cho toàn bộ hệ thống.
"""

from enum import Enum


class UserRole(str, Enum):
    """Phân quyền người dùng trong hệ thống"""
    STUDENT = "STUDENT"
    ADMIN = "ADMIN"


class QuizType(str, Enum):
    """Phân loại phiên làm bài trắc nghiệm"""
    DIAGNOSTIC = "DIAGNOSTIC"           # Bài kiểm tra khảo sát đầu vào (phủ đều 8 nút)
    REMEDIAL_AI = "REMEDIAL_AI"         # Bài tập ôn tập sinh bởi Gia sư AI tại focus_node
    TOPIC_PRACTICE = "TOPIC_PRACTICE"   # Bài luyện tập chủ đề từ ngân hàng câu hỏi có sẵn


class SessionStatus(str, Enum):
    """Trạng thái của phiên làm bài trắc nghiệm"""
    IN_PROGRESS = "IN_PROGRESS"   # Đang trong quá trình làm bài
    COMPLETED = "COMPLETED"       # Đã nộp bài và chấm điểm xong
    ABANDONED = "ABANDONED"       # Đã hủy hoặc quá hạn phiên làm bài


class QuestionSource(str, Enum):
    """Nguồn gốc xuất xứ của câu hỏi trắc nghiệm"""
    BANK_STATIC = "BANK_STATIC"     # Câu hỏi tĩnh nạp sẵn trong Database ban đầu
    AI_GENERATED = "AI_GENERATED"   # Câu hỏi do mô hình GenAI tự động sinh ra


class AIInteractionType(str, Enum):
    """Phân loại tác vụ gọi tới LLM API"""
    EXPLAIN_ERROR = "EXPLAIN_ERROR"   # Yêu cầu AI giải thích nguyên nhân làm sai
    GENERATE_QUIZ = "GENERATE_QUIZ"   # Yêu cầu AI sinh câu hỏi trắc nghiệm mới
    CHATBOT_QUERY = "CHATBOT_QUERY"   # Hội thoại tự do với AI Chatbot tư vấn hỗ trợ
    CHAT_TUTOR = "CHAT_TUTOR"         # Trò chuyện hỏi đáp 1-1 với Gia sư AI
    SPEAKING_COACH = "SPEAKING_COACH" # Trợ lý Gia sư Luyện Nói AI (Module 2)


class SpeakingPracticeMode(str, Enum):
    """Phân loại chế độ luyện nói tiếng Anh"""
    READ_ALOUD = "READ_ALOUD"                   # Luyện đọc câu mẫu chuẩn xác từng từ
    TOPIC_CONVERSATION = "TOPIC_CONVERSATION"   # Luyện nói tự do theo chủ đề giao tiếp
    TOPIC_SPEECH = "TOPIC_SPEECH"               # Luyện nói tự do theo chủ đề (Topic Speech)


class WordPronunciationStatus(str, Enum):
    """Trạng thái phát âm của từng từ khi so khớp âm thanh với câu mẫu"""
    CORRECT = "CORRECT"               # Phát âm chuẩn xác, khớp câu mẫu
    MISPRONOUNCED = "MISPRONOUNCED"   # Đọc sai, sai trọng âm hoặc thiếu âm đuôi
    OMITTED = "OMITTED"               # Bị nuốt âm / bỏ sót không đọc
    INSERTED = "INSERTED"             # Đọc thừa từ so với câu mẫu


class ValidationStatus(str, Enum):
    """Trạng thái kiểm chứng phản hồi từ LLM API (phục vụ AI Usage Log)"""
    SUCCESS = "SUCCESS"                   # Phản hồi thành công và parse dữ liệu chuẩn xác
    INVALID_JSON = "INVALID_JSON"         # LLM trả về JSON lỗi cú pháp hoặc thiếu trường
    API_ERROR = "API_ERROR"               # LLM API bị lỗi mạng, timeout hoặc HTTP 429
    FALLBACK_STATIC = "FALLBACK_STATIC"   # Kích hoạt phương án dự phòng lấy dữ liệu tĩnh


class NodeColorStatus(str, Enum):
    """Mã màu đại diện trạng thái của nút kiến thức trên giao diện trực quan Graphviz"""
    RED = "#FF4B4B"      # Đỏ: Điểm yếu cao (> 3.5), cần củng cố lại kiến thức
    GREEN = "#21C354"    # Xanh: Đã đạt yêu cầu (<= 3.5) và đủ điều kiện mở khóa
    YELLOW = "#FACA2B"   # Vàng: Nút trọng tâm hiện tại (focus_node) thuật toán yêu cầu học
    GRAY = "#808495"     # Xám: Nút nâng cao đang bị khóa (chưa đủ điều kiện tiên quyết)


class MasteryStatus(str, Enum):
    """Mức độ thành thạo của học sinh tại một nút kiến thức"""
    LOCKED = "LOCKED"                         # Đang bị khóa
    WEAK_NEEDS_REVIEW = "WEAK_NEEDS_REVIEW"   # Hổng kiến thức, bắt buộc ôn tập
    IN_PROGRESS = "IN_PROGRESS"               # Đang học dở dang
    MASTERED = "MASTERED"                     # Đã thành thạo

