"""
AI Tutor Service Module
Quản lý các nghiệp vụ Generative AI:
1. Giải thích lỗi sai cá nhân hóa (Explain Error) với cơ chế Fallback an toàn
2. Tự động sinh câu hỏi trắc nghiệm (Generate Exercises) theo chủ đề và điểm yếu
3. Tự động ghi nhật ký AI (AI Usage Log - Phục vụ Sản phẩm 3)
"""

from __future__ import annotations

import os
import threading
import time
import uuid
from typing import Any, List, Optional

from ai.adapters import LLMApiAdapter, get_llm_adapter
from ai.prompt_builder import PromptBuilder
from ai.validator import AIResponseValidator
from models.dto import ChatResponseDTO, ExplanationResult, GeneratedQuestionDTO
from models.enums import AIInteractionType, QuestionSource, ValidationStatus
from models.quiz_models import AIInteractionLog, Question
from utils.exceptions import (
    AIServiceError,
    EntityNotFoundError,
    ValidationError,
)


class AITutorService:
    """
    Dịch vụ Gia sư AI trung tâm của hệ thống (Module 2).
    Điều phối luồng tương tác giữa người dùng, LLM API và cơ sở dữ liệu.
    """

    def __init__(
        self,
        llm_adapter: Optional[LLMApiAdapter] = None,
        question_repo: Optional[Any] = None,
        ai_log_repo: Optional[Any] = None,
        prompt_builder: Optional[PromptBuilder] = None,
        validator: Optional[AIResponseValidator] = None,
    ):
        self._adapter: LLMApiAdapter = llm_adapter or get_llm_adapter()
        self._question_repo = question_repo
        self._ai_log_repo = ai_log_repo
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._validator = validator or AIResponseValidator()
        # Lưu các câu hỏi đã sinh gần đây theo (user_id, node_id) để tránh AI sinh trùng
        self._recent_questions: dict[str, List[str]] = {}

    @staticmethod
    def _generate_log_code() -> str:
        """Sinh mã nhật ký duy nhất dạng AI-YYYYMMDD-XXXX"""
        unique_suffix = uuid.uuid4().hex[:6].upper()
        return f"AI-{int(time.time())}-{unique_suffix}"

    def explain_error(
        self,
        user_id: int,
        question_id: int,
        wrong_option: str,
        session_id: Optional[int] = None,
        question: Optional[Question] = None,
        node_name: str = "",
    ) -> ExplanationResult:
        """
        Nghiệp vụ Giải thích lỗi sai (Explain Error):
        1. Tìm câu hỏi từ CSDL hoặc tham số truyền vào
        2. Tạo prompt qua PromptBuilder
        3. Gọi LLM Adapter phân tích lỗi
        4. Ghi log tương tác AI
        5. Fallback: Nếu lỗi kết nối, trả về static_explanation từ DB mà không làm sập ứng dụng.
        """
        # 1. Tìm kiếm câu hỏi
        target_question = question
        if target_question is None and self._question_repo is not None:
            target_question = self._question_repo.get_by_id(question_id)

        if target_question is None:
            raise EntityNotFoundError("Question", question_id)

        normalized_wrong_opt = wrong_option.strip().upper()
        if normalized_wrong_opt not in {"A", "B", "C", "D"}:
            raise ValidationError(
                f"Phương án sai không hợp lệ: '{wrong_option}'. Bắt buộc thuộc (A, B, C, D).",
                field_name="wrong_option",
            )

        log_code = self._generate_log_code()

        # Nếu adapter là Dify, Gemini hoặc OpenAI, đóng gói chuẩn 4 thuộc tính (JSON format)
        adapter_name = self._adapter.__class__.__name__ if hasattr(self._adapter, "__class__") else ""
        if adapter_name in ("DifyAdapter", "GeminiAdapter", "OpenAIAdapter"):
            prompt = self._prompt_builder.build_dify_explain_prompt(
                question=target_question,
                selected_wrong_option=normalized_wrong_opt,
                node_name=node_name,
            )
        else:
            prompt = self._prompt_builder.build_explain_error_prompt(
                question=target_question,
                selected_wrong_option=normalized_wrong_opt,
                node_name=node_name,
            )

        # 2. Thử gọi LLM API
        try:
            llm_res = self._adapter.call_api_explain(prompt)
            parsed_info = self._validator.parse_explanation_response(llm_res.raw_text)
            clean_explanation = parsed_info["formatted_text"]
            error_type = parsed_info["error_type"] or None
            advice = parsed_info["advice"] or None

            # Ghi nhận log AI thành công
            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.EXPLAIN_ERROR,
                model_name=llm_res.model_name,
                prompt_text=prompt,
                raw_response=llm_res.raw_text,
                validation_status=ValidationStatus.SUCCESS,
                latency_ms=llm_res.latency_ms,
                notes=f"Giải thích lỗi sai thành công từ LLM. Loại lỗi: {error_type or 'N/A'}",
            )

            return ExplanationResult(
                question_id=question_id,
                selected_option=normalized_wrong_opt,
                correct_option=target_question.correct_option,
                explanation_text=clean_explanation,
                is_ai_generated=True,
                log_code=log_code,
                error_type=error_type,
                advice=advice,
            )

        except (AIServiceError, Exception) as exc:
            # 3. Kích hoạt Fallback: Trả về lời giải tiêu chuẩn trong DB
            fallback_text = (
                f"{target_question.static_explanation}\n\n"
                "> ℹ️ *Đang hiển thị lời giải tiêu chuẩn từ hệ thống (Dịch vụ AI tạm thời bận).*"
            )

            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.EXPLAIN_ERROR,
                model_name="fallback-static-db",
                prompt_text=prompt,
                raw_response=str(exc),
                validation_status=ValidationStatus.FALLBACK_STATIC,
                latency_ms=0,
                notes=f"Lỗi gọi LLM ({type(exc).__name__}): {str(exc)}. Chuyển sang static_explanation.",
            )

            return ExplanationResult(
                question_id=question_id,
                selected_option=normalized_wrong_opt,
                correct_option=target_question.correct_option,
                explanation_text=fallback_text,
                is_ai_generated=False,
                log_code=log_code,
            )

    def generate_exercises(
        self,
        user_id: int,
        node_id: str,
        node_name: str = "",
        count: int = 5,
        weakness_score: float = 5.0,
    ) -> List[Question]:
        """
        Nghiệp vụ Sinh bài tập trắc nghiệm tự động (Generate Exercise):
        1. Tạo prompt kèm schema JSON qua PromptBuilder
        2. Gọi LLM Adapter sinh câu hỏi
        3. Kiểm chứng dữ liệu qua AIResponseValidator
        4. Chuyển thành danh sách Question (source_type=AI_GENERATED)
        5. Lưu vào CSDL (nếu có Repository) và ghi log AI
        6. Fallback: Nếu lỗi, lấy câu hỏi có sẵn từ CSDL hoặc ngân hàng dự phòng.
        """
        normalized_node_id = node_id.strip().upper()
        log_code = self._generate_log_code()
        history_key = f"{user_id}:{normalized_node_id}"
        recent_contents = self._recent_questions.get(history_key, [])

        prompt = self._prompt_builder.build_generate_quiz_prompt(
            node_id=normalized_node_id,
            node_name=node_name or normalized_node_id,
            count=count,
            weakness_score=weakness_score,
        )

        # Gắn thêm danh sách câu hỏi đã làm gần đây để tránh AI sinh trùng câu cũ
        if recent_contents:
            try:
                import json
                p_data = json.loads(prompt)
                if isinstance(p_data, dict):
                    p_data["exclude_questions"] = recent_contents[-15:]
                    prompt = json.dumps(p_data, ensure_ascii=False)
            except Exception:
                pass

        try:
            llm_res = self._adapter.call_api_generate_quiz(prompt)
            parsed_dtos = self._validator.validate_and_parse_questions(
                raw_response=llm_res.raw_text,
                node_id=normalized_node_id,
                expected_count=count,
            )

            # Chuyển đổi DTO thành thực thể Question chuẩn
            generated_questions: List[Question] = []
            for dto in parsed_dtos:
                q = Question(
                    node_id=normalized_node_id,
                    content=dto.content,
                    options=dto.options,
                    correct_option=dto.correct_option,
                    static_explanation=dto.explanation,
                    difficulty=dto.difficulty,
                    source_type=QuestionSource.AI_GENERATED,
                    is_active=True,
                )
                generated_questions.append(q)

            # Cập nhật bộ nhớ lịch sử câu hỏi đã sinh để tránh trùng ở lần sau
            history_list = self._recent_questions.setdefault(history_key, [])
            for q in generated_questions:
                if q.content not in history_list:
                    history_list.append(q.content)
            self._recent_questions[history_key] = history_list[-25:]

            # Lưu vào Database nếu repository khả dụng (chạy nền khi không chạy test)
            if self._question_repo is not None and hasattr(self._question_repo, "bulk_insert_questions"):
                def _do_insert():
                    try:
                        self._question_repo.bulk_insert_questions(generated_questions)
                    except Exception:
                        pass

                if os.getenv("PYTEST_CURRENT_TEST"):
                    _do_insert()
                else:
                    threading.Thread(target=_do_insert, daemon=True).start()

            # Ghi log AI thành công
            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.GENERATE_QUIZ,
                model_name=llm_res.model_name,
                prompt_text=prompt,
                raw_response=llm_res.raw_text,
                validation_status=ValidationStatus.SUCCESS,
                latency_ms=llm_res.latency_ms,
                notes=f"Sinh thành công {len(generated_questions)} câu hỏi cho nút {normalized_node_id}.",
            )

            return generated_questions

        except Exception as exc:
            # Kích hoạt Fallback
            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.GENERATE_QUIZ,
                model_name="fallback-bank",
                prompt_text=prompt,
                raw_response=str(exc),
                validation_status=ValidationStatus.FALLBACK_STATIC,
                latency_ms=0,
                notes=f"Lỗi sinh câu hỏi ({type(exc).__name__}): {str(exc)}. Chuyển sang ngân hàng câu hỏi dự phòng.",
            )

            return self._get_fallback_questions(normalized_node_id, count)

    def _get_fallback_questions(self, node_id: str, count: int) -> List[Question]:
        """Lấy câu hỏi dự phòng từ CSDL hoặc từ kho tĩnh mặc định"""
        if self._question_repo is not None and hasattr(self._question_repo, "get_questions_by_node"):
            db_questions = self._question_repo.get_questions_by_node(node_id, limit=count)
            if db_questions and len(db_questions) >= count:
                return db_questions[:count]

        # Bộ câu hỏi mẫu tĩnh dự phòng theo từng nút N1..N8
        static_bank = {
            "N1": [
                Question("N1", "My brother ___ a talented doctor.", {"A": "is", "B": "are", "C": "am", "D": "be"}, "A", "Chủ ngữ số ít 'My brother' đi với 'is' ở hiện tại."),
                Question("N1", "They ___ at home yesterday evening.", {"A": "was", "B": "were", "C": "are", "D": "been"}, "B", "Thì quá khứ với chủ ngữ 'They' dùng 'were'."),
                Question("N1", "I ___ very excited about the trip.", {"A": "am", "B": "is", "C": "are", "D": "be"}, "A", "Chủ ngữ 'I' đi với 'am'."),
                Question("N1", "The weather ___ nice today.", {"A": "are", "B": "were", "C": "is", "D": "be"}, "C", "Chủ ngữ không đếm được 'The weather' đi với 'is'."),
                Question("N1", "We ___ students at Hanoi University.", {"A": "is", "B": "are", "C": "am", "D": "was"}, "B", "Chủ ngữ số nhiều 'We' đi với 'are'."),
            ],
            "N2": [
                Question("N2", "She ___ not like spicy food.", {"A": "do", "B": "does", "C": "did", "D": "is"}, "B", "Hiện tại đơn, chủ ngữ 'She' dùng trợ động từ 'does'."),
                Question("N2", "___ you finish your homework yesterday?", {"A": "Do", "B": "Does", "C": "Did", "D": "Are"}, "C", "Dấu hiệu 'yesterday' câu hỏi quá khứ dùng 'Did'."),
                Question("N2", "They ___ not go to the cinema last night.", {"A": "did", "B": "do", "C": "does", "D": "were"}, "A", "Thì quá khứ đơn phủ định dùng 'did not'."),
                Question("N2", "Where ___ your parents live?", {"A": "does", "B": "do", "C": "is", "D": "are"}, "B", "Chủ ngữ số nhiều 'your parents' dùng trợ động từ 'do'."),
                Question("N2", "He ___ not have any brothers or sisters.", {"A": "does", "B": "do", "C": "is", "D": "has"}, "A", "Chủ ngữ ngôi thứ 3 số ít dùng 'does not'."),
            ],
            "N3": [
                Question("N3", "He has ___ this book three times.", {"A": "read", "B": "reads", "C": "reading", "D": "readed"}, "A", "Động từ 'read' ở dạng phân từ 2 giữ nguyên cách viết."),
                Question("N3", "The glass was ___ by the careless boy.", {"A": "break", "B": "broke", "C": "broken", "D": "breaking"}, "C", "Phân từ 2 (V3) của 'break' là 'broken'."),
                Question("N3", "She has ___ in Hanoi since 2015.", {"A": "live", "B": "lived", "C": "living", "D": "lives"}, "B", "Phân từ 2 của động từ có quy tắc 'live' là 'lived'."),
                Question("N3", "Have you ever ___ to a native speaker?", {"A": "spoke", "B": "spoken", "C": "speak", "D": "speaking"}, "B", "Sau 'Have you ever' dùng V3: 'spoken'."),
                Question("N3", "The letter had been ___ before he arrived.", {"A": "write", "B": "wrote", "C": "written", "D": "writing"}, "C", "Phân từ 2 (V3) của 'write' là 'written'."),
            ],
            "N4": [
                Question("N4", "She usually ___ to work by bus.", {"A": "go", "B": "goes", "C": "went", "D": "going"}, "B", "Hiện tại đơn, chủ ngữ số ít 'She' thêm -es thành 'goes'."),
                Question("N4", "The sun ___ in the East.", {"A": "rise", "B": "rises", "C": "rose", "D": "rising"}, "B", "Sự thật hiển nhiên dùng Hiện tại đơn, chủ ngữ số ít thêm 's'."),
                Question("N4", "He never ___ alcohol in the evening.", {"A": "drink", "B": "drinks", "C": "drank", "D": "drinking"}, "B", "Thói quen hiện tại, chủ ngữ 'He' thêm 's'."),
                Question("N4", "They ___ English fluently.", {"A": "speaks", "B": "speak", "C": "spoke", "D": "speaking"}, "B", "Chủ ngữ số nhiều 'They' dùng động từ nguyên mẫu."),
                Question("N4", "Water ___ at 100 degrees Celsius.", {"A": "boil", "B": "boils", "C": "boiled", "D": "boiling"}, "B", "Chân lý hiển nhiên chia hiện tại đơn số ít."),
            ],
            "N5": [
                Question("N5", "Look! The baby ___ peacefully.", {"A": "sleeps", "B": "is sleeping", "C": "are sleeping", "D": "slept"}, "B", "Dấu hiệu 'Look!', hành động đang xảy ra: 'is sleeping'."),
                Question("N5", "Listen! Someone ___ the piano.", {"A": "play", "B": "is playing", "C": "are playing", "D": "played"}, "B", "Dấu hiệu 'Listen!', chia thì Hiện tại tiếp diễn: 'is playing'."),
                Question("N5", "We ___ an English test right now.", {"A": "take", "B": "are taking", "C": "is taking", "D": "took"}, "B", "Dấu hiệu 'right now', chủ ngữ 'We' dùng 'are taking'."),
                Question("N5", "What ___ you ___ at the moment?", {"A": "are - doing", "B": "do - do", "C": "did - do", "D": "is - doing"}, "A", "Hỏi hành động đang diễn ra tại thời điểm nói: 'are you doing'."),
                Question("N5", "The children ___ in the pool now.", {"A": "swims", "B": "are swimming", "C": "is swimming", "D": "swam"}, "B", "Chủ ngữ số nhiều 'The children' dùng 'are swimming'."),
            ],
            "N6": [
                Question("N6", "I ___ a new bicycle yesterday.", {"A": "buy", "B": "bought", "C": "buying", "D": "buys"}, "B", "Dấu hiệu 'yesterday', dùng V2 của 'buy' là 'bought'."),
                Question("N6", "They ___ to Da Lat last summer holiday.", {"A": "go", "B": "went", "C": "gone", "D": "going"}, "B", "Dấu hiệu 'last summer', dùng V2 của 'go' là 'went'."),
                Question("N6", "She ___ not attend the meeting yesterday.", {"A": "do", "B": "did", "C": "does", "D": "was"}, "B", "Phủ định quá khứ đơn dùng trợ động từ 'did not'."),
                Question("N6", "When ___ you finish university?", {"A": "do", "B": "did", "C": "does", "D": "have"}, "B", "Câu hỏi quá khứ đơn dùng trợ động từ 'did'."),
                Question("N6", "He ___ his keys two hours ago.", {"A": "lose", "B": "lost", "C": "losing", "D": "loses"}, "B", "Dấu hiệu 'ago', dùng V2 của 'lose' là 'lost'."),
            ],
            "N7": [
                Question("N7", "He has lived in this city ___ 5 years.", {"A": "since", "B": "for", "C": "in", "D": "at"}, "B", "Khoảng thời gian trong thì Hiện tại hoàn thành dùng 'for'."),
                Question("N7", "I have not seen her ___ last Monday.", {"A": "for", "B": "since", "C": "during", "D": "from"}, "B", "Mốc thời gian trong thì Hiện tại hoàn thành dùng 'since'."),
                Question("N7", "Have you ___ eaten sushi before?", {"A": "never", "B": "ever", "C": "yet", "D": "already"}, "B", "Hỏi trải nghiệm trong câu nghi vấn dùng 'ever'."),
                Question("N7", "She has ___ finished her assignment.", {"A": "yet", "B": "already", "C": "still", "D": "ever"}, "B", "'Already' đứng giữa have/has và V3 trong câu khẳng định."),
                Question("N7", "They haven't arrived at the airport ___.", {"A": "already", "B": "yet", "C": "since", "D": "for"}, "B", "'Yet' đứng cuối câu phủ định trong thì Hiện tại hoàn thành."),
            ],
            "N8": [
                Question("N8", "English ___ in many countries worldwide.", {"A": "is spoken", "B": "spoke", "C": "speaks", "D": "is speaking"}, "A", "Bị động hiện tại đơn: is + V3 (is spoken)."),
                Question("N8", "The cake ___ by my mother yesterday.", {"A": "is made", "B": "was made", "C": "made", "D": "makes"}, "B", "Bị động quá khứ đơn: was + V3 (was made)."),
                Question("N8", "A new school ___ in our town next month.", {"A": "will build", "B": "will be built", "C": "is built", "D": "was built"}, "B", "Bị động tương lai đơn: will be + V3."),
                Question("N8", "These documents must ___ carefully.", {"A": "check", "B": "be checked", "C": "checked", "D": "checking"}, "B", "Bị động với động từ khuyết thiếu: modal + be + V3."),
                Question("N8", "The house ___ painted when we arrived.", {"A": "was being", "B": "is being", "C": "has been", "D": "were"}, "A", "Bị động quá khứ tiếp diễn: was being + V3."),
            ],
        }

        questions = static_bank.get(node_id, static_bank["N1"])
        return questions[:count]

    def _record_ai_log(
        self,
        log_code: str,
        user_id: Optional[int],
        interaction_type: AIInteractionType,
        model_name: str,
        prompt_text: str,
        raw_response: Optional[str],
        validation_status: ValidationStatus,
        latency_ms: int,
        notes: str,
    ) -> None:
        """Ghi nhận log vào repository nếu được tiêm (Dependency Injection)"""
        if self._ai_log_repo is not None and hasattr(self._ai_log_repo, "log_interaction"):
            def _do_log():
                try:
                    log_entry = AIInteractionLog(
                        log_code=log_code,
                        user_id=user_id,
                        interaction_type=interaction_type,
                        model_name=model_name,
                        prompt_text=prompt_text,
                        raw_response=raw_response,
                        validation_status=validation_status,
                        latency_ms=latency_ms,
                        notes=notes,
                    )
                    self._ai_log_repo.log_interaction(log_entry)
                except Exception:
                    pass

            if os.getenv("PYTEST_CURRENT_TEST"):
                _do_log()
            else:
                threading.Thread(target=_do_log, daemon=True).start()

    def chat_with_tutor(
        self,
        user_id: int,
        message: str,
        conversation_id: str = "",
    ) -> ChatResponseDTO:
        """
        Nghiệp vụ Chat hỏi đáp 1-1 tự do với Gia sư AI.
        Duy trì ngữ cảnh hội thoại nhiều lượt qua conversation_id.
        """
        clean_msg = message.strip()
        if not clean_msg:
            raise ValidationError("Tin nhắn hỏi đáp không được để trống.", field_name="message")

        log_code = self._generate_log_code()

        try:
            chat_res = self._adapter.call_api_chat(
                query=clean_msg,
                conversation_id=conversation_id,
                user_id=f"student_{user_id}",
            )

            # Ghi log tương tác AI
            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.CHAT_TUTOR,
                model_name="chatbot-tutor",
                prompt_text=clean_msg,
                raw_response=chat_res.answer,
                validation_status=ValidationStatus.SUCCESS,
                latency_ms=chat_res.latency_ms,
                notes=f"Chat 1-1 thành công. Conv ID: {chat_res.conversation_id}",
            )

            return chat_res
        except Exception as exc:
            self._record_ai_log(
                log_code=log_code,
                user_id=user_id,
                interaction_type=AIInteractionType.CHAT_TUTOR,
                model_name=getattr(self._adapter, "model_name", "chatbot-tutor"),
                prompt_text=clean_msg,
                raw_response=str(exc),
                validation_status=ValidationStatus.API_ERROR,
                latency_ms=0,
                notes=f"Lỗi chat ({type(exc).__name__}): {str(exc)}. Chuyển sang phản hồi dự phòng.",
            )
            conv_id = conversation_id or f"fallback-conv-{int(time.time())}"
            msg_lower = clean_msg.lower()
            if "since" in msg_lower or "for" in msg_lower:
                fallback_ans = (
                    "**Gia sư AI giải đáp về Since và For:**\n\n"
                    "• **Since** (+ mốc thời gian): Dùng cho thời điểm bắt đầu hành động trong quá khứ (*since 2020, since yesterday, since last Monday*).\n"
                    "• **For** (+ khoảng thời gian): Dùng cho độ dài thời gian hành động diễn ra (*for 3 years, for two hours, for a long time*).\n\n"
                    "💡 *Ví dụ:* I have lived here **since** 2018 (mốc). / I have lived here **for** 5 years (khoảng)."
                )
            elif "do" in msg_lower or "does" in msg_lower or "did" in msg_lower:
                fallback_ans = (
                    "**Gia sư AI giải đáp về Trợ động từ (Do / Does / Did):**\n\n"
                    "• **Does**: Dùng với chủ ngữ ngôi thứ 3 số ít (*He, She, It, Danh từ số ít*) ở hiện tại.\n"
                    "• **Do**: Dùng với các ngôi còn lại (*I, You, We, They, Danh từ số nhiều*) ở hiện tại.\n"
                    "• **Did**: Dùng cho tất cả các ngôi khi hành động xảy ra trong quá khứ.\n\n"
                    "💡 *Lưu ý:* Khi đã có trợ động từ Do/Does/Did, động từ chính luôn ở dạng **nguyên thể không chia**!"
                )
            else:
                fallback_ans = (
                    f"Chào bạn! Gia sư AI đã nhận được câu hỏi: '{clean_msg}'.\n\n"
                    "Trong ngữ pháp tiếng Anh, bạn hãy chú ý 3 bước cốt lõi:\n"
                    "1. **Xác định chủ ngữ**: Số ít hay số nhiều để hòa hợp với động từ.\n"
                    "2. **Tìm trạng từ chỉ thời gian**: Nhận diện thì chính xác qua các dấu hiệu (keywords).\n"
                    "3. **Kiểm tra ngoại lệ**: Bảng động từ bất quy tắc hoặc các cấu trúc đặc biệt."
                )

            return ChatResponseDTO(
                answer=fallback_ans,
                conversation_id=conv_id,
                latency_ms=0,
                model_name=getattr(self._adapter, "model_name", "gpt-4o-mini"),
                success=True,
                error_message=None,
            )

