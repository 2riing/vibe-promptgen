"""LLM을 사용한 문서 초안 생성 (opt-in)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from vibe_promptgen.providers.base import BaseLLMProvider, LLMResponse
from vibe_promptgen.providers.openai_provider import OpenAIProvider
from vibe_promptgen.providers.anthropic_provider import AnthropicProvider
from vibe_promptgen.history import HistoryDB
from vibe_promptgen.config import resolve_api_key, mask_key

# 섹션 17: 시스템 프롬프트 (LLM에 보내는 래퍼)
SYSTEM_PROMPT = """\
당신은 소프트웨어 개발 프로세스 전문가입니다.
사용자가 제공하는 프롬프트를 바탕으로 **개발 프로세스 정의서** 문서 초안을 작성합니다.

## 출력 규칙
- 출력 형식: Markdown
- 구조: 1페이지 요약 → 본문 프로세스 → 부록/템플릿 → 결정 필요 목록
- 누락된 입력은 가정하지 말고 **"[결정 필요]"** 로 표기
- 장황한 설명 금지, **실행 가능한 체크리스트** 중심
- 각 섹션은 명확한 담당자/기한/완료 조건을 포함
"""


@dataclass
class DraftResult:
    content: str
    model: str
    provider: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    dry_run_payload: dict | None = None


def _create_provider(
    provider_name: str,
    api_key: str,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 4000,
) -> BaseLLMProvider:
    """provider 이름으로 적절한 Provider 인스턴스를 생성한다."""
    if provider_name == "openai":
        return OpenAIProvider(api_key=api_key, model=model,
                              temperature=temperature, max_tokens=max_tokens)
    elif provider_name == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model,
                                 temperature=temperature, max_tokens=max_tokens)
    else:
        raise ValueError(f"지원하지 않는 provider: {provider_name}")


def draft(
    *,
    prompt_text: str,
    provider_name: str,
    api_key: str | None = None,
    cli_key: str | None = None,
    key_env: str | None = None,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 4000,
    dry_run: bool = False,
    save_history: bool = False,
    store_prompt: bool = False,
    store_output: bool = False,
    out_path: str | None = None,
) -> DraftResult:
    """LLM을 호출하여 문서 초안을 생성한다.

    Args:
        prompt_text: generate에서 생성된 프롬프트 텍스트
        provider_name: "openai" 또는 "anthropic"
        api_key: 직접 전달된 API key
        cli_key: CLI --api-key 인자
        key_env: 환경변수 이름
        model: 모델명
        temperature: 온도
        max_tokens: 최대 토큰
        dry_run: True이면 payload만 출력, 호출 X
        save_history: DB에 기록 여부
        store_prompt: 프롬프트 원문 저장 여부
        store_output: 응답 원문 저장 여부
        out_path: 출력 파일 경로
    """
    # API key 해석
    resolved_key = api_key or resolve_api_key(provider_name, cli_key, key_env)

    # dry-run은 key 없이도 동작
    if dry_run:
        provider = _create_provider(
            provider_name, resolved_key or "DRY_RUN_NO_KEY", model, temperature, max_tokens
        )
        payload = provider.build_payload(SYSTEM_PROMPT, prompt_text)
        return DraftResult(
            content="",
            model=provider.model,
            provider=provider_name,
            dry_run_payload=payload,
        )

    if not resolved_key:
        raise ValueError(
            f"API key를 찾을 수 없습니다. "
            f"환경변수({key_env or ('OPENAI_API_KEY' if provider_name == 'openai' else 'ANTHROPIC_API_KEY')}) "
            f"또는 --api-key를 확인하세요."
        )

    provider = _create_provider(
        provider_name, resolved_key, model, temperature, max_tokens
    )

    # LLM 호출
    try:
        response = provider.call(SYSTEM_PROMPT, prompt_text)
    except Exception as e:
        # 섹션 18: 모델 호출 실패 시에도 generate 결과는 남아야 함
        raise RuntimeError(
            f"LLM 호출 실패 ({provider_name}/{provider.model}): {e}\n"
            f"조치: API key, 네트워크, 모델명을 확인하세요. "
            f"generate 결과는 별도로 저장되어 있습니다."
        ) from e

    result = DraftResult(
        content=response.content,
        model=response.model,
        provider=provider_name,
        input_tokens=response.input_tokens,
        output_tokens=response.output_tokens,
    )

    # 파일 저장
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(response.content, encoding="utf-8")

    # DB 기록
    if save_history:
        db = HistoryDB()
        try:
            db.record(
                provider=provider_name,
                model=response.model,
                prompt_text=prompt_text,
                output_path=out_path,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                store_prompt=store_prompt,
                store_output=store_output,
                output_text=response.content if store_output else None,
            )
        finally:
            db.close()

    return result
