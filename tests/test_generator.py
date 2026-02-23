"""생성 오케스트레이션 테스트."""

import tempfile
from pathlib import Path

import yaml

from vibe_promptgen.generator import generate, save_output


def _write_yaml(data: dict, path: Path) -> None:
    path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")


class TestGenerate:
    def test_minimal_input_generates_prompt(self, tmp_path):
        project = {
            "context": {
                "product_one_liner": "테스트 제품",
                "core_scenarios": ["가입", "로그인"],
                "top_risks": ["보안", "성능"],
            },
            "tech": {
                "tech_stack": "Python, FastAPI",
                "deployment": "Docker",
                "envs": ["dev", "staging"],
            },
        }
        proj_file = tmp_path / "project.yaml"
        _write_yaml(project, proj_file)

        result = generate(project_path=str(proj_file))
        assert result.prompt_text
        assert "테스트 제품" in result.prompt_text
        assert result.validation.is_valid

    def test_missing_required_returns_error(self, tmp_path):
        project = {"context": {"product_one_liner": ""}}
        proj_file = tmp_path / "project.yaml"
        _write_yaml(project, proj_file)

        result = generate(project_path=str(proj_file))
        assert result.validation.has_errors
        assert result.prompt_text == ""

    def test_decision_needed_in_output(self, tmp_path):
        project = {
            "context": {
                "product_one_liner": "테스트 제품",
                "core_scenarios": ["가입", "로그인"],
                "top_risks": ["보안", "성능"],
            },
            "tech": {
                "tech_stack": "Python",
                "deployment": "Docker",
                "envs": ["dev"],
            },
        }
        proj_file = tmp_path / "project.yaml"
        _write_yaml(project, proj_file)

        result = generate(project_path=str(proj_file))
        # doc_title 등 비필수 필드는 "결정 필요"에 포함
        assert len(result.decision_needed) > 0
        assert "결정 필요" in result.prompt_text

    def test_profile_and_project_merge(self, tmp_path):
        profile = {
            "doc_meta": {"audience": "백엔드팀"},
            "claude_rules": {"do_dont": "프로파일 규칙"},
        }
        project = {
            "context": {
                "product_one_liner": "병합 테스트",
                "core_scenarios": ["s1", "s2"],
                "top_risks": ["r1", "r2"],
            },
            "tech": {
                "tech_stack": "Go",
                "deployment": "K8s",
                "envs": ["dev", "prod"],
            },
        }
        prof_file = tmp_path / "profile.yaml"
        proj_file = tmp_path / "project.yaml"
        _write_yaml(profile, prof_file)
        _write_yaml(project, proj_file)

        result = generate(
            profile_path=str(prof_file),
            project_path=str(proj_file),
        )
        assert "백엔드팀" in result.prompt_text
        assert "프로파일 규칙" in result.prompt_text
        assert "병합 테스트" in result.prompt_text


class TestSaveOutput:
    def test_save_to_file(self, tmp_path):
        out = tmp_path / "output.md"
        save_output("test content", str(out))
        assert out.read_text() == "test content"

    def test_no_save_when_none(self):
        result = save_output("text", None)
        assert result is None
