"""병합 엔진 테스트."""

from vibe_promptgen.merger import _deep_merge, merge_layers
from vibe_promptgen.models import DEFAULTS


class TestDeepMerge:
    def test_basic_override(self):
        base = {"a": 1, "b": 2}
        over = {"b": 3, "c": 4}
        result = _deep_merge(base, over)
        assert result == {"a": 1, "b": 3, "c": 4}

    def test_nested_merge(self):
        base = {"sec": {"x": 1, "y": 2}}
        over = {"sec": {"y": 3, "z": 4}}
        result = _deep_merge(base, over)
        assert result == {"sec": {"x": 1, "y": 3, "z": 4}}

    def test_empty_string_not_override(self):
        base = {"a": "hello"}
        over = {"a": ""}
        result = _deep_merge(base, over)
        assert result["a"] == "hello"

    def test_empty_list_not_override(self):
        base = {"a": ["x"]}
        over = {"a": []}
        result = _deep_merge(base, over)
        assert result["a"] == ["x"]

    def test_none_not_override(self):
        base = {"a": "hello"}
        over = {"a": None}
        result = _deep_merge(base, over)
        assert result["a"] == "hello"


class TestMergeLayers:
    def test_project_overrides_profile(self):
        profile = {"context": {"product_one_liner": "profile product"}}
        project = {"context": {"product_one_liner": "project product"}}
        result = merge_layers(DEFAULTS, profile, project)
        assert result["context"]["product_one_liner"] == "project product"

    def test_profile_fills_default(self):
        profile = {"doc_meta": {"audience": "my team"}}
        result = merge_layers(DEFAULTS, profile)
        assert result["doc_meta"]["audience"] == "my team"
        # default가 유지되는지
        assert result["doc_meta"]["work_mode"] == "바이브코딩 (Claude Code 활용)"

    def test_default_only(self):
        result = merge_layers(DEFAULTS)
        assert result["doc_meta"]["work_mode"] == "바이브코딩 (Claude Code 활용)"
