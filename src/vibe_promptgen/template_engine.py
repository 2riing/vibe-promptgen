"""템플릿 로딩 및 변수 치환 엔진."""

from __future__ import annotations

import re
from pathlib import Path

from vibe_promptgen import __version__
from vibe_promptgen.models import ALL_FIELDS

# 내장 템플릿 경로
_BUILTIN_TEMPLATE = Path(__file__).parent / "templates" / "default.md"

# 템플릿 변수 패턴: {VARIABLE_NAME}
_VAR_PATTERN = re.compile(r"\{([A-Z_]+)\}")


def load_template(template_path: str | None = None) -> str:
    """템플릿 파일을 로드한다. None이면 내장 템플릿 사용."""
    path = Path(template_path) if template_path else _BUILTIN_TEMPLATE
    if not path.exists():
        raise FileNotFoundError(f"템플릿 파일을 찾을 수 없습니다: {path}")
    return path.read_text(encoding="utf-8")


def _format_value(value: object) -> str:
    """입력값을 템플릿에 삽입할 문자열로 변환한다."""
    if isinstance(value, list):
        if not value:
            return ""
        return "\n".join(f"- {item}" for item in value)
    if isinstance(value, str):
        return value
    return str(value)


def _flatten_input(data: dict, prefix: str = "") -> dict[str, str]:
    """중첩 dict를 flat한 {TEMPLATE_VAR: formatted_value} 맵으로 변환."""
    result: dict[str, str] = {}
    for section_key, section_val in data.items():
        full_prefix = f"{prefix}{section_key}" if not prefix else f"{prefix}.{section_key}"
        if isinstance(section_val, dict):
            result.update(_flatten_input(section_val, full_prefix))
        else:
            # field path -> template var 매핑
            var_name = ALL_FIELDS.get(full_prefix)
            if var_name:
                result[var_name] = _format_value(section_val)
    return result


def substitute(template_text: str, data: dict) -> tuple[str, list[str]]:
    """템플릿 변수를 치환하고, 미치환 변수 목록을 반환한다.

    Returns:
        (치환된 텍스트, 미치환 변수명 리스트)
    """
    var_map = _flatten_input(data)
    var_map["VERSION"] = __version__

    decision_needed: list[str] = []

    def _replace(match: re.Match) -> str:
        var_name = match.group(1)
        value = var_map.get(var_name)
        if value is None or value.strip() == "":
            decision_needed.append(var_name)
            return f"[결정 필요: {var_name}]"
        return value

    result = _VAR_PATTERN.sub(_replace, template_text)
    return result, decision_needed
