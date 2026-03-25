from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib import error, request


@dataclass(frozen=True)
class LLMOrchestrationDecision:
    proposed_action: str
    confidence: float
    summary: str


class BaseLLMClient:
    async def decide_next_action(self, *, stage_name: str, context: dict[str, Any]) -> LLMOrchestrationDecision:
        raise NotImplementedError


class NullLLMClient(BaseLLMClient):
    async def decide_next_action(self, *, stage_name: str, context: dict[str, Any]) -> LLMOrchestrationDecision:
        return LLMOrchestrationDecision(
            proposed_action=f"execute_{stage_name}",
            confidence=0.9,
            summary="deterministic fallback decision",
        )


class OpenAICompatibleLLMClient(BaseLLMClient):
    def __init__(self, *, endpoint: str, api_key: str, model: str) -> None:
        self._endpoint = endpoint.rstrip("/")
        self._api_key = api_key
        self._model = model

    async def decide_next_action(self, *, stage_name: str, context: dict[str, Any]) -> LLMOrchestrationDecision:
        system_prompt = (
            "You are a workflow-orchestration assistant. "
            "Do not enforce domain rules. "
            "Return JSON with keys: proposed_action, confidence, summary."
        )
        user_prompt = {
            "stage_name": stage_name,
            "context": context,
            "instruction": "Recommend whether to execute this stage now."
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_prompt)},
            ],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        req = request.Request(
            url=f"{self._endpoint}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return LLMOrchestrationDecision(
                proposed_action=f"defer_{stage_name}",
                confidence=0.0,
                summary=f"llm_call_failed: {exc}",
            )

        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "{}")
        )
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            return LLMOrchestrationDecision(
                proposed_action=f"defer_{stage_name}",
                confidence=0.0,
                summary="llm_response_not_json",
            )

        confidence = float(parsed.get("confidence", 0.0))
        confidence = max(0.0, min(1.0, confidence))
        proposed_action = str(parsed.get("proposed_action", f"execute_{stage_name}"))
        summary = str(parsed.get("summary", "llm decision"))

        return LLMOrchestrationDecision(
            proposed_action=proposed_action,
            confidence=confidence,
            summary=summary,
        )


def build_llm_client_from_env() -> BaseLLMClient:
    provider = (os.getenv("LEDGER_LLM_PROVIDER") or "disabled").strip().lower()
    if provider != "openai-compatible":
        return NullLLMClient()

    endpoint = (os.getenv("LEDGER_LLM_ENDPOINT") or "").strip()
    api_key = (os.getenv("LEDGER_LLM_API_KEY") or "").strip()
    model = (os.getenv("LEDGER_LLM_MODEL") or "").strip() or "gpt-4o-mini"
    if not endpoint or not api_key:
        return NullLLMClient()

    return OpenAICompatibleLLMClient(endpoint=endpoint, api_key=api_key, model=model)
