"""
AI Package: Tầng tích hợp Generative AI và Mô hình Ngôn ngữ Lớn (LLM).
"""

from ai.adapters import (
    GeminiAdapter,
    LLMApiAdapter,
    MockLLMAdapter,
    OpenAIAdapter,
    get_llm_adapter,
)
from ai.prompt_builder import PromptBuilder
from ai.validator import AIResponseValidator

__all__ = [
    "LLMApiAdapter",
    "GeminiAdapter",
    "OpenAIAdapter",
    "MockLLMAdapter",
    "get_llm_adapter",
    "PromptBuilder",
    "AIResponseValidator",
]

