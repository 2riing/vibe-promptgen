"""프롬프트 생성 오케스트레이션."""

from __future__ import annotations

import sys
from pathlib import Path

from vibe_promptgen.models import DEFAULTS, GenerateResult, ValidationResult
from vibe_promptgen.merger import load_yaml_or_json, merge_layers
from vibe_promptgen.validator import validate_input
from vibe_promptgen.template_engine import load_template, substitute


def generate(
    *,
    profile_path: str | None = None,
    project_path: str | None = None,
    template_path: str | None = None,
    input_data: dict | None = None,
    verbose: bool = False,
) -> GenerateResult:
    """프롬프트를 생성한다.

    Args:
        profile_path: profile YAML/JSON 경로
        project_path: project YAML/JSON 경로
        template_path: 커스텀 템플릿 경로 (None이면 내장 템플릿)
        input_data: 직접 전달하는 입력 데이터 (대화형 모드 등)
        verbose: 상세 출력

    Returns:
        GenerateResult
    """
    # 1. 레이어 로드 및 병합
    profile = load_yaml_or_json(profile_path) if profile_path else None
    project = load_yaml_or_json(project_path) if project_path else None

    merged = merge_layers(DEFAULTS, profile, project)

    # 대화형/직접 입력 데이터 최우선 병합
    if input_data:
        merged = merge_layers(merged, project=input_data)

    # 2. 검증
    validation = validate_input(merged)

    if validation.has_errors:
        if verbose:
            for msg in validation.errors:
                print(f"  {msg}", file=sys.stderr)
        # FR-20: 필수 입력 누락 시 에러 → 생성 중단
        return GenerateResult(
            prompt_text="",
            validation=validation,
        )

    if validation.has_warnings and verbose:
        for msg in validation.warnings:
            print(f"  {msg}", file=sys.stderr)

    # 3. 템플릿 로드 및 치환
    template_text = load_template(template_path)
    prompt_text, decision_needed = substitute(template_text, merged)

    # 4. "결정 필요" 및 "경고" 섹션 자동 추가 (FR-33)
    appendix = _build_appendix(decision_needed, validation)
    if appendix:
        prompt_text += "\n" + appendix

    return GenerateResult(
        prompt_text=prompt_text,
        decision_needed=decision_needed,
        validation=validation,
    )


def _build_appendix(decision_needed: list[str], validation: ValidationResult) -> str:
    """출력 끝에 추가할 '결정 필요' + '경고' 섹션을 생성한다."""
    parts: list[str] = []

    if decision_needed:
        parts.append("---\n")
        parts.append("## [결정 필요 항목]\n")
        for var in decision_needed:
            parts.append(f"- [ ] {var}\n")

    if validation.has_warnings:
        parts.append("\n---\n")
        parts.append("## [경고 목록]\n")
        for msg in validation.warnings:
            parts.append(f"- {msg.field}: {msg.message}\n")

    return "".join(parts)


def save_output(text: str, out_path: str | None, fmt: str = "md") -> str | None:
    """결과를 파일로 저장한다. 저장한 경로를 반환."""
    if not out_path:
        return None
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return str(path)
