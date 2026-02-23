"""CLI 진입점."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vibe_promptgen import __version__


def _cmd_generate(args: argparse.Namespace) -> int:
    """generate 서브커맨드: 프롬프트 생성."""
    from vibe_promptgen.generator import generate, save_output
    from vibe_promptgen.interactive import run_interactive

    input_data = None
    if args.interactive:
        input_data = run_interactive()

    result = generate(
        profile_path=args.profile,
        project_path=args.project,
        template_path=args.template,
        input_data=input_data,
        verbose=args.verbose,
    )

    if result.validation.has_errors:
        print("[에러] 필수 입력이 누락되어 생성을 중단합니다.", file=sys.stderr)
        for msg in result.validation.errors:
            print(f"  {msg}", file=sys.stderr)
        return 1

    # 출력
    print(result.prompt_text)

    # 파일 저장
    saved = save_output(result.prompt_text, args.out, args.format)
    if saved:
        print(f"\n[저장됨] {saved}", file=sys.stderr)

    return 0


def _cmd_draft(args: argparse.Namespace) -> int:
    """draft 서브커맨드: LLM으로 문서 초안 생성."""
    from vibe_promptgen.draft import draft
    from vibe_promptgen.config import mask_key, resolve_api_key

    # 프롬프트 텍스트 로드
    prompt_text: str
    if args.prompt:
        p = Path(args.prompt)
        if not p.exists():
            print(f"[에러] 프롬프트 파일을 찾을 수 없습니다: {p}", file=sys.stderr)
            return 1
        prompt_text = p.read_text(encoding="utf-8")
    else:
        # generate를 내부적으로 실행
        from vibe_promptgen.generator import generate
        result = generate(
            profile_path=args.profile,
            project_path=args.project,
            template_path=args.template,
            verbose=args.verbose,
        )
        if result.validation.has_errors:
            print("[에러] 필수 입력이 누락되어 생성을 중단합니다.", file=sys.stderr)
            for msg in result.validation.errors:
                print(f"  {msg}", file=sys.stderr)
            return 1
        prompt_text = result.prompt_text

    if not prompt_text.strip():
        print("[에러] 프롬프트가 비어 있습니다.", file=sys.stderr)
        return 1

    # API key 확인 (로그에 키 출력 금지)
    resolved_key = resolve_api_key(args.provider, args.api_key, args.key_env)
    if resolved_key and args.verbose:
        print(f"[INFO] API key: {mask_key(resolved_key)}", file=sys.stderr)

    try:
        result = draft(
            prompt_text=prompt_text,
            provider_name=args.provider,
            api_key=resolved_key,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            dry_run=args.dry_run,
            save_history=args.save_history,
            store_prompt=args.store_prompt,
            store_output=args.store_output,
            out_path=args.out,
        )
    except (ValueError, RuntimeError) as e:
        print(f"[에러] {e}", file=sys.stderr)
        return 1
    except ImportError as e:
        print(f"[에러] {e}", file=sys.stderr)
        return 1

    if args.dry_run:
        print("[DRY-RUN] 요청 payload:")
        print(json.dumps(result.dry_run_payload, indent=2, ensure_ascii=False))
        return 0

    # 결과 출력
    print(result.content)

    if args.out:
        print(f"\n[저장됨] {args.out}", file=sys.stderr)

    if args.verbose and result.input_tokens is not None:
        print(
            f"[INFO] 토큰: input={result.input_tokens}, output={result.output_tokens}",
            file=sys.stderr,
        )

    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    """validate 서브커맨드: 입력 검증만 수행."""
    from vibe_promptgen.models import DEFAULTS
    from vibe_promptgen.merger import load_yaml_or_json, merge_layers
    from vibe_promptgen.validator import validate_input
    from vibe_promptgen.config import resolve_api_key

    profile = load_yaml_or_json(args.profile) if args.profile else None
    project = load_yaml_or_json(args.project) if args.project else None
    merged = merge_layers(DEFAULTS, profile, project)

    # LLM 관련 검증
    check_llm = bool(args.provider)
    api_key = None
    if check_llm:
        api_key = resolve_api_key(args.provider, args.api_key, args.key_env)

    result = validate_input(
        merged,
        check_llm=check_llm,
        provider=args.provider,
        model=args.model,
        api_key=api_key,
    )

    if result.has_errors:
        print("[검증 실패] 에러:", file=sys.stderr)
        for msg in result.errors:
            print(f"  {msg}", file=sys.stderr)

    if result.has_warnings:
        print("[검증 경고]:", file=sys.stderr)
        for msg in result.warnings:
            print(f"  {msg}", file=sys.stderr)

    if result.is_valid:
        print("[검증 통과] 에러 없음.")
        return 0
    return 1


def _cmd_init_profile(args: argparse.Namespace) -> int:
    """init-profile: profile 샘플 YAML 생성."""
    out = Path(args.out)
    if out.exists() and not args.force:
        print(f"[에러] 파일이 이미 존재합니다: {out} (--force 로 덮어쓰기)", file=sys.stderr)
        return 1

    sample = Path(__file__).parent.parent.parent / "samples" / "profile_sample.yaml"
    if sample.exists():
        content = sample.read_text(encoding="utf-8")
    else:
        content = _PROFILE_SAMPLE

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(f"[생성됨] {out}")
    return 0


def _cmd_init_project(args: argparse.Namespace) -> int:
    """init-project: project 샘플 YAML 생성."""
    out = Path(args.out)
    if out.exists() and not args.force:
        print(f"[에러] 파일이 이미 존재합니다: {out} (--force 로 덮어쓰기)", file=sys.stderr)
        return 1

    sample = Path(__file__).parent.parent.parent / "samples" / "project_sample.yaml"
    if sample.exists():
        content = sample.read_text(encoding="utf-8")
    else:
        content = _PROJECT_SAMPLE

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(f"[생성됨] {out}")
    return 0


# 인라인 폴백 샘플 (패키지 내에서 samples 폴더 접근 불가 시)
_PROFILE_SAMPLE = """\
# vibe-promptgen profile 샘플
# 팀 기본값을 정의합니다. 프로젝트별 값은 project.yaml에서 덮어씁니다.

doc_meta:
  audience: "개발팀 (백엔드 + 프론트엔드)"
  work_mode: "바이브코딩 (Claude Code 활용)"

tech:
  git_strategy: "GitHub Flow (main + feature branches)"
  cicd_tools: "GitHub Actions"

claude_rules:
  do_dont: |
    DO: 단일 책임 함수, 테스트 먼저, 커밋 메시지에 이슈 번호
    DON'T: 500줄 이상 파일, any 타입, console.log 방치
  task_slicing_rule: "하나의 PR은 하나의 기능/버그만 포함"
  quality_gates: "lint + unit test + type check 통과 필수"

policies:
  decision_policy: "ADR로 기록, 72시간 내 리뷰"
  review_policy: "최소 1인 승인, 셀프머지 금지"
  security_policy: "시크릿은 환경변수, 의존성 주간 스캔"

template_styles:
  issue_template_style: "문제/원인/해결 3단 구조"
  adr_template_style: "상태/컨텍스트/결정/결과 4단 구조"
  pr_template_style: "변경사항/테스트/체크리스트"
  test_plan_style: "시나리오/기대결과/실행조건"
"""

_PROJECT_SAMPLE = """\
# vibe-promptgen project 샘플
# 프로젝트별 값을 정의합니다. profile 값을 덮어씁니다.
# (*) 표시 항목은 필수 입력입니다.

doc_meta:
  doc_title: "내 프로젝트 개발 프로세스 정의서"
  scope: "MVP v1.0 개발 범위"

context:
  product_one_liner: "여기에 제품 한줄 설명 (*)  예: 실시간 협업 문서 편집기"
  core_scenarios:  # (*) 최소 2개
    - "시나리오 1: 사용자가 문서를 생성한다"
    - "시나리오 2: 사용자가 문서를 공유한다"
  quality_bars: "응답시간 < 200ms, 가용성 99.9%"
  top_risks:  # (*) 최소 2개
    - "리스크 1: 동시 편집 충돌"
    - "리스크 2: 데이터 유실"

tech:
  tech_stack: "Python 3.12, FastAPI, PostgreSQL, React 18 (*)"
  deployment: "Docker + AWS ECS (*)"
  envs:  # (*) dev 포함 필수
    - dev
    - staging
    - prod
"""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vibe-promptgen",
        description="Claude Code 바이브코딩용 개발 프로세스 정의서 프롬프트 생성기",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", help="사용 가능한 명령")

    # --- generate ---
    gen_p = subparsers.add_parser("generate", help="프롬프트 생성")
    gen_p.add_argument("--profile", help="profile YAML/JSON 파일 경로")
    gen_p.add_argument("--project", help="project YAML/JSON 파일 경로")
    gen_p.add_argument("--template", help="커스텀 템플릿 파일 경로 (기본: 내장 템플릿)")
    gen_p.add_argument("--out", help="출력 파일 경로")
    gen_p.add_argument("--format", choices=["md", "txt"], default="md", help="출력 형식 (기본: md)")
    gen_p.add_argument("--interactive", action="store_true", help="대화형 입력 모드")
    gen_p.add_argument("--verbose", action="store_true", help="상세 출력")

    # --- draft ---
    draft_p = subparsers.add_parser("draft", help="LLM으로 문서 초안 생성")
    draft_p.add_argument("--prompt", help="프롬프트 파일 경로 (없으면 generate를 내부 실행)")
    draft_p.add_argument("--profile", help="profile YAML/JSON 파일 경로")
    draft_p.add_argument("--project", help="project YAML/JSON 파일 경로")
    draft_p.add_argument("--template", help="커스텀 템플릿 파일 경로")
    draft_p.add_argument("--provider", choices=["openai", "anthropic"], required=True, help="LLM provider")
    draft_p.add_argument("--model", help="모델명 (기본: provider별 기본값)")
    draft_p.add_argument("--api-key", dest="api_key", help="API key (비권장: 쉘 히스토리에 남을 수 있음)")
    draft_p.add_argument("--key-env", dest="key_env", help="API key 환경변수 이름")
    draft_p.add_argument("--temperature", type=float, default=0.2, help="temperature (기본: 0.2)")
    draft_p.add_argument("--max-tokens", dest="max_tokens", type=int, default=4000, help="max tokens (기본: 4000)")
    draft_p.add_argument("--out", help="출력 파일 경로")
    draft_p.add_argument("--save-history", dest="save_history", action="store_true", help="로컬 DB에 기록")
    draft_p.add_argument("--store-prompt", dest="store_prompt", action="store_true", help="프롬프트 원문 DB 저장")
    draft_p.add_argument("--store-output", dest="store_output", action="store_true", help="응답 원문 DB 저장")
    draft_p.add_argument("--dry-run", dest="dry_run", action="store_true", help="요청 payload만 출력, 호출 X")
    draft_p.add_argument("--verbose", action="store_true", help="상세 출력")

    # --- validate ---
    val_p = subparsers.add_parser("validate", help="입력 검증만 수행")
    val_p.add_argument("--profile", help="profile YAML/JSON 파일 경로")
    val_p.add_argument("--project", help="project YAML/JSON 파일 경로")
    val_p.add_argument("--provider", choices=["openai", "anthropic"], help="LLM provider (검증 포함)")
    val_p.add_argument("--model", help="모델명")
    val_p.add_argument("--api-key", dest="api_key", help="API key")
    val_p.add_argument("--key-env", dest="key_env", help="API key 환경변수 이름")
    val_p.add_argument("--verbose", action="store_true", help="상세 출력")

    # --- init-profile ---
    ip = subparsers.add_parser("init-profile", help="profile 샘플 YAML 생성")
    ip.add_argument("--out", default="profile.yaml", help="출력 파일 경로 (기본: profile.yaml)")
    ip.add_argument("--force", action="store_true", help="기존 파일 덮어쓰기")

    # --- init-project ---
    ij = subparsers.add_parser("init-project", help="project 샘플 YAML 생성")
    ij.add_argument("--out", default="project.yaml", help="출력 파일 경로 (기본: project.yaml)")
    ij.add_argument("--force", action="store_true", help="기존 파일 덮어쓰기")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    handlers = {
        "generate": _cmd_generate,
        "draft": _cmd_draft,
        "validate": _cmd_validate,
        "init-profile": _cmd_init_profile,
        "init-project": _cmd_init_project,
    }

    handler = handlers.get(args.command)
    if not handler:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
