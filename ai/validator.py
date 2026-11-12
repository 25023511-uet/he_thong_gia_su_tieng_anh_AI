"""
AI Response Validator Module
Kiểm chứng tính toàn vẹn và hợp lệ của dữ liệu phản hồi từ LLM API:
1. Làm sạch định dạng Markdown / JSON
2. Kiểm tra tính hợp lệ của danh sách câu hỏi sinh ra (Schema Validation)
3. Chuyển đổi thành DTO phục vụ tầng Service
"""

import json
import re
from typing import Any, Dict, List, Optional

from models.dto import GeneratedQuestionDTO
from utils.exceptions import AIResponseFormatError


class AIResponseValidator:
    """
    Bộ kiểm tra và bóc tách dữ liệu phản hồi từ Generative AI.
    Đảm bảo dữ liệu từ AI luôn tuân thủ chuẩn cấu trúc trước khi lưu trữ hoặc sử dụng.
    """

    @staticmethod
    def clean_markdown_json(raw_text: str) -> str:
        """
        Bóc tách chuỗi JSON thuần túy, loại bỏ các khối markdown như ```json ... ```
        hoặc các ký tự khoảng trắng thừa trước và sau chuỗi.
        """
        if not raw_text:
            return ""

        text = raw_text.strip()

        # Loại bỏ các khối code block ```json ... ``` hoặc ``` ... ```
        pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            text = match.group(1).strip()

        return text

    @classmethod
    def validate_and_parse_questions(
        cls,
        raw_response: str,
        node_id: str,
        expected_count: Optional[int] = None,
    ) -> List[GeneratedQuestionDTO]:
        """
        Phân tích cú pháp chuỗi JSON phản hồi từ LLM, kiểm tra tính hợp lệ
        của từng trường dữ liệu và trả về danh sách GeneratedQuestionDTO.

        Ném ngoại lệ AIResponseFormatError nếu chuỗi JSON không hợp lệ
        hoặc thiếu trường bắt buộc.
        """
        cleaned_text = cls.clean_markdown_json(raw_response)

        if not cleaned_text:
            raise AIResponseFormatError(
                message="Phản hồi từ AI rỗng hoặc không chứa nội dung văn bản.",
                raw_response=raw_response,
            )

        try:
            parsed_data = json.loads(cleaned_text)
        except json.JSONDecodeError as exc:
            raise AIResponseFormatError(
                message=f"Dữ liệu từ AI không phải JSON hợp lệ: {str(exc)}",
                raw_response=raw_response,
            ) from exc

        # Nếu LLM trả về dict dạng {"questions": [...]} thay vì trực tiếp list
        if isinstance(parsed_data, dict):
            for key in ("questions", "data", "quiz", "items"):
                if key in parsed_data and isinstance(parsed_data[key], list):
                    parsed_data = parsed_data[key]
                    break

        if not isinstance(parsed_data, list):
            raise AIResponseFormatError(
                message=f"Dữ liệu JSON từ AI phải là một mảng (List) câu hỏi, nhận được: {type(parsed_data).__name__}",
                raw_response=raw_response,
            )

        if expected_count is not None and len(parsed_data) < expected_count:
            raise AIResponseFormatError(
                message=f"Số lượng câu hỏi sinh ra ({len(parsed_data)}) ít hơn số lượng yêu cầu ({expected_count}).",
                raw_response=raw_response,
            )

        valid_questions: List[GeneratedQuestionDTO] = []
        required_options = {"A", "B", "C", "D"}

        for idx, item in enumerate(parsed_data, start=1):
            if not isinstance(item, dict):
                raise AIResponseFormatError(
                    message=f"Phần tử câu hỏi thứ {idx} không phải là một Object hợp lệ.",
                    raw_response=raw_response,
                )

            # 1. Kiểm tra nội dung câu hỏi
            content = str(item.get("content", "")).strip()
            if not content:
                raise AIResponseFormatError(
                    message=f"Câu hỏi thứ {idx} thiếu nội dung (trường 'content').",
                    raw_response=raw_response,
                )

            # 2. Kiểm tra các lựa chọn options
            options_raw = item.get("options")
            if not isinstance(options_raw, dict):
                raise AIResponseFormatError(
                    message=f"Câu hỏi thứ {idx} thiếu danh sách phương án lựa chọn (trường 'options' phải là dict).",
                    raw_response=raw_response,
                )

            # Chuẩn hóa khóa về chữ in hoa: 'A', 'B', 'C', 'D'
            normalized_options: Dict[str, str] = {}
            for opt_key, opt_val in options_raw.items():
                k = str(opt_key).strip().upper()
                v = str(opt_val).strip()
                normalized_options[k] = v

            if set(normalized_options.keys()) != required_options:
                raise AIResponseFormatError(
                    message=f"Câu hỏi thứ {idx} không có đủ 4 lựa chọn A, B, C, D. Hiện có: {list(normalized_options.keys())}",
                    raw_response=raw_response,
                )

            for opt_k in ("A", "B", "C", "D"):
                if not normalized_options[opt_k]:
                    raise AIResponseFormatError(
                        message=f"Câu hỏi thứ {idx} có phương án [{opt_k}] bị rỗng.",
                        raw_response=raw_response,
                    )

            # 3. Kiểm tra đáp án đúng
            correct_opt = str(item.get("correct_option", "")).strip().upper()
            if correct_opt not in required_options:
                raise AIResponseFormatError(
                    message=f"Câu hỏi thứ {idx} có đáp án đúng không hợp lệ: '{correct_opt}'. Phải là A, B, C hoặc D.",
                    raw_response=raw_response,
                )

            # 4. Kiểm tra độ khó
            try:
                difficulty = int(item.get("difficulty", 1))
                difficulty = max(1, min(3, difficulty))  # Kẹp giá trị trong [1, 3]
            except (ValueError, TypeError):
                difficulty = 1

            # 5. Kiểm tra lời giải thích
            explanation = str(item.get("explanation", "")).strip()
            if not explanation:
                explanation = f"Đáp án chính xác là {correct_opt} theo quy tắc của chủ đề {node_id}."

            valid_questions.append(
                GeneratedQuestionDTO(
                    content=content,
                    options=normalized_options,
                    correct_option=correct_opt,
                    explanation=explanation,
                    difficulty=difficulty,
                )
            )

        return valid_questions

    @classmethod
    def parse_explanation_response(cls, raw_response: str) -> Dict[str, str]:
        """
        Bóc tách phản hồi giải thích lỗi sai từ AI (hỗ trợ cả JSON của Dify và Text Markdown).
        Trả về dictionary gồm:
        - 'error_type': Loại lỗi ngữ pháp (ví dụ: 'Thiếu -s/-es cho ngôi thứ ba số ít')
        - 'explanation': Nội dung phân tích lỗi sai
        - 'advice': Lời khuyên & mẹo ghi nhớ
        - 'formatted_text': Văn bản Markdown hoàn chỉnh để hiển thị trên giao diện
        """
        if not raw_response or not raw_response.strip():
            raise AIResponseFormatError(
                message="Nội dung giải thích từ AI rỗng.",
                raw_response=raw_response,
            )

        cleaned = cls.clean_markdown_json(raw_response.strip())

        # Thử parse JSON từ Dify (chứa error_type, explanation, advice)
        try:
            data = json.loads(cleaned)
            if isinstance(data, dict):
                error_type = str(data.get("error_type", "")).strip()
                explanation = str(data.get("explanation", "")).strip()
                advice = str(data.get("advice", "")).strip()

                parts = []
                if error_type:
                    parts.append(f"**🏷️ Phân loại lỗi sai:** {error_type}")
                if explanation:
                    parts.append(f"**📝 Chi tiết giải thích:**\n{explanation}")
                if advice:
                    parts.append(f"**💡 Lời khuyên & Mẹo ghi nhớ:**\n{advice}")

                formatted = "\n\n".join(parts) if parts else explanation or raw_response.strip()
                return {
                    "error_type": error_type,
                    "explanation": explanation,
                    "advice": advice,
                    "formatted_text": formatted,
                }
        except Exception:
            pass

        # Fallback nếu phản hồi là text thường (Gemini / OpenAI / Mock)
        return {
            "error_type": "",
            "explanation": raw_response.strip(),
            "advice": "",
            "formatted_text": raw_response.strip(),
        }

    @classmethod
    def validate_explanation(cls, raw_response: str) -> str:
        """
        Làm sạch và kiểm tra tính hợp lệ của văn bản giải thích lỗi sai.
        Tự động nhận diện JSON của Dify để format thành văn bản Markdown chuẩn cho UI.
        """
        parsed = cls.parse_explanation_response(raw_response)
        return parsed["formatted_text"]

    @classmethod
    def validate_read_aloud_feedback(cls, raw_response: str) -> Dict[str, Any]:
        """
        Kiểm chứng và phân tích phản hồi JSON từ LLM cho chế độ Read-Aloud.

        Returns:
            Dict chứa:
            - 'phonetic_tips': List các dict {expected_word, spoken_word, ipa_phonetic, tip}
            - 'general_actionable_tips': List các chuỗi lời khuyên chung
        """
        if not raw_response or not raw_response.strip():
            return {"phonetic_tips": [], "general_actionable_tips": []}

        cleaned_json = cls.clean_markdown_json(raw_response)
        try:
            data = json.loads(cleaned_json)
            if not isinstance(data, dict):
                return {"phonetic_tips": [], "general_actionable_tips": []}

            raw_phonetics = data.get("phonetic_tips", [])
            valid_phonetics = []
            if isinstance(raw_phonetics, list):
                for item in raw_phonetics:
                    if isinstance(item, dict):
                        valid_phonetics.append({
                            "expected_word": str(item.get("expected_word", "")).strip().lower(),
                            "spoken_word": str(item.get("spoken_word", "")).strip().lower(),
                            "ipa_phonetic": str(item.get("ipa_phonetic", "")).strip(),
                            "tip": str(item.get("tip", "")).strip(),
                        })

            raw_general = data.get("general_actionable_tips", [])
            valid_general = []
            if isinstance(raw_general, list):
                valid_general = [str(t).strip() for t in raw_general if str(t).strip()]

            return {
                "phonetic_tips": valid_phonetics,
                "general_actionable_tips": valid_general,
            }
        except (json.JSONDecodeError, Exception):
            # Fallback nếu LLM trả về văn bản tự do không đúng khuôn JSON
            return {
                "phonetic_tips": [],
                "general_actionable_tips": [raw_response.strip()] if raw_response.strip() else [],
            }

    @classmethod
    def validate_topic_feedback(cls, raw_response: str) -> Dict[str, Any]:
        """
        Kiểm chứng và phân tích phản hồi JSON từ LLM cho chế độ Luyện nói theo Chủ đề (Topic Speech).

        Returns:
            Dict chứa:
            - overall_score (float)
            - pronunciation_score (float)
            - fluency_score (float)
            - naturalness_score (float)
            - expression_improvements (List[Dict[str, str]])
            - native_full_response_rephrasing (str)
            - general_actionable_tips (List[str])
        """
        default_result = {
            "overall_score": 75.0,
            "pronunciation_score": 75.0,
            "fluency_score": 75.0,
            "naturalness_score": 75.0,
            "expression_improvements": [],
            "native_full_response_rephrasing": "",
            "general_actionable_tips": ["Hãy tiếp tục duy trì luyện tập nói mỗi ngày."],
        }

        if not raw_response or not raw_response.strip():
            return default_result

        cleaned_json = cls.clean_markdown_json(raw_response)
        try:
            data = json.loads(cleaned_json)
            if not isinstance(data, dict):
                return default_result

            # Trích xuất và giới hạn điểm số trong khoảng 0.0 - 100.0
            def _clean_score(key: str, default: float) -> float:
                try:
                    val = float(data.get(key, default))
                    return max(0.0, min(100.0, round(val, 1)))
                except (ValueError, TypeError):
                    return default

            overall = _clean_score("overall_score", 75.0)
            pron = _clean_score("pronunciation_score", overall)
            fluency = _clean_score("fluency_score", overall)
            naturalness = _clean_score("naturalness_score", overall)

            # Trích xuất expression_improvements
            raw_exprs = data.get("expression_improvements", [])
            valid_exprs = []
            if isinstance(raw_exprs, list):
                for item in raw_exprs:
                    if isinstance(item, dict) and "original_phrase" in item and "improved_phrase" in item:
                        valid_exprs.append({
                            "original_phrase": str(item.get("original_phrase", "")).strip(),
                            "improved_phrase": str(item.get("improved_phrase", "")).strip(),
                            "explanation": str(item.get("explanation", "")).strip(),
                        })

            # Trích xuất rephrasing
            rephrasing = str(data.get("native_full_response_rephrasing", "")).strip()

            # Trích xuất tips
            raw_tips = data.get("general_actionable_tips", [])
            valid_tips = []
            if isinstance(raw_tips, list):
                valid_tips = [str(t).strip() for t in raw_tips if str(t).strip()]
            if not valid_tips:
                valid_tips = ["Hãy tiếp tục duy trì phản xạ tự nhiên khi nói tiếng Anh."]

            return {
                "overall_score": overall,
                "pronunciation_score": pron,
                "fluency_score": fluency,
                "naturalness_score": naturalness,
                "expression_improvements": valid_exprs,
                "native_full_response_rephrasing": rephrasing,
                "general_actionable_tips": valid_tips,
            }
        except (json.JSONDecodeError, Exception):
            return default_result

