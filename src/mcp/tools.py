from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from src.commands.handlers import (
    handle_credit_analysis_completed,
    handle_generate_decision,
    handle_initialize_compliance_record,
    handle_record_compliance_check,
    handle_record_fraud_screening,
    handle_record_human_review,
    handle_start_agent_session,
    handle_submit_application,
)
from src.commands.models import (
    CreditAnalysisCompletedCommand,
    GenerateDecisionCommand,
    InitializeComplianceRecordCommand,
    RecordComplianceCheckCommand,
    RecordFraudScreeningCommand,
    RecordHumanReviewCommand,
    StartAgentSessionCommand,
    SubmitApplicationCommand,
)
from src.event_store import EventStore
from src.integrity.audit_chain import build_integrity_chain, verify_integrity_chain
from src.models.events import DomainError

ToolHandler = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


@dataclass(frozen=True)
class MCPToolDefinition:
    name: str
    description: str
    preconditions: list[dict[str, Any]]
    request_schema: dict[str, Any]


class MCPTools:
    def __init__(self, event_store: EventStore) -> None:
        self._event_store = event_store
        self._registry: dict[str, tuple[MCPToolDefinition, ToolHandler]] = {}
        self._register_defaults()

    def list_definitions(self) -> list[MCPToolDefinition]:
        return [item[0] for item in self._registry.values()]

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        entry = self._registry.get(name)
        if entry is None:
            return _error_payload(
                tool_name=name,
                error_type="not_found",
                error_code="tool_not_found",
                message=f"Unknown MCP tool: {name}",
                details={"known_tools": sorted(self._registry.keys())},
                suggested_action="Use list_tools and call one of the registered tool names.",
                retryable=False,
            )

        definition, handler = entry
        try:
            _validate_arguments(name, arguments, definition.request_schema)
        except DomainError as exc:
            return _error_payload(
                tool_name=name,
                error_type="validation_error",
                error_code="invalid_request",
                message=str(exc),
                details={"schema": definition.request_schema},
                suggested_action="Fix request fields to satisfy the tool schema.",
                retryable=False,
            )

        try:
            return await handler(arguments)
        except DomainError as exc:
            message = str(exc)
            error_type = "domain_rejection"
            if "must" in message.lower() or "requires" in message.lower() or "already" in message.lower():
                error_type = "precondition_failed"
            return _error_payload(
                tool_name=name,
                error_type=error_type,
                error_code="domain_rule_rejected",
                message=message,
                details={"arguments": arguments},
                suggested_action="Satisfy documented preconditions, then retry the tool call.",
                retryable=False,
            )
        except Exception as exc:  # pragma: no cover - defensive fallback
            return _error_payload(
                tool_name=name,
                error_type="infrastructure_error",
                error_code="unhandled_exception",
                message=str(exc),
                details={"arguments": arguments},
                suggested_action="Inspect server logs and database connectivity, then retry.",
                retryable=True,
            )

    def _register_defaults(self) -> None:
        self._register_submit_application()
        self._register_record_credit_analysis()
        self._register_record_fraud_screening()
        self._register_record_compliance_check()
        self._register_generate_decision()
        self._register_record_human_review()
        self._register_start_agent_session()
        self._register_run_integrity_check()

    def _register(self, definition: MCPToolDefinition, handler: ToolHandler) -> None:
        self._registry[definition.name] = (definition, handler)

    def _register_submit_application(self) -> None:
        definition = MCPToolDefinition(
            name="submit_application",
            description="Submit a new loan application into the authoritative event store using domain command logic.",
            preconditions=[
                {
                    "id": "application_not_submitted",
                    "description": "application_id must not already have a submission event",
                    "suggested_next_tools": ["start_agent_session", "record_credit_analysis"],
                }
            ],
            request_schema={
                "required": {
                    "application_id": "str",
                    "applicant_id": "str",
                    "requested_amount": "number",
                },
                "optional": {"correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await handle_submit_application(
                SubmitApplicationCommand(
                    application_id=_as_str(arguments, "application_id"),
                    applicant_id=_as_str(arguments, "applicant_id"),
                    requested_amount=_as_float(arguments, "requested_amount"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="submit_application",
                result_type="command_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions={"loan_stream_version": result.loan_stream_version},
            )

        self._register(definition, _handler)

    def _register_record_credit_analysis(self) -> None:
        definition = MCPToolDefinition(
            name="record_credit_analysis",
            description="Record credit analysis completion for both loan and agent-session streams atomically.",
            preconditions=[
                {
                    "id": "session_started",
                    "description": "start_agent_session must have loaded context before completion",
                    "suggested_next_tools": ["record_fraud_screening", "record_compliance_check"],
                },
                {
                    "id": "application_submitted",
                    "description": "submit_application must already be recorded",
                    "suggested_next_tools": ["submit_application"],
                },
            ],
            request_schema={
                "required": {
                    "application_id": "str",
                    "session_id": "str",
                    "decision": "str",
                    "score_band": "str",
                },
                "optional": {"model_version": "str", "correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await handle_credit_analysis_completed(
                CreditAnalysisCompletedCommand(
                    application_id=_as_str(arguments, "application_id"),
                    session_id=_as_str(arguments, "session_id"),
                    decision=_as_str(arguments, "decision"),
                    score_band=_as_str(arguments, "score_band"),
                    model_version=_as_optional_str(arguments, "model_version"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="record_credit_analysis",
                result_type="command_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions={
                    "loan_stream_version": result.loan_stream_version,
                    "session_stream_version": result.session_stream_version,
                },
            )

        self._register(definition, _handler)

    def _register_record_fraud_screening(self) -> None:
        definition = MCPToolDefinition(
            name="record_fraud_screening",
            description="Record fraud-screening compliance outcome for an application in the compliance stream.",
            preconditions=[
                {
                    "id": "compliance_initialized",
                    "description": "compliance record must be initialized before checks",
                    "suggested_next_tools": ["record_compliance_check"],
                }
            ],
            request_schema={
                "required": {"application_id": "str", "outcome": "str"},
                "optional": {"details": "dict", "correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            application_id = _as_str(arguments, "application_id")
            await _ensure_compliance_initialized(
                event_store=self._event_store,
                application_id=application_id,
                correlation_id=_as_optional_str(arguments, "correlation_id"),
                causation_id=_as_optional_str(arguments, "causation_id"),
            )
            result = await handle_record_fraud_screening(
                RecordFraudScreeningCommand(
                    application_id=application_id,
                    outcome=_as_str(arguments, "outcome"),
                    details=_as_optional_dict(arguments, "details"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="record_fraud_screening",
                result_type="governance_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions=result.stream_versions,
            )

        self._register(definition, _handler)

    def _register_record_compliance_check(self) -> None:
        definition = MCPToolDefinition(
            name="record_compliance_check",
            description="Record a named compliance check outcome in the compliance stream using domain rules.",
            preconditions=[
                {
                    "id": "compliance_initialized",
                    "description": "compliance record must be initialized before checks",
                    "suggested_next_tools": ["record_fraud_screening", "generate_decision"],
                }
            ],
            request_schema={
                "required": {
                    "application_id": "str",
                    "check_name": "str",
                    "outcome": "str",
                },
                "optional": {"details": "dict", "correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            application_id = _as_str(arguments, "application_id")
            await _ensure_compliance_initialized(
                event_store=self._event_store,
                application_id=application_id,
                correlation_id=_as_optional_str(arguments, "correlation_id"),
                causation_id=_as_optional_str(arguments, "causation_id"),
            )
            result = await handle_record_compliance_check(
                RecordComplianceCheckCommand(
                    application_id=application_id,
                    check_name=_as_str(arguments, "check_name"),
                    outcome=_as_str(arguments, "outcome"),
                    details=_as_optional_dict(arguments, "details"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="record_compliance_check",
                result_type="governance_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions=result.stream_versions,
            )

        self._register(definition, _handler)

    def _register_generate_decision(self) -> None:
        definition = MCPToolDefinition(
            name="generate_decision",
            description="Finalize compliance-readiness decision when required checks are complete and passing.",
            preconditions=[
                {
                    "id": "checks_complete",
                    "description": "required compliance checks must exist and have no failing outcomes",
                    "suggested_next_tools": ["record_compliance_check", "record_human_review"],
                }
            ],
            request_schema={
                "required": {"application_id": "str", "reason": "str"},
                "optional": {"correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await handle_generate_decision(
                GenerateDecisionCommand(
                    application_id=_as_str(arguments, "application_id"),
                    reason=_as_str(arguments, "reason"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="generate_decision",
                result_type="governance_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions=result.stream_versions,
            )

        self._register(definition, _handler)

    def _register_record_human_review(self) -> None:
        definition = MCPToolDefinition(
            name="record_human_review",
            description="Record human review as an auditable governance event linked to persisted lifecycle history.",
            preconditions=[
                {
                    "id": "decision_available",
                    "description": "an application lifecycle event must exist for auditable linkage",
                    "suggested_next_tools": ["generate_decision", "run_integrity_check"],
                }
            ],
            request_schema={
                "required": {
                    "application_id": "str",
                    "reviewer_id": "str",
                    "review_outcome": "str",
                },
                "optional": {
                    "notes": "str",
                    "audit_ledger_id": "str",
                    "correlation_id": "str",
                    "causation_id": "str",
                },
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await handle_record_human_review(
                RecordHumanReviewCommand(
                    application_id=_as_str(arguments, "application_id"),
                    reviewer_id=_as_str(arguments, "reviewer_id"),
                    review_outcome=_as_str(arguments, "review_outcome"),
                    notes=_as_optional_str(arguments, "notes"),
                    audit_ledger_id=_as_optional_str(arguments, "audit_ledger_id"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="record_human_review",
                result_type="governance_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions=result.stream_versions,
            )

        self._register(definition, _handler)

    def _register_start_agent_session(self) -> None:
        definition = MCPToolDefinition(
            name="start_agent_session",
            description="Initialize agent-session context so guarded lifecycle steps can execute safely.",
            preconditions=[
                {
                    "id": "session_not_started",
                    "description": "session context must not already be loaded",
                    "suggested_next_tools": ["submit_application", "record_credit_analysis"],
                }
            ],
            request_schema={
                "required": {
                    "session_id": "str",
                    "context_source": "str",
                },
                "optional": {"model_version": "str", "correlation_id": "str", "causation_id": "str"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            result = await handle_start_agent_session(
                StartAgentSessionCommand(
                    session_id=_as_str(arguments, "session_id"),
                    context_source=_as_str(arguments, "context_source"),
                    model_version=_as_optional_str(arguments, "model_version"),
                    correlation_id=_as_optional_str(arguments, "correlation_id"),
                    causation_id=_as_optional_str(arguments, "causation_id"),
                ),
                self._event_store,
            )
            return _success_payload(
                tool_name="start_agent_session",
                result_type="governance_result",
                stream_ids=list(result.stream_ids),
                appended_event_count=result.appended_event_count,
                stream_versions=result.stream_versions,
            )

        self._register(definition, _handler)

    def _register_run_integrity_check(self) -> None:
        definition = MCPToolDefinition(
            name="run_integrity_check",
            description="Run deterministic integrity-chain verification over persisted event history.",
            preconditions=[
                {
                    "id": "history_available",
                    "description": "event history may be empty; empty history returns valid baseline result",
                    "suggested_next_tools": ["submit_application", "record_human_review"],
                }
            ],
            request_schema={
                "required": {},
                "optional": {"after_global_position": "int", "limit": "int"},
            },
        )

        async def _handler(arguments: dict[str, Any]) -> dict[str, Any]:
            after_global_position = int(arguments.get("after_global_position", 0))
            limit = int(arguments.get("limit", 1000))
            events = await self._event_store.load_all_raw(after_global_position=after_global_position, limit=limit)
            expected_chain = build_integrity_chain(events)
            result = verify_integrity_chain(events, expected_chain)
            tail_hash = expected_chain[-1].link_hash if expected_chain else None
            return _success_payload(
                tool_name="run_integrity_check",
                result_type="integrity_result",
                stream_ids=[],
                appended_event_count=0,
                stream_versions={},
                extra={
                    "is_valid": result.is_valid,
                    "evaluated_count": result.evaluated_count,
                    "first_failing_global_position": result.first_failing_global_position,
                    "expected_hash": result.expected_hash,
                    "actual_hash": result.actual_hash,
                    "tail_hash": tail_hash,
                },
            )

        self._register(definition, _handler)


def _success_payload(
    *,
    tool_name: str,
    result_type: str,
    stream_ids: list[str],
    appended_event_count: int,
    stream_versions: dict[str, Any],
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": True,
        "tool_name": tool_name,
        "result_type": result_type,
        "stream_ids": stream_ids,
        "appended_event_count": appended_event_count,
        "stream_versions": stream_versions,
        "trace_context": {
            "stream_ids": stream_ids,
        },
    }
    if extra:
        payload.update(extra)
    return payload


def _error_payload(
    *,
    tool_name: str,
    error_type: str,
    error_code: str,
    message: str,
    details: dict[str, Any],
    suggested_action: str | None,
    retryable: bool,
) -> dict[str, Any]:
    return {
        "ok": False,
        "tool_name": tool_name,
        "error_type": error_type,
        "error_code": error_code,
        "message": message,
        "details": details,
        "suggested_action": suggested_action,
        "retryable": retryable,
    }


def _validate_arguments(tool_name: str, arguments: dict[str, Any], schema: dict[str, Any]) -> None:
    required = schema.get("required", {})
    optional = schema.get("optional", {})

    for key, expected_type in required.items():
        if key not in arguments:
            raise DomainError(f"{tool_name}: missing required field '{key}'")
        _validate_type(tool_name, key, arguments[key], expected_type)

    for key, value in arguments.items():
        expected_type = required.get(key) or optional.get(key)
        if expected_type is None:
            raise DomainError(f"{tool_name}: unexpected field '{key}'")
        _validate_type(tool_name, key, value, expected_type)


def _validate_type(tool_name: str, key: str, value: Any, expected_type: str) -> None:
    if expected_type == "str" and not isinstance(value, str):
        raise DomainError(f"{tool_name}: field '{key}' must be a string")
    if expected_type == "number" and not isinstance(value, (int, float)):
        raise DomainError(f"{tool_name}: field '{key}' must be a number")
    if expected_type == "int" and not isinstance(value, int):
        raise DomainError(f"{tool_name}: field '{key}' must be an integer")
    if expected_type == "dict" and not isinstance(value, dict):
        raise DomainError(f"{tool_name}: field '{key}' must be an object")


def _as_str(arguments: dict[str, Any], key: str) -> str:
    value = arguments.get(key)
    if not isinstance(value, str) or not value.strip():
        raise DomainError(f"field '{key}' must be a non-empty string")
    return value.strip()


def _as_optional_str(arguments: dict[str, Any], key: str) -> str | None:
    value = arguments.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise DomainError(f"field '{key}' must be a string when provided")
    stripped = value.strip()
    return stripped or None


def _as_float(arguments: dict[str, Any], key: str) -> float:
    value = arguments.get(key)
    if not isinstance(value, (int, float)):
        raise DomainError(f"field '{key}' must be a number")
    return float(value)


def _as_optional_dict(arguments: dict[str, Any], key: str) -> dict[str, Any] | None:
    value = arguments.get(key)
    if value is None:
        return None
    if not isinstance(value, dict):
        raise DomainError(f"field '{key}' must be an object when provided")
    return value


async def _ensure_compliance_initialized(
    *,
    event_store: EventStore,
    application_id: str,
    correlation_id: str | None,
    causation_id: str | None,
) -> None:
    compliance_stream_id = f"compliance:{application_id.strip()}"
    if await event_store.stream_version(compliance_stream_id) > 0:
        return
    await handle_initialize_compliance_record(
        InitializeComplianceRecordCommand(
            application_id=application_id,
            correlation_id=correlation_id,
            causation_id=causation_id,
        ),
        event_store,
    )
