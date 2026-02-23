"""LLM Provider 추상 인터페이스."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMResponse:
    content: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None

    @property
    def total_tokens(self) -> int | None:
        if self.input_tokens is not None and self.output_tokens is not None:
            return self.input_tokens + self.output_tokens
        return None


class BaseLLMProvider(ABC):
    """LLM Provider 기본 클래스."""

    def __init__(self, api_key: str, model: str | None = None,
                 temperature: float = 0.2, max_tokens: int = 4000):
        self.api_key = api_key
        self.model = model or self.default_model
        self.temperature = temperature
        self.max_tokens = max_tokens

    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...

    @property
    @abstractmethod
    def default_model(self) -> str:
        ...

    @abstractmethod
    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """LLM을 호출하여 응답을 반환한다."""
        ...

    def build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        """dry-run용: 실제 호출 없이 요청 payload를 반환한다."""
        return {
            "provider": self.provider_name,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "system_prompt_length": len(system_prompt),
            "user_prompt_length": len(user_prompt),
        }
