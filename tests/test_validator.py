"""검증 엔진 테스트."""

from vibe_promptgen.validator import validate_input


def _minimal_valid_data() -> dict:
    """최소 유효 입력 데이터."""
    return {
        "context": {
            "product_one_liner": "테스트 제품",
            "core_scenarios": ["시나리오1", "시나리오2"],
            "top_risks": ["리스크1", "리스크2"],
        },
        "tech": {
            "tech_stack": "Python, FastAPI",
            "deployment": "Docker",
            "envs": ["dev", "prod"],
        },
    }


class TestRequiredFields:
    def test_valid_minimal(self):
        result = validate_input(_minimal_valid_data())
        assert result.is_valid

    def test_missing_product_one_liner(self):
        data = _minimal_valid_data()
        data["context"]["product_one_liner"] = ""
        result = validate_input(data)
        assert result.has_errors
        assert any("product_one_liner" in e.field for e in result.errors)

    def test_missing_core_scenarios(self):
        data = _minimal_valid_data()
        data["context"]["core_scenarios"] = ["only_one"]
        result = validate_input(data)
        assert result.has_errors
        assert any("core_scenarios" in e.field for e in result.errors)

    def test_envs_must_contain_dev(self):
        data = _minimal_valid_data()
        data["tech"]["envs"] = ["staging", "prod"]
        result = validate_input(data)
        assert result.has_errors
        assert any("dev" in e.message for e in result.errors)

    def test_empty_envs(self):
        data = _minimal_valid_data()
        data["tech"]["envs"] = []
        result = validate_input(data)
        assert result.has_errors


class TestWarnings:
    def test_missing_optional_generates_warning(self):
        data = _minimal_valid_data()
        # doc_meta 섹션이 없으면 비필수 필드에 대한 경고
        result = validate_input(data)
        assert result.has_warnings
        assert any("doc_title" in w.field for w in result.warnings)


class TestLLMValidation:
    def test_missing_provider(self):
        data = _minimal_valid_data()
        result = validate_input(data, check_llm=True)
        assert any("provider" in e.field for e in result.errors)

    def test_invalid_provider(self):
        data = _minimal_valid_data()
        result = validate_input(data, check_llm=True, provider="invalid")
        assert any("provider" in e.field for e in result.errors)

    def test_missing_api_key(self):
        data = _minimal_valid_data()
        result = validate_input(data, check_llm=True, provider="openai")
        assert any("api_key" in e.field for e in result.errors)

    def test_valid_llm_config(self):
        data = _minimal_valid_data()
        result = validate_input(
            data, check_llm=True, provider="openai",
            model="gpt-4o", api_key="sk-test"
        )
        # llm 에러는 없어야 함
        llm_errors = [e for e in result.errors if "llm." in e.field]
        assert len(llm_errors) == 0
