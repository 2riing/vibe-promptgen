"""입력 데이터 검증."""

from __future__ import annotations

from typing import Any

from vibe_promptgen.models import REQUIRED_FIELDS, ALL_FIELDS, ValidationResult


def _get_nested(data: dict, path: str) -> Any:
    """'section.field' 경로로 중첩 dict 값을 가져온다."""
    keys = path.split(".")
    current = data
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def validate_input(data: dict, *, check_llm: bool = False,
                   provider: str | None = None,
                   model: str | None = None,
                   api_key: str | None = None) -> ValidationResult:
    """입력 데이터를 검증한다.

    Args:
        data: 병합된 입력 데이터
        check_llm: LLM 관련 검증도 수행할지 여부
        provider: LLM provider 이름
        model: LLM model 이름
        api_key: API key (존재 여부만 체크)

    Returns:
        ValidationResult with errors and warnings
    """
    result = ValidationResult()

    # 1. 필수 필드 검증 (에러)
    for field_path, rules in REQUIRED_FIELDS.items():
        value = _get_nested(data, field_path)
        field_type = rules["type"]

        # 존재 여부
        if value is None or (isinstance(value, str) and not value.strip()):
            result.add_error(field_path, "필수 입력이 누락되었습니다.")
            continue

        # 타입 검증
        if field_type == "str" and not isinstance(value, str):
            result.add_error(field_path, f"문자열이어야 합니다. (현재: {type(value).__name__})")
            continue

        if field_type == "list":
            if not isinstance(value, list):
                result.add_error(field_path, f"리스트여야 합니다. (현재: {type(value).__name__})")
                continue
            min_len = rules.get("min_len", 0)
            if len(value) < min_len:
                result.add_error(field_path, f"최소 {min_len}개 항목이 필요합니다. (현재: {len(value)}개)")
                continue
            # must_contain 체크
            must = rules.get("must_contain")
            if must and must not in value:
                result.add_error(field_path, f"'{must}' 항목이 포함되어야 합니다.")

        if field_type == "str_or_list":
            if not isinstance(value, (str, list)):
                result.add_error(field_path, f"문자열 또는 리스트여야 합니다. (현재: {type(value).__name__})")
                continue
            if isinstance(value, str) and not value.strip():
                result.add_error(field_path, "빈 값입니다.")
            elif isinstance(value, list) and len(value) == 0:
                result.add_error(field_path, "빈 리스트입니다.")

    # 2. 비필수 필드 경고 (누락 시)
    for field_path in ALL_FIELDS:
        if field_path in REQUIRED_FIELDS:
            continue
        value = _get_nested(data, field_path)
        if value is None or (isinstance(value, str) and not value.strip()) or (isinstance(value, list) and len(value) == 0):
            result.add_warning(field_path, "입력되지 않았습니다. 결정 필요 항목으로 표시됩니다.")

    # 3. LLM 관련 검증
    if check_llm:
        if not provider:
            result.add_error("llm.provider", "LLM provider가 지정되지 않았습니다. (openai 또는 anthropic)")
        elif provider not in ("openai", "anthropic"):
            result.add_error("llm.provider", f"지원하지 않는 provider입니다: {provider}")

        if not model:
            result.add_warning("llm.model", "모델이 지정되지 않았습니다. provider 기본값이 사용됩니다.")

        if not api_key:
            result.add_error("llm.api_key", "API key가 설정되지 않았습니다. 환경변수 또는 --api-key를 확인하세요.")

    return result
