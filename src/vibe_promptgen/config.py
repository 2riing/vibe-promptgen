"""설정 파일 관리 (~/.vibe_promptgen/config.json)."""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".vibe_promptgen"
CONFIG_FILE = CONFIG_DIR / "config.json"


def mask_key(key: str) -> str:
    """API key를 마스킹한다 (앞 4자리 + ... + 뒤 4자리)."""
    if len(key) <= 8:
        return "****"
    return f"{key[:4]}...{key[-4:]}"


def load_config() -> dict[str, Any]:
    """설정 파일을 로드한다. 없으면 빈 dict."""
    if not CONFIG_FILE.exists():
        return {}
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def save_config(data: dict[str, Any]) -> None:
    """설정 파일을 저장한다 (0600 권한)."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    # 경고 출력
    print(
        "[경고] API key가 로컬 파일에 저장됩니다. "
        "파일 탈취 시 키가 노출될 수 있습니다.",
        file=sys.stderr,
    )

    CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    # 파일 권한 0600 설정
    try:
        CONFIG_FILE.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        print("[경고] 파일 권한 설정에 실패했습니다. 수동으로 chmod 600을 적용하세요.", file=sys.stderr)


def resolve_api_key(
    provider: str,
    cli_key: str | None = None,
    key_env: str | None = None,
) -> str | None:
    """API key를 우선순위에 따라 해석한다.

    우선순위:
    1) 환경변수 (key_env 또는 기본 이름)
    2) 로컬 설정파일
    3) CLI --api-key
    """
    # 1. 환경변수
    env_name = key_env
    if not env_name:
        env_name = "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY"
    env_val = os.environ.get(env_name)
    if env_val:
        return env_val

    # 2. 로컬 설정파일
    config = load_config()
    config_key = config.get(f"{provider}_api_key")
    if config_key:
        return config_key

    # 3. CLI 인자
    if cli_key:
        return cli_key

    return None
