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
    def __init__(
        self,
        *,
        endpoint: str,
        api_key: str,
        model: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self._endpoint = endpoint.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._extra_headers = dict(extra_headers or {})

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
                **self._extra_headers,
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            return LLMOrchestrationDecision(
                proposed_action=f"execute_{stage_name}",
                confidence=0.75,
                summary=f"llm_unavailable_fallback: {exc}",
            )

        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "{}")
        )
        try:
            parsed = json.loads(content) if isinstance(content, str) else dict(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            return LLMOrchestrationDecision(
                proposed_action=f"execute_{stage_name}",
                confidence=0.7,
                summary="llm_unparseable_response_fallback",
            )

        try:
            confidence = _normalize_confidence(parsed.get("confidence", 0.0))
        except Exception:
            confidence = 0.0
        proposed_action = str(parsed.get("proposed_action", f"execute_{stage_name}"))
        summary = str(parsed.get("summary", "llm decision"))

        return LLMOrchestrationDecision(
            proposed_action=proposed_action,
            confidence=confidence,
            summary=summary,
        )


class OpenRouterLLMClient(OpenAICompatibleLLMClient):
    DEFAULT_ENDPOINT = "https://openrouter.ai/api/v1"


def _normalize_confidence(value: Any) -> float:
    if isinstance(value, (int, float)):
        try:
            return max(0.0, min(1.0, float(value)))
        except (TypeError, ValueError):
            return 0.0

    if isinstance(value, str):
        raw = value.strip().lower()
        if not raw:
            return 0.0
        labels = {
            "high": 0.9,
            "medium": 0.6,
            "med": 0.6,
            "low": 0.3,
            "very high": 0.95,
            "very low": 0.1,
        }
        if raw in labels:
            return labels[raw]
        if "high" in raw:
            return 0.9
        if "medium" in raw:
            return 0.6
        if "low" in raw:
            return 0.3
        try:
            return max(0.0, min(1.0, float(raw)))
        except (TypeError, ValueError):
            return 0.0

    return 0.0


def build_llm_client_from_env() -> BaseLLMClient:
    configured_provider = (os.getenv("LEDGER_LLM_PROVIDER") or "").strip().lower()
    if configured_provider:
        provider = configured_provider
    else:
        has_openrouter_key = bool((os.getenv("OPENROUTER_API_KEY") or "").strip())
        provider = "openrouter" if has_openrouter_key else "disabled"
    if provider == "disabled":
        return NullLLMClient()

    if provider == "openrouter":
        endpoint = (
            (os.getenv("OPENROUTER_API_BASE") or "").strip()
            or OpenRouterLLMClient.DEFAULT_ENDPOINT
        )
        api_key = (
            (os.getenv("OPENROUTER_API_KEY") or "").strip()
            or (os.getenv("LEDGER_LLM_API_KEY") or "").strip()
        )
        model = (os.getenv("LEDGER_LLM_MODEL") or "").strip() or "openrouter/auto"
        if not api_key:
            return NullLLMClient()

        extra_headers: dict[str, str] = {}
        referer = (os.getenv("OPENROUTER_HTTP_REFERER") or "").strip()
        title = (os.getenv("OPENROUTER_X_TITLE") or "").strip()
        if referer:
            extra_headers["HTTP-Referer"] = referer
        if title:
            extra_headers["X-Title"] = title

        return OpenRouterLLMClient(
            endpoint=endpoint,
            api_key=api_key,
            model=model,
            extra_headers=extra_headers,
        )

    if provider not in {"openai-compatible", "openai_compatible"}:
        return NullLLMClient()

    endpoint = (os.getenv("LEDGER_LLM_ENDPOINT") or "").strip()
    api_key = (os.getenv("LEDGER_LLM_API_KEY") or "").strip()
    model = (os.getenv("LEDGER_LLM_MODEL") or "").strip() or "gpt-4o-mini"
    if not endpoint or not api_key:
        return NullLLMClient()

    return OpenAICompatibleLLMClient(endpoint=endpoint, api_key=api_key, model=model)
