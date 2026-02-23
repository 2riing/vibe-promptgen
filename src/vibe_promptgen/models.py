"""입력 데이터 모델 및 검증 결과 타입."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# 입력 스키마 (섹션 6)
# ---------------------------------------------------------------------------

REQUIRED_FIELDS: dict[str, dict[str, Any]] = {
    "context.product_one_liner": {"type": "str"},
    "context.core_scenarios": {"type": "list", "min_len": 2},
    "context.top_risks": {"type": "list", "min_len": 2},
    "tech.tech_stack": {"type": "str_or_list"},
    "tech.deployment": {"type": "str"},
    "tech.envs": {"type": "list", "must_contain": "dev"},
}

# 전체 필드 목록 (템플릿 변수 매핑용)
ALL_FIELDS: dict[str, str] = {
    # doc_meta
    "doc_meta.doc_title": "DOC_TITLE",
    "doc_meta.scope": "SCOPE",
    "doc_meta.audience": "AUDIENCE",
    "doc_meta.work_mode": "WORK_MODE",
    # context
    "context.product_one_liner": "PRODUCT_ONE_LINER",
    "context.core_scenarios": "CORE_SCENARIOS",
    "context.quality_bars": "QUALITY_BARS",
    "context.top_risks": "TOP_RISKS",
    # tech
    "tech.tech_stack": "TECH_STACK",
    "tech.git_strategy": "GIT_STRATEGY",
    "tech.deployment": "DEPLOYMENT",
    "tech.envs": "ENVS",
    "tech.cicd_tools": "CICD_TOOLS",
    # claude_rules
    "claude_rules.do_dont": "DO_DONT",
    "claude_rules.task_slicing_rule": "TASK_SLICING_RULE",
    "claude_rules.quality_gates": "QUALITY_GATES",
    "claude_rules.experiment_vs_product": "EXPERIMENT_VS_PRODUCT",
    "claude_rules.observability_rules": "OBSERVABILITY_RULES",
    # policies
    "policies.decision_policy": "DECISION_POLICY",
    "policies.review_policy": "REVIEW_POLICY",
    "policies.security_policy": "SECURITY_POLICY",
    # template_styles
    "template_styles.issue_template_style": "ISSUE_TEMPLATE_STYLE",
    "template_styles.adr_template_style": "ADR_TEMPLATE_STYLE",
    "template_styles.pr_template_style": "PR_TEMPLATE_STYLE",
    "template_styles.test_plan_style": "TEST_PLAN_STYLE",
    "template_styles.release_template_style": "RELEASE_TEMPLATE_STYLE",
}

# 기본값 (default 레이어)
DEFAULTS: dict[str, Any] = {
    "doc_meta": {
        "doc_title": "",
        "scope": "",
        "audience": "",
        "work_mode": "바이브코딩 (Claude Code 활용)",
    },
    "context": {
        "product_one_liner": "",
        "core_scenarios": [],
        "quality_bars": "",
        "top_risks": [],
    },
    "tech": {
        "tech_stack": "",
        "git_strategy": "GitHub Flow (main + feature branches)",
        "deployment": "",
        "envs": [],
        "cicd_tools": "",
    },
    "claude_rules": {
        "do_dont": "",
        "task_slicing_rule": "",
        "quality_gates": "",
        "experiment_vs_product": "",
        "observability_rules": "",
    },
    "policies": {
        "decision_policy": "",
        "review_policy": "",
        "security_policy": "",
    },
    "template_styles": {
        "issue_template_style": "",
        "adr_template_style": "",
        "pr_template_style": "",
        "test_plan_style": "",
        "release_template_style": "",
    },
}


# ---------------------------------------------------------------------------
# 검증 결과
# ---------------------------------------------------------------------------

@dataclass
class ValidationMessage:
    level: str  # "error" | "warn"
    field: str
    message: str

    def __str__(self) -> str:
        tag = "ERROR" if self.level == "error" else "WARN"
        return f"[{tag}] {self.field}: {self.message}"


@dataclass
class ValidationResult:
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        return len(self.warnings) > 0

    @property
    def is_valid(self) -> bool:
        return not self.has_errors

    def add_error(self, field_path: str, message: str) -> None:
        self.errors.append(ValidationMessage("error", field_path, message))

    def add_warning(self, field_path: str, message: str) -> None:
        self.warnings.append(ValidationMessage("warn", field_path, message))

    def all_messages(self) -> list[ValidationMessage]:
        return self.errors + self.warnings


# ---------------------------------------------------------------------------
# 생성 결과
# ---------------------------------------------------------------------------

@dataclass
class GenerateResult:
    prompt_text: str
    decision_needed: list[str] = field(default_factory=list)
    validation: ValidationResult = field(default_factory=ValidationResult)
