from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from src.event_store import EventStore
from src.projections.agent_performance import AgentPerformanceProjection
from src.projections.application_summary import ApplicationSummaryProjection
from src.projections.compliance_audit import ComplianceAuditProjection


class ProjectionHandler(Protocol):
    projection_name: str

    async def apply_event(self, event_store: EventStore, event: Any) -> bool: ...

    async def reset(self, event_store: EventStore) -> None: ...


@dataclass(frozen=True)
class ProjectionLagSnapshot:
    projection_name: str
    checkpoint_position: int
    max_global_position: int
    lag: int


class ProjectionDaemon:
    def __init__(
        self,
        event_store: EventStore,
        *,
        projections: list[ProjectionHandler] | None = None,
        batch_size: int = 500,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be > 0")
        self._event_store = event_store
        self._batch_size = batch_size
        self._projections = projections or [
            ApplicationSummaryProjection(),
            AgentPerformanceProjection(),
            ComplianceAuditProjection(),
        ]

    @property
    def projections(self) -> tuple[ProjectionHandler, ...]:
        return tuple(self._projections)

    async def run_once(self) -> dict[str, int]:
        progress: dict[str, int] = {}

        for projection in self._projections:
            projection_name = projection.projection_name
            checkpoint = await self._event_store.ensure_projection_checkpoint(projection_name)
            events = await self._event_store.load_all(after_global_position=checkpoint, limit=self._batch_size)
            if not events:
                progress[projection_name] = 0
                continue

            processed = 0
            for event in events:
                await projection.apply_event(self._event_store, event)
                await self._event_store.advance_projection_checkpoint(projection_name, event.global_position)
                processed += 1

            progress[projection_name] = processed

        return progress

    async def run_until_caught_up(self, *, max_iterations: int = 1000) -> int:
        if max_iterations <= 0:
            raise ValueError("max_iterations must be > 0")

        iterations = 0
        while iterations < max_iterations:
            progress = await self.run_once()
            iterations += 1
            if all(count == 0 for count in progress.values()):
                break
        return iterations

    async def compute_lag(self, projection_name: str) -> ProjectionLagSnapshot:
        checkpoint = await self._event_store.ensure_projection_checkpoint(projection_name)
        max_position = await self._event_store.max_global_position()
        lag = max(max_position - checkpoint, 0)
        return ProjectionLagSnapshot(
            projection_name=projection_name,
            checkpoint_position=checkpoint,
            max_global_position=max_position,
            lag=lag,
        )

    async def compute_all_lags(self) -> list[ProjectionLagSnapshot]:
        return [
            await self.compute_lag(projection.projection_name)
            for projection in self._projections
        ]

    async def rebuild_projection(self, projection_name: str) -> None:
        for projection in self._projections:
            if projection.projection_name == projection_name:
                await projection.reset(self._event_store)
                await self._event_store.reset_projection_checkpoint(projection.projection_name)
                while True:
                    checkpoint = await self._event_store.get_projection_checkpoint(projection.projection_name)
                    events = await self._event_store.load_all(after_global_position=checkpoint, limit=self._batch_size)
                    if not events:
                        break
                    for event in events:
                        await projection.apply_event(self._event_store, event)
                        await self._event_store.advance_projection_checkpoint(projection.projection_name, event.global_position)
                return

        raise ValueError(f"unknown projection: {projection_name}")

    async def rebuild_all(self) -> None:
        for projection in self._projections:
            await self.rebuild_projection(projection.projection_name)
