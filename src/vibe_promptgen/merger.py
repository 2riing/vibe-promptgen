"""입력 레이어 병합: default < profile < project."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml


def _deep_merge(base: dict, override: dict) -> dict:
    """base 위에 override를 덮어쓰는 deep merge.

    - dict끼리는 재귀 병합
    - override 값이 None이 아닌 경우 base를 대체
    - 빈 문자열/빈 리스트도 명시적 값으로 취급하지 않음 (base 유지)
    """
    result = deepcopy(base)
    for key, val in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(val, dict):
            result[key] = _deep_merge(result[key], val)
        elif val is not None and val != "" and val != []:
            result[key] = deepcopy(val)
    return result


def load_yaml_or_json(path: str | Path) -> dict:
    """YAML 또는 JSON 파일을 로드한다."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {p}")

    text = p.read_text(encoding="utf-8")
    if p.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif p.suffix == ".json":
        data = json.loads(text)
    else:
        # 확장자 무관 시 YAML 우선 시도
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError:
            data = json.loads(text)

    if not isinstance(data, dict):
        raise ValueError(f"파일 최상위가 dict가 아닙니다: {p}")
    return data


def merge_layers(
    default: dict,
    profile: dict | None = None,
    project: dict | None = None,
) -> dict:
    """default < profile < project 순서로 병합한다."""
    result = deepcopy(default)
    if profile:
        result = _deep_merge(result, profile)
    if project:
        result = _deep_merge(result, project)
    return result
