"""LLM draft 기능 테스트."""

import os
from unittest.mock import patch, MagicMock

import pytest

from vibe_promptgen.draft import draft, SYSTEM_PROMPT, _create_provider
from vibe_promptgen.providers.base import LLMResponse
from vibe_promptgen.history import HistoryDB


class TestCreateProvider:
    def test_openai(self):
        p = _create_provider("openai", "sk-test")
        assert p.provider_name == "openai"

    def test_anthropic(self):
        p = _create_provider("anthropic", "sk-ant-test")
        assert p.provider_name == "anthropic"

    def test_invalid(self):
        with pytest.raises(ValueError):
            _create_provider("invalid", "key")


class TestDraftDryRun:
    def test_dry_run_returns_payload(self):
        result = draft(
            prompt_text="테스트 프롬프트",
            provider_name="openai",
            api_key="sk-test",
            dry_run=True,
        )
        assert result.dry_run_payload is not None
        assert result.dry_run_payload["provider"] == "openai"
        assert result.content == ""

    def test_dry_run_anthropic(self):
        result = draft(
            prompt_text="테스트 프롬프트",
            provider_name="anthropic",
            api_key="sk-ant-test",
            dry_run=True,
        )
        assert result.dry_run_payload["provider"] == "anthropic"


class TestDraftNoKey:
    def test_missing_key_raises(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="API key"):
                draft(
                    prompt_text="test",
                    provider_name="openai",
                )


class TestDraftWithMock:
    @patch("vibe_promptgen.providers.openai_provider.OpenAIProvider.call")
    def test_draft_calls_provider(self, mock_call):
        mock_call.return_value = LLMResponse(
            content="# 문서 초안",
            model="gpt-4o",
            input_tokens=100,
            output_tokens=200,
        )
        result = draft(
            prompt_text="테스트 프롬프트",
            provider_name="openai",
            api_key="sk-test",
        )
        assert result.content == "# 문서 초안"
        assert result.input_tokens == 100
        mock_call.assert_called_once()

    @patch("vibe_promptgen.providers.openai_provider.OpenAIProvider.call")
    def test_draft_saves_file(self, mock_call, tmp_path):
        mock_call.return_value = LLMResponse(
            content="# 초안 내용", model="gpt-4o",
        )
        out = tmp_path / "doc.md"
        draft(
            prompt_text="test",
            provider_name="openai",
            api_key="sk-test",
            out_path=str(out),
        )
        assert out.read_text() == "# 초안 내용"

    @patch("vibe_promptgen.providers.openai_provider.OpenAIProvider.call")
    def test_draft_saves_history(self, mock_call, tmp_path):
        mock_call.return_value = LLMResponse(
            content="# 초안", model="gpt-4o",
            input_tokens=10, output_tokens=20,
        )
        db_path = tmp_path / "test.sqlite3"
        with patch("vibe_promptgen.draft.HistoryDB") as MockDB:
            mock_db = MagicMock()
            MockDB.return_value = mock_db
            draft(
                prompt_text="test",
                provider_name="openai",
                api_key="sk-test",
                save_history=True,
            )
            mock_db.record.assert_called_once()
            mock_db.close.assert_called_once()


class TestHistoryDB:
    def test_record_and_list(self, tmp_path):
        db = HistoryDB(db_path=tmp_path / "test.sqlite3")
        row_id = db.record(
            provider="openai",
            model="gpt-4o",
            prompt_text="test prompt",
            input_tokens=100,
            output_tokens=200,
        )
        assert row_id == 1

        records = db.list_recent()
        assert len(records) == 1
        assert records[0]["provider"] == "openai"
        assert records[0]["total_tokens"] == 300
        db.close()

    def test_no_prompt_stored_by_default(self, tmp_path):
        db = HistoryDB(db_path=tmp_path / "test.sqlite3")
        db.record(
            provider="anthropic",
            model="claude-sonnet-4-20250514",
            prompt_text="sensitive data",
        )
        # prompt_text 컬럼이 NULL인지 확인
        cursor = db._get_conn().execute("SELECT prompt_text FROM llm_history WHERE id=1")
        row = cursor.fetchone()
        assert row[0] is None
        db.close()
