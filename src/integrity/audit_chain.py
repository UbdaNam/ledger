from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Sequence

from src.models.events import StoredEvent

GENESIS_PREVIOUS_HASH = "0" * 64


@dataclass(frozen=True)
class IntegrityChainLink:
    global_position: int
    event_fingerprint: str
    previous_link_hash: str
    link_hash: str


@dataclass(frozen=True)
class IntegrityVerificationResult:
    is_valid: bool
    evaluated_count: int
    first_failing_global_position: int | None
    expected_hash: str | None
    actual_hash: str | None



def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def event_fingerprint(event: StoredEvent) -> str:
    canonical_payload = json.dumps(event.payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    canonical_metadata = json.dumps(event.metadata, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    material = json.dumps(
        {
            "event_id": str(event.event_id),
            "stream_id": event.stream_id,
            "stream_position": event.stream_position,
            "global_position": event.global_position,
            "event_type": event.event_type,
            "event_version": event.event_version,
            "payload": canonical_payload,
            "metadata": canonical_metadata,
            "recorded_at": event.recorded_at.isoformat(),
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return _sha256_hex(material)


def build_integrity_chain(
    events: Sequence[StoredEvent],
    *,
    genesis_hash: str = GENESIS_PREVIOUS_HASH,
) -> list[IntegrityChainLink]:
    links: list[IntegrityChainLink] = []
    previous_hash = genesis_hash

    for event in events:
        fingerprint = event_fingerprint(event)
        link_hash = _sha256_hex(previous_hash + fingerprint)
        links.append(
            IntegrityChainLink(
                global_position=event.global_position,
                event_fingerprint=fingerprint,
                previous_link_hash=previous_hash,
                link_hash=link_hash,
            )
        )
        previous_hash = link_hash

    return links


def verify_integrity_chain(
    events: Sequence[StoredEvent],
    expected_chain: Sequence[IntegrityChainLink],
    *,
    genesis_hash: str = GENESIS_PREVIOUS_HASH,
) -> IntegrityVerificationResult:
    recomputed = build_integrity_chain(events, genesis_hash=genesis_hash)

    if len(recomputed) != len(expected_chain):
        failing_position = None
        if recomputed:
            failing_position = recomputed[min(len(recomputed), len(expected_chain)) - 1].global_position
        return IntegrityVerificationResult(
            is_valid=False,
            evaluated_count=min(len(recomputed), len(expected_chain)),
            first_failing_global_position=failing_position,
            expected_hash=None,
            actual_hash=None,
        )

    for index, (actual, expected) in enumerate(zip(recomputed, expected_chain, strict=True), start=1):
        if actual.link_hash != expected.link_hash:
            return IntegrityVerificationResult(
                is_valid=False,
                evaluated_count=index,
                first_failing_global_position=actual.global_position,
                expected_hash=expected.link_hash,
                actual_hash=actual.link_hash,
            )

    return IntegrityVerificationResult(
        is_valid=True,
        evaluated_count=len(recomputed),
        first_failing_global_position=None,
        expected_hash=None,
        actual_hash=None,
    )
