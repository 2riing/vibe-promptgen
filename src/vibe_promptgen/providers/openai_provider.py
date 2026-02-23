"""OpenAI LLM Provider."""

from __future__ import annotations

from vibe_promptgen.providers.base import BaseLLMProvider, LLMResponse


class OpenAIProvider(BaseLLMProvider):

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def default_model(self) -> str:
        return "gpt-4o"

    def call(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError(
                "openai 패키지가 설치되지 않았습니다. "
                "pip install 'vibe-promptgen[llm]' 또는 pip install openai"
            )

        client = OpenAI(api_key=self.api_key)
        response = client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        choice = response.choices[0]
        usage = response.usage

        return LLMResponse(
            content=choice.message.content or "",
            model=response.model,
            input_tokens=usage.prompt_tokens if usage else None,
            output_tokens=usage.completion_tokens if usage else None,
        )

    def build_payload(self, system_prompt: str, user_prompt: str) -> dict:
        base = super().build_payload(system_prompt, user_prompt)
        base["messages"] = [
            {"role": "system", "content": system_prompt[:200] + "..."},
            {"role": "user", "content": user_prompt[:200] + "..."},
        ]
        return base
