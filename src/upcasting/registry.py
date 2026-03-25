from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from src.models.events import DomainError, StoredEvent


UpcastTransform = Callable[[StoredEvent], StoredEvent]


@dataclass(frozen=True)
class UpcastTransition:
    event_type: str
    from_version: int
    to_version: int
    transform: UpcastTransform


class UpcasterRegistry:
    def __init__(self) -> None:
        self._transitions: dict[tuple[str, int], UpcastTransition] = {}
        self._latest_versions: dict[str, int] = {}

    def register(self, transition: UpcastTransition) -> None:
        key = (transition.event_type, transition.from_version)
        if transition.from_version < 1:
            raise DomainError("from_version must be >= 1")
        if transition.to_version != transition.from_version + 1:
            raise DomainError("upcast transitions must be stepwise (to_version = from_version + 1)")
        if key in self._transitions:
            raise DomainError(
                f"duplicate upcast transition for {transition.event_type}@v{transition.from_version}"
            )

        self._transitions[key] = transition
        current_latest = self._latest_versions.get(transition.event_type, transition.from_version)
        if transition.to_version > current_latest:
            self._latest_versions[transition.event_type] = transition.to_version

    def register_many(self, transitions: Iterable[UpcastTransition]) -> None:
        for transition in transitions:
            self.register(transition)

    def get_target_version(self, event_type: str, current_version: int) -> int:
        latest = self._latest_versions.get(event_type)
        if latest is None:
            return current_version
        return max(current_version, latest)

    def apply_to_version(self, event: StoredEvent, target_version: int) -> StoredEvent:
        if target_version < event.event_version:
            raise DomainError("target_version must be >= source event_version")

        current = event
        while current.event_version < target_version:
            key = (current.event_type, current.event_version)
            transition = self._transitions.get(key)
            if transition is None:
                raise DomainError(
                    f"missing upcaster for event_type={current.event_type}, from_version={current.event_version}"
                )
            current = transition.transform(current)
            if current.event_version != transition.to_version:
                raise DomainError(
                    f"invalid upcaster output version for {transition.event_type}: "
                    f"expected {transition.to_version}, got {current.event_version}"
                )
        return current

    def apply_to_current(self, event: StoredEvent) -> StoredEvent:
        target_version = self.get_target_version(event.event_type, event.event_version)
        if target_version == event.event_version:
            return event
        return self.apply_to_version(event, target_version)
