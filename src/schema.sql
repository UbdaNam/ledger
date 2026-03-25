-- Event Store Core schema (Feature 1)
-- PostgreSQL 16+

BEGIN;

CREATE TABLE IF NOT EXISTS event_streams (
    stream_id TEXT PRIMARY KEY,
    stream_type TEXT,
    current_version BIGINT NOT NULL DEFAULT 0 CHECK (current_version >= 0),
    is_archived BOOLEAN NOT NULL DEFAULT FALSE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    archived_at TIMESTAMPTZ NULL
);

CREATE TABLE IF NOT EXISTS events (
    global_position BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id UUID NOT NULL UNIQUE,
    stream_id TEXT NOT NULL REFERENCES event_streams(stream_id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    stream_position BIGINT NOT NULL CHECK (stream_position > 0),
    event_type TEXT NOT NULL,
    event_version INTEGER NOT NULL CHECK (event_version > 0),
    payload JSONB NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_events_stream_position UNIQUE (stream_id, stream_position)
);

CREATE INDEX IF NOT EXISTS idx_events_stream_order ON events (stream_id, stream_position);
CREATE INDEX IF NOT EXISTS idx_events_global_order ON events (global_position);
CREATE INDEX IF NOT EXISTS idx_events_recorded_at ON events (recorded_at);

CREATE TABLE IF NOT EXISTS projection_checkpoints (
    projection_name TEXT PRIMARY KEY,
    last_seen_global_position BIGINT NOT NULL DEFAULT 0 CHECK (last_seen_global_position >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_projection_checkpoints_updated_at
ON projection_checkpoints (updated_at);

CREATE TABLE IF NOT EXISTS application_summary_projection (
    application_id TEXT PRIMARY KEY,
    submitted BOOLEAN NOT NULL DEFAULT FALSE,
    credit_analysis_completed BOOLEAN NOT NULL DEFAULT FALSE,
    last_credit_decision TEXT NULL,
    compliance_status TEXT NULL,
    compliance_ready BOOLEAN NOT NULL DEFAULT FALSE,
    last_correlation_id TEXT NULL,
    last_causation_id TEXT NULL,
    last_event_global_position BIGINT NOT NULL DEFAULT 0 CHECK (last_event_global_position >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_application_summary_last_event_position
ON application_summary_projection (last_event_global_position);

CREATE TABLE IF NOT EXISTS agent_performance_projection (
    session_id TEXT PRIMARY KEY,
    context_loaded BOOLEAN NOT NULL DEFAULT FALSE,
    credit_analysis_completed BOOLEAN NOT NULL DEFAULT FALSE,
    model_version TEXT NULL,
    completion_count BIGINT NOT NULL DEFAULT 0 CHECK (completion_count >= 0),
    last_decision TEXT NULL,
    last_correlation_id TEXT NULL,
    last_causation_id TEXT NULL,
    last_event_global_position BIGINT NOT NULL DEFAULT 0 CHECK (last_event_global_position >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_performance_last_event_position
ON agent_performance_projection (last_event_global_position);

CREATE TABLE IF NOT EXISTS compliance_audit_projection (
    view_id TEXT PRIMARY KEY,
    application_id TEXT NULL,
    audit_ledger_id TEXT NULL,
    compliance_status TEXT NULL,
    readiness_reason TEXT NULL,
    audit_entry_count BIGINT NOT NULL DEFAULT 0 CHECK (audit_entry_count >= 0),
    latest_linked_stream_id TEXT NULL,
    latest_linked_event_reference TEXT NULL,
    last_correlation_id TEXT NULL,
    last_causation_id TEXT NULL,
    last_event_global_position BIGINT NOT NULL DEFAULT 0 CHECK (last_event_global_position >= 0),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_compliance_audit_application_id
ON compliance_audit_projection (application_id);

CREATE INDEX IF NOT EXISTS idx_compliance_audit_audit_ledger_id
ON compliance_audit_projection (audit_ledger_id);

CREATE INDEX IF NOT EXISTS idx_compliance_audit_last_event_position
ON compliance_audit_projection (last_event_global_position);

CREATE TABLE IF NOT EXISTS outbox (
    outbox_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id UUID NOT NULL UNIQUE,
    stream_id TEXT NOT NULL,
    global_position BIGINT NOT NULL,
    payload JSONB NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'sent', 'failed')),
    available_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ NULL,
    CONSTRAINT fk_outbox_event_id FOREIGN KEY (event_id) REFERENCES events(event_id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_outbox_pending ON outbox (status, available_at, outbox_id);
CREATE INDEX IF NOT EXISTS idx_outbox_global_position ON outbox (global_position);

CREATE OR REPLACE FUNCTION touch_event_streams_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_touch_event_streams_updated_at ON event_streams;
CREATE TRIGGER trg_touch_event_streams_updated_at
BEFORE UPDATE ON event_streams
FOR EACH ROW
EXECUTE FUNCTION touch_event_streams_updated_at();

DROP TRIGGER IF EXISTS trg_touch_projection_checkpoints_updated_at ON projection_checkpoints;
CREATE TRIGGER trg_touch_projection_checkpoints_updated_at
BEFORE UPDATE ON projection_checkpoints
FOR EACH ROW
EXECUTE FUNCTION touch_event_streams_updated_at();

DROP TRIGGER IF EXISTS trg_touch_application_summary_projection_updated_at ON application_summary_projection;
CREATE TRIGGER trg_touch_application_summary_projection_updated_at
BEFORE UPDATE ON application_summary_projection
FOR EACH ROW
EXECUTE FUNCTION touch_event_streams_updated_at();

DROP TRIGGER IF EXISTS trg_touch_agent_performance_projection_updated_at ON agent_performance_projection;
CREATE TRIGGER trg_touch_agent_performance_projection_updated_at
BEFORE UPDATE ON agent_performance_projection
FOR EACH ROW
EXECUTE FUNCTION touch_event_streams_updated_at();

DROP TRIGGER IF EXISTS trg_touch_compliance_audit_projection_updated_at ON compliance_audit_projection;
CREATE TRIGGER trg_touch_compliance_audit_projection_updated_at
BEFORE UPDATE ON compliance_audit_projection
FOR EACH ROW
EXECUTE FUNCTION touch_event_streams_updated_at();

CREATE OR REPLACE FUNCTION prevent_event_mutation()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'events table is append-only and immutable';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_events_no_update ON events;
CREATE TRIGGER trg_events_no_update
BEFORE UPDATE ON events
FOR EACH ROW
EXECUTE FUNCTION prevent_event_mutation();

DROP TRIGGER IF EXISTS trg_events_no_delete ON events;
CREATE TRIGGER trg_events_no_delete
BEFORE DELETE ON events
FOR EACH ROW
EXECUTE FUNCTION prevent_event_mutation();

COMMIT;
