"""Anthropic LLM Provider."""

from __future__ import annotations

from vibe_promptgen.providers.base import BaseLLMProvider, LLMResponse


class AnthropicProvider(BaseLLMProvider):

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def default_model(self) -> str:
        return "claude-sonnet-4-20250514"

    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "anthropic 패키지가 설치되지 않았습니다. "
                "pip install 'vibe-promptgen[llm]' 또는 pip install anthropic"
            )

        client = Anthropic(api_key=self.api_key)
        response = client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=system_prompt,
            messages=[
                {"role": "user", "content": user_prompt},
            ],
        )

        content_text = ""
        for block in response.content:
            if block.type == "text":
                content_text += block.text

        return LLMResponse(
            content=content_text,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )

    def build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        base = super().build_payload(system_prompt, user_prompt)
        base["system"] = system_prompt[:200] + "..."
        base["messages"] = [
            {"role": "user", "content": user_prompt[:200] + "..."},
        ]
        return base
