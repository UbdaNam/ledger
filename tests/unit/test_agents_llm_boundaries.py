from __future__ import annotations

import json
from urllib import error as urllib_error

import pytest

from src.agents.llm_client import (
    NullLLMClient,
    OpenAICompatibleLLMClient,
    build_llm_client_from_env,
)


def test_llm_builder_defaults_to_null_client() -> None:
    import os

    os.environ.pop("LEDGER_LLM_PROVIDER", None)
    os.environ.pop("OPENROUTER_API_KEY", None)
    client = build_llm_client_from_env()
    assert isinstance(client, NullLLMClient)


def test_llm_builder_openrouter_uses_default_base(monkeypatch) -> None:
    monkeypatch.setenv("LEDGER_LLM_PROVIDER", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("OPENROUTER_API_BASE", raising=False)

    client = build_llm_client_from_env()

    assert isinstance(client, OpenAICompatibleLLMClient)
    assert client._endpoint == "https://openrouter.ai/api/v1"


def test_llm_builder_openrouter_without_key_falls_back_to_null(monkeypatch) -> None:
    monkeypatch.setenv("LEDGER_LLM_PROVIDER", "openrouter")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("LEDGER_LLM_API_KEY", raising=False)

    client = build_llm_client_from_env()

    assert isinstance(client, NullLLMClient)


def test_llm_builder_infers_openrouter_when_provider_unset(monkeypatch) -> None:
    monkeypatch.delenv("LEDGER_LLM_PROVIDER", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")

    client = build_llm_client_from_env()

    assert isinstance(client, OpenAICompatibleLLMClient)
    assert client._endpoint == "https://openrouter.ai/api/v1"


@pytest.mark.asyncio
async def test_openai_compatible_llm_uses_execute_fallback_when_provider_unavailable(monkeypatch) -> None:
    client = OpenAICompatibleLLMClient(
        endpoint="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
    )

    def _raise_url_error(*args, **kwargs):
        raise urllib_error.URLError("network down")

    monkeypatch.setattr("src.agents.llm_client.request.urlopen", _raise_url_error)

    decision = await client.decide_next_action(
        stage_name="credit",
        context={"application_id": "app-1", "session_id": "session-1"},
    )

    assert decision.proposed_action == "execute_credit"
    assert decision.confidence >= 0.7
    assert "fallback" in decision.summary


@pytest.mark.asyncio
async def test_openai_compatible_llm_parses_string_confidence_labels(monkeypatch) -> None:
    client = OpenAICompatibleLLMClient(
        endpoint="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
    )

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            body = {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "proposed_action": "execute_compliance",
                                    "confidence": "high",
                                    "summary": "safe to proceed",
                                }
                            )
                        }
                    }
                ]
            }
            return json.dumps(body).encode("utf-8")

    monkeypatch.setattr("src.agents.llm_client.request.urlopen", lambda *args, **kwargs: _FakeResponse())

    decision = await client.decide_next_action(
        stage_name="compliance",
        context={"application_id": "app-1", "session_id": "session-1"},
    )

    assert decision.proposed_action == "execute_compliance"
    assert decision.confidence == 0.9


@pytest.mark.asyncio
async def test_openai_compatible_llm_handles_confidence_text_variants(monkeypatch) -> None:
    client = OpenAICompatibleLLMClient(
        endpoint="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
    )

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            body = {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "proposed_action": "execute_compliance",
                                    "confidence": "HIGH confidence",
                                    "summary": "safe to proceed",
                                }
                            )
                        }
                    }
                ]
            }
            return json.dumps(body).encode("utf-8")

    monkeypatch.setattr("src.agents.llm_client.request.urlopen", lambda *args, **kwargs: _FakeResponse())

    decision = await client.decide_next_action(
        stage_name="compliance",
        context={"application_id": "app-1", "session_id": "session-1"},
    )

    assert decision.proposed_action == "execute_compliance"
    assert decision.confidence == 0.9


@pytest.mark.asyncio
async def test_openai_compatible_llm_handles_non_string_content_payload(monkeypatch) -> None:
    client = OpenAICompatibleLLMClient(
        endpoint="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
    )

    class _FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self) -> bytes:
            body = {
                "choices": [
                    {
                        "message": {
                            "content": {
                                "proposed_action": "execute_fraud",
                                "confidence": "high",
                                "summary": "dict-content payload",
                            }
                        }
                    }
                ]
            }
            return json.dumps(body).encode("utf-8")

    monkeypatch.setattr("src.agents.llm_client.request.urlopen", lambda *args, **kwargs: _FakeResponse())

    decision = await client.decide_next_action(
        stage_name="fraud",
        context={"application_id": "app-1", "session_id": "session-1"},
    )

    assert decision.proposed_action == "execute_fraud"
    assert decision.confidence == 0.9
