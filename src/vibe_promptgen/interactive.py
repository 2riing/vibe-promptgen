"""대화형 입력 모드 (FR-10)."""

from __future__ import annotations

import sys
from typing import Any

# 대화형 질문 정의: (섹션.필드, 질문 텍스트, 타입, 필수 여부)
QUESTIONS: list[tuple[str, str, str, bool]] = [
    # context (필수)
    ("context.product_one_liner", "제품 한줄 설명을 입력하세요", "str", True),
    ("context.core_scenarios", "핵심 시나리오를 입력하세요 (콤마로 구분, 최소 2개)", "list", True),
    ("context.top_risks", "주요 리스크를 입력하세요 (콤마로 구분, 최소 2개)", "list", True),
    # tech (필수)
    ("tech.tech_stack", "기술 스택을 입력하세요", "str", True),
    ("tech.deployment", "배포 방식을 입력하세요", "str", True),
    ("tech.envs", "환경 구성을 입력하세요 (콤마로 구분, dev 포함 필수)", "list", True),
    # doc_meta (선택)
    ("doc_meta.doc_title", "문서 제목 (Enter로 건너뛰기)", "str", False),
    ("doc_meta.scope", "범위 (Enter로 건너뛰기)", "str", False),
    ("doc_meta.audience", "대상 독자 (Enter로 건너뛰기)", "str", False),
    # context (선택)
    ("context.quality_bars", "품질 기준 (Enter로 건너뛰기)", "str", False),
    # tech (선택)
    ("tech.git_strategy", "Git 전략 (Enter로 건너뛰기, 기본: GitHub Flow)", "str", False),
    ("tech.cicd_tools", "CI/CD 도구 (Enter로 건너뛰기)", "str", False),
    # claude_rules (선택)
    ("claude_rules.do_dont", "Claude Code Do/Don't 규칙 (Enter로 건너뛰기)", "str", False),
    ("claude_rules.task_slicing_rule", "태스크 분할 규칙 (Enter로 건너뛰기)", "str", False),
    ("claude_rules.quality_gates", "품질 게이트 (Enter로 건너뛰기)", "str", False),
    # policies (선택)
    ("policies.decision_policy", "의사결정 정책 (Enter로 건너뛰기)", "str", False),
    ("policies.review_policy", "리뷰 정책 (Enter로 건너뛰기)", "str", False),
    ("policies.security_policy", "보안 정책 (Enter로 건너뛰기)", "str", False),
]


def _set_nested(data: dict, path: str, value: Any) -> None:
    """'section.field' 경로에 값을 설정한다."""
    keys = path.split(".")
    current = data
    for key in keys[:-1]:
        current = current.setdefault(key, {})
    current[keys[-1]] = value


def run_interactive() -> dict:
    """대화형 입력을 실행하여 dict를 반환한다."""
    print("=" * 60)
    print("  vibe-promptgen 대화형 입력 모드")
    print("  (필수 항목에는 * 표시)")
    print("=" * 60)
    print()

    data: dict = {}

    for field_path, question, field_type, required in QUESTIONS:
        marker = " *" if required else ""
        prompt = f"[{field_path}]{marker}\n  {question}: "

        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print("\n입력이 중단되었습니다.", file=sys.stderr)
            break

        if not raw:
            continue

        if field_type == "list":
            value = [item.strip() for item in raw.split(",") if item.strip()]
        else:
            value = raw

        _set_nested(data, field_path, value)
        print()

    return data
