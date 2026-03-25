from __future__ import annotations

from src.agents.llm_client import NullLLMClient, build_llm_client_from_env


def test_llm_builder_defaults_to_null_client() -> None:
    client = build_llm_client_from_env()
    assert isinstance(client, NullLLMClient)
