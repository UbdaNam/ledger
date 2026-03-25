from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.event_store import EventStore
from src.integrity.gas_town import reconstruct_agent_context
from src.models.events import DomainError
from src.projections.daemon import ProjectionDaemon


@dataclass(frozen=True)
class MCPResourceTemplate:
    uri_template: str
    description: str
    loaded_from: str


class MCPResources:
    def __init__(self, event_store: EventStore) -> None:
        self._event_store = event_store
        self._projection_daemon = ProjectionDaemon(event_store)
        self._templates = [
            MCPResourceTemplate(
                uri_template="ledger://applications/{id}",
                description="Application summary read model from projection table.",
                loaded_from="projection",
            ),
            MCPResourceTemplate(
                uri_template="ledger://applications/{id}/compliance",
                description="Application compliance/audit projection document.",
                loaded_from="projection",
            ),
            MCPResourceTemplate(
                uri_template="ledger://applications/{id}/audit-trail",
                description="Direct audit trail stream-history view (approved exception).",
                loaded_from="stream_exception",
            ),
            MCPResourceTemplate(
                uri_template="ledger://agents/{id}/performance",
                description="Agent/session performance projection view.",
                loaded_from="projection",
            ),
            MCPResourceTemplate(
                uri_template="ledger://agents/{id}/sessions/{session_id}",
                description="Direct session replay/recovery view (approved exception).",
                loaded_from="stream_exception",
            ),
            MCPResourceTemplate(
                uri_template="ledger://ledger/health",
                description="Ledger health and projection lag summary.",
                loaded_from="projection",
            ),
        ]

    def list_templates(self) -> list[MCPResourceTemplate]:
        return list(self._templates)

    async def read(self, uri: str) -> dict[str, Any]:
        normalized_uri = uri.strip()
        if not normalized_uri:
            raise DomainError("resource uri must not be empty")

        if normalized_uri == "ledger://ledger/health":
            return await self._read_ledger_health(normalized_uri)

        if normalized_uri.startswith("ledger://applications/"):
            suffix = normalized_uri[len("ledger://applications/") :]
            if suffix.endswith("/compliance"):
                app_id = suffix[: -len("/compliance")]
                return await self._read_application_compliance(normalized_uri, app_id)
            if suffix.endswith("/audit-trail"):
                app_id = suffix[: -len("/audit-trail")]
                return await self._read_application_audit_trail(normalized_uri, app_id)
            return await self._read_application(normalized_uri, suffix)

        if normalized_uri.startswith("ledger://agents/"):
            suffix = normalized_uri[len("ledger://agents/") :]
            if "/sessions/" in suffix:
                agent_id, session_id = suffix.split("/sessions/", maxsplit=1)
                return await self._read_agent_session(normalized_uri, agent_id, session_id)
            if suffix.endswith("/performance"):
                agent_id = suffix[: -len("/performance")]
                return await self._read_agent_performance(normalized_uri, agent_id)

        raise DomainError(f"unsupported resource uri: {normalized_uri}")

    async def _read_application(self, uri: str, application_id: str) -> dict[str, Any]:
        normalized_application_id = application_id.strip()
        row = await self._event_store.fetchrow(
            """
            SELECT
                application_id,
                submitted,
                credit_analysis_completed,
                last_credit_decision,
                compliance_status,
                compliance_ready,
                last_correlation_id,
                last_causation_id,
                last_event_global_position,
                updated_at
            FROM application_summary_projection
            WHERE application_id = $1
            """,
            normalized_application_id,
        )
        if row is None:
            raise DomainError(f"application projection not found for application_id={normalized_application_id}")

        return {
            "uri": uri,
            "resource_type": "application_summary",
            "loaded_from": "projection",
            "as_of_global_position": int(row["last_event_global_position"]),
            "data": dict(row),
        }

    async def _read_application_compliance(self, uri: str, application_id: str) -> dict[str, Any]:
        normalized_application_id = application_id.strip()
        row = await self._event_store.fetchrow(
            """
            SELECT
                view_id,
                application_id,
                audit_ledger_id,
                compliance_status,
                readiness_reason,
                audit_entry_count,
                latest_linked_stream_id,
                latest_linked_event_reference,
                last_correlation_id,
                last_causation_id,
                last_event_global_position,
                updated_at
            FROM compliance_audit_projection
            WHERE view_id = $1
            """,
            f"app:{normalized_application_id}",
        )
        if row is None:
            raise DomainError(f"compliance projection not found for application_id={normalized_application_id}")

        return {
            "uri": uri,
            "resource_type": "application_compliance",
            "loaded_from": "projection",
            "as_of_global_position": int(row["last_event_global_position"]),
            "data": dict(row),
        }

    async def _read_application_audit_trail(self, uri: str, application_id: str) -> dict[str, Any]:
        normalized_application_id = application_id.strip()
        audit_stream_id = f"audit:{normalized_application_id}"
        events = await self._event_store.load_stream_raw(audit_stream_id)
        data = [
            {
                "event_id": str(event.event_id),
                "stream_id": event.stream_id,
                "stream_position": event.stream_position,
                "global_position": event.global_position,
                "event_type": event.event_type,
                "event_version": event.event_version,
                "payload": event.payload,
                "metadata": event.metadata,
                "recorded_at": event.recorded_at.isoformat(),
            }
            for event in events
        ]

        as_of_global_position = events[-1].global_position if events else None
        return {
            "uri": uri,
            "resource_type": "application_audit_trail",
            "loaded_from": "stream_exception",
            "as_of_global_position": as_of_global_position,
            "data": {
                "application_id": normalized_application_id,
                "audit_stream_id": audit_stream_id,
                "events": data,
            },
        }

    async def _read_agent_performance(self, uri: str, agent_id: str) -> dict[str, Any]:
        normalized_agent_id = agent_id.strip()
        rows = await self._event_store.fetch(
            """
            SELECT
                session_id,
                context_loaded,
                credit_analysis_completed,
                model_version,
                completion_count,
                last_decision,
                last_correlation_id,
                last_causation_id,
                last_event_global_position,
                updated_at
            FROM agent_performance_projection
            WHERE session_id = $1 OR session_id LIKE $2
            ORDER BY session_id ASC
            """,
            normalized_agent_id,
            f"{normalized_agent_id}:%",
        )

        serialized = [dict(row) for row in rows]
        as_of_global_position = max((int(row["last_event_global_position"]) for row in rows), default=None)

        return {
            "uri": uri,
            "resource_type": "agent_performance",
            "loaded_from": "projection",
            "as_of_global_position": as_of_global_position,
            "data": {
                "agent_id": normalized_agent_id,
                "rows": serialized,
            },
        }

    async def _read_agent_session(self, uri: str, agent_id: str, session_id: str) -> dict[str, Any]:
        normalized_session_id = session_id.strip()
        reconstructed = await reconstruct_agent_context(self._event_store, normalized_session_id)
        return {
            "uri": uri,
            "resource_type": "agent_session",
            "loaded_from": "stream_exception",
            "as_of_global_position": None,
            "data": {
                "agent_id": agent_id.strip(),
                "session_id": reconstructed.session_id,
                "status": reconstructed.status,
                "session_health_status": reconstructed.session_health_status,
                "last_completed_action": reconstructed.last_completed_action,
                "pending_work_items": list(reconstructed.pending_work_items),
                "pending_work_reason": reconstructed.pending_work_reason,
                "history_summary": reconstructed.history_summary,
                "critical_recent_events": list(reconstructed.critical_recent_events),
                "event_count": reconstructed.event_count,
            },
        }

    async def _read_ledger_health(self, uri: str) -> dict[str, Any]:
        max_global_position = await self._event_store.max_global_position()
        lag_snapshots = await self._projection_daemon.compute_all_lags()
        return {
            "uri": uri,
            "resource_type": "ledger_health",
            "loaded_from": "projection",
            "as_of_global_position": max_global_position,
            "data": {
                "max_global_position": max_global_position,
                "projection_lags": [
                    {
                        "projection_name": snapshot.projection_name,
                        "checkpoint_position": snapshot.checkpoint_position,
                        "max_global_position": snapshot.max_global_position,
                        "lag": snapshot.lag,
                    }
                    for snapshot in lag_snapshots
                ],
            },
        }
