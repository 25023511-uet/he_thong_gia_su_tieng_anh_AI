from typing import List
from repositories.base_repository import BaseRepository
from models.quiz_models import AIInteractionLog

class AILogRepository(BaseRepository):

    def log_interaction(self, log: AIInteractionLog) -> int:
        sql = """
            INSERT INTO ai_interaction_logs (
                log_code, user_id, interaction_type, model_name, 
                prompt_text, raw_response, validation_status, latency_ms, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        safe_log_code = str(log.log_code or "")[:30]
        safe_model_name = str(log.model_name or "")[:50]
        params = (
            safe_log_code,
            log.user_id,
            log.interaction_type.value if hasattr(log.interaction_type, 'value') else str(log.interaction_type),
            safe_model_name,
            log.prompt_text,
            log.raw_response,
            log.validation_status.value if hasattr(log.validation_status, 'value') else str(log.validation_status),
            log.latency_ms,
            log.notes
        )
        return self.execute_write(sql, params, return_last_id=True)

    # Alias tương thích ngược
    save = log_interaction

    def get_logs_by_user(self, user_id: int, limit: int = 50) -> List[dict]:
        sql = "SELECT * FROM ai_interaction_logs WHERE user_id = %s ORDER BY created_at DESC LIMIT %s"
        return self.execute_query(sql, (user_id, limit))

    def get_logs_for_export(self, limit: int = 100) -> List[dict]:
        """
        Lấy danh sách nhật ký tương tác AI để xuất báo cáo kiểm chứng (Sản phẩm 3 - REQ-12).
        Xuất đầy đủ prompt, response, model, latency và validation_status.
        """
        sql = """
            SELECT 
                log_id, log_code, user_id, interaction_type, model_name,
                prompt_text, raw_response, validation_status, latency_ms, notes, created_at
            FROM ai_interaction_logs 
            ORDER BY created_at DESC 
            LIMIT %s
        """
        return self.execute_query(sql, (limit,))
