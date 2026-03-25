# Design Notes

## Feature 6: Upcasting, Integrity, and Gas Town Recovery

### Upcasting tradeoff

- Decision: apply upcasting on EventStore read paths.
- Benefit: all replay/recovery callers receive current-shape events consistently.
- Tradeoff: slightly higher read-time compute cost.
- Constraint: persisted rows are never rewritten.

### Inference tradeoff

- Decision: deterministic-only inference for new fields.
- Benefit: avoids fabricated history semantics.
- Tradeoff: more `null` values in legacy upcasted views.
- Mitigation: include explicit inference notes for transparency.

### Integrity chain tradeoff

- Decision: SHA-256 link chain in global event order.
- Benefit: tamper-evident and deterministic verification with first-failure localization.
- Tradeoff: verification is O(n) over evaluated events.
- Constraint: hash input uses canonical persisted event material only.

### Recovery tradeoff

- Decision: reconstruct context from persisted event history only.
- Benefit: crash-safe, replayable, and authoritative.
- Tradeoff: requires explicit reconciliation handling for partial workflows.
- Safety rule: unresolved intermediate states return `NEEDS_RECONCILIATION`.
