"""템플릿 엔진 테스트."""

import pytest
from vibe_promptgen.template_engine import load_template, substitute, _format_value, _flatten_input


class TestFormatValue:
    def test_string(self):
        assert _format_value("hello") == "hello"

    def test_list(self):
        result = _format_value(["a", "b", "c"])
        assert result == "- a\n- b\n- c"

    def test_empty_list(self):
        assert _format_value([]) == ""

    def test_number(self):
        assert _format_value(42) == "42"


class TestFlattenInput:
    def test_basic(self):
        data = {"context": {"product_one_liner": "test product"}}
        result = _flatten_input(data)
        assert result["PRODUCT_ONE_LINER"] == "test product"

    def test_list_field(self):
        data = {"context": {"core_scenarios": ["s1", "s2"]}}
        result = _flatten_input(data)
        assert "- s1" in result["CORE_SCENARIOS"]
        assert "- s2" in result["CORE_SCENARIOS"]


class TestSubstitute:
    def test_basic_substitution(self):
        template = "제품: {PRODUCT_ONE_LINER}, 배포: {DEPLOYMENT}"
        data = {
            "context": {"product_one_liner": "내 제품"},
            "tech": {"deployment": "Docker"},
        }
        text, needed = substitute(template, data)
        assert "내 제품" in text
        assert "Docker" in text
        assert len(needed) == 0

    def test_missing_variable(self):
        template = "제품: {PRODUCT_ONE_LINER}, 스택: {TECH_STACK}"
        data = {"context": {"product_one_liner": "내 제품"}}
        text, needed = substitute(template, data)
        assert "내 제품" in text
        assert "TECH_STACK" in needed
        assert "[결정 필요: TECH_STACK]" in text

    def test_version_substitution(self):
        template = "버전: {VERSION}"
        text, needed = substitute(template, {})
        assert "0.1.0" in text

    def test_empty_value_becomes_decision_needed(self):
        template = "{DOC_TITLE}"
        data = {"doc_meta": {"doc_title": ""}}
        text, needed = substitute(template, data)
        assert "DOC_TITLE" in needed


class TestLoadTemplate:
    def test_load_builtin(self):
        text = load_template()
        assert "{PRODUCT_ONE_LINER}" in text
        assert "{DEPLOYMENT}" in text

    def test_load_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_template("/nonexistent/template.md")
