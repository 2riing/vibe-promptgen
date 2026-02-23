# vibe-promptgen

Claude Code 바이브코딩용 **개발 프로세스 정의서 프롬프트 생성기**

몇 가지 정보만 입력하면, Claude Code에 넣을 개발 프로세스 정의서 작성 프롬프트를 자동 생성합니다.
선택적으로 LLM(OpenAI/Anthropic)을 호출해 문서 초안까지 만들 수 있습니다.

## 설치

```bash
pip install -e .

# LLM 기능까지 사용하려면
pip install -e ".[llm]"

# 개발(테스트) 포함
pip install -e ".[dev]"
```

## 빠른 시작

### 1. 샘플 파일 생성

```bash
vibe-promptgen init-profile --out profile.yaml
vibe-promptgen init-project --out project.yaml
```

### 2. project.yaml 편집

필수 항목(`*`)을 채웁니다:

```yaml
context:
  product_one_liner: "실시간 협업 문서 편집기"  # *
  core_scenarios:                                # * 최소 2개
    - "사용자가 문서를 생성한다"
    - "사용자가 문서를 공유한다"
  top_risks:                                     # * 최소 2개
    - "동시 편집 충돌"
    - "데이터 유실"
tech:
  tech_stack: "Python, FastAPI, React"           # *
  deployment: "Docker + AWS ECS"                 # *
  envs: [dev, staging, prod]                     # * dev 포함 필수
```

### 3. 프롬프트 생성

```bash
# 파일로 저장
vibe-promptgen generate --profile profile.yaml --project project.yaml --out prompt.md

# 대화형 입력
vibe-promptgen generate --interactive
```

### 4. LLM으로 문서 초안 생성 (선택)

```bash
# 환경변수에 API key 설정 (권장)
export OPENAI_API_KEY=sk-...
# 또는
export ANTHROPIC_API_KEY=sk-ant-...

# 문서 초안 생성
vibe-promptgen draft \
  --provider openai \
  --project project.yaml \
  --profile profile.yaml \
  --out doc.md

# dry-run (호출 없이 payload만 확인)
vibe-promptgen draft --provider anthropic --prompt prompt.md --dry-run
```

## CLI 명령어

| 명령 | 설명 |
|------|------|
| `generate` | 템플릿 치환으로 프롬프트 텍스트 생성 |
| `draft` | LLM을 호출해 문서 초안 생성 (opt-in) |
| `validate` | 입력 검증만 수행 |
| `init-profile` | 팀 기본값 profile 샘플 YAML 생성 |
| `init-project` | 프로젝트별 project 샘플 YAML 생성 |

### generate 옵션

```
--profile       profile YAML/JSON 경로
--project       project YAML/JSON 경로
--template      커스텀 템플릿 경로 (기본: 내장 템플릿)
--out           출력 파일 경로
--format        md | txt (기본: md)
--interactive   대화형 입력 모드
--verbose       상세 출력
```

### draft 옵션

```
--prompt        프롬프트 파일 경로 (없으면 generate 내부 실행)
--provider      openai | anthropic (필수)
--model         모델명 (기본: provider별 기본값)
--api-key       API key (비권장: 쉘 히스토리에 남음)
--key-env       API key 환경변수 이름
--temperature   temperature (기본: 0.2)
--max-tokens    max tokens (기본: 4000)
--out           출력 파일 경로
--save-history  로컬 SQLite DB에 호출 기록 저장
--store-prompt  프롬프트 원문도 DB에 저장
--store-output  응답 원문도 DB에 저장
--dry-run       요청 payload만 출력, 실제 호출 X
```

## 입력 레이어 병합

우선순위: **project > profile > default**

```
default (내장 기본값)
  └── profile.yaml (팀 공통)
        └── project.yaml (프로젝트별)
```

## API Key 정책

우선순위 (권장 순):
1. 환경변수: `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`
2. 로컬 설정파일: `~/.vibe_promptgen/config.json` (0600 권한)
3. CLI `--api-key` (비권장)

DB에는 키를 저장하지 않습니다.

## 테스트

```bash
pip install -e ".[dev]"
python3 -m pytest tests/ -v
```

## 프로젝트 구조

```
src/vibe_promptgen/
├── cli.py                 # CLI 진입점
├── models.py              # 데이터 모델, 필드 정의
├── template_engine.py     # 템플릿 로드 및 변수 치환
├── validator.py           # 필수/선택 필드 검증
├── merger.py              # 레이어 병합 (default < profile < project)
├── generator.py           # 프롬프트 생성 오케스트레이션
├── interactive.py         # 대화형 입력 모드
├── draft.py               # LLM 문서 초안 생성
├── config.py              # API key 해석, 설정파일 관리
├── history.py             # SQLite 호출 이력 DB
├── providers/
│   ├── base.py            # 추상 Provider
│   ├── openai_provider.py
│   └── anthropic_provider.py
└── templates/
    └── default.md         # 내장 기본 템플릿
```

## 라이선스

MIT
