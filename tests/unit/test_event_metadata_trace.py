from __future__ import annotations

import pytest

from src.models.events import (
    CAUSATION_ID_KEY,
    CORRELATION_ID_KEY,
    DomainError,
    normalize_trace_metadata,
)


def test_normalize_trace_metadata_uses_defaults_when_missing() -> None:
    metadata = normalize_trace_metadata(
        {},
        default_correlation_id="corr-1",
        default_causation_id="cause-1",
    )

    assert metadata[CORRELATION_ID_KEY] == "corr-1"
    assert metadata[CAUSATION_ID_KEY] == "cause-1"


def test_normalize_trace_metadata_preserves_explicit_values() -> None:
    metadata = normalize_trace_metadata(
        {
            CORRELATION_ID_KEY: "corr-explicit",
            CAUSATION_ID_KEY: "cause-explicit",
            "other": "value",
        },
        default_correlation_id="corr-default",
        default_causation_id="cause-default",
    )

    assert metadata[CORRELATION_ID_KEY] == "corr-explicit"
    assert metadata[CAUSATION_ID_KEY] == "cause-explicit"
    assert metadata["other"] == "value"


@pytest.mark.parametrize(
    "metadata, expected",
    [
        ({CORRELATION_ID_KEY: "", CAUSATION_ID_KEY: "cause"}, "correlation_id"),
        ({CORRELATION_ID_KEY: "corr", CAUSATION_ID_KEY: ""}, "causation_id"),
    ],
)
def test_normalize_trace_metadata_rejects_empty_values(metadata: dict, expected: str) -> None:
    with pytest.raises(DomainError, match=expected):
        normalize_trace_metadata(
            metadata,
            default_correlation_id="corr-default",
            default_causation_id="cause-default",
        )
