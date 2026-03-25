from __future__ import annotations

from src.mcp.server import LedgerMCPServer


async def run_mcp_lifecycle(
    server: LedgerMCPServer,
    *,
    application_id: str,
    session_id: str,
    correlation_id: str = "mcp-lifecycle-correlation",
) -> list[dict]:
    steps: list[tuple[str, dict]] = [
        (
            "start_agent_session",
            {
                "session_id": session_id,
                "context_source": "mcp-lifecycle",
                "model_version": "credit-v1",
                "correlation_id": correlation_id,
            },
        ),
        (
            "submit_application",
            {
                "application_id": application_id,
                "applicant_id": "applicant-mcp",
                "requested_amount": 15000.0,
                "correlation_id": correlation_id,
            },
        ),
        (
            "record_credit_analysis",
            {
                "application_id": application_id,
                "session_id": session_id,
                "decision": "approved",
                "score_band": "A",
                "model_version": "credit-v1",
                "correlation_id": correlation_id,
            },
        ),
        (
            "record_fraud_screening",
            {
                "application_id": application_id,
                "outcome": "pass",
                "details": {"vendor": "internal"},
                "correlation_id": correlation_id,
            },
        ),
        (
            "record_compliance_check",
            {
                "application_id": application_id,
                "check_name": "kyc",
                "outcome": "pass",
                "correlation_id": correlation_id,
            },
        ),
        (
            "generate_decision",
            {
                "application_id": application_id,
                "reason": "all checks completed",
                "correlation_id": correlation_id,
            },
        ),
        (
            "record_human_review",
            {
                "application_id": application_id,
                "reviewer_id": "reviewer-1",
                "review_outcome": "approved",
                "notes": "manual review completed",
                "correlation_id": correlation_id,
            },
        ),
    ]

    results: list[dict] = []
    for tool_name, args in steps:
        result = await server.call_tool(tool_name, args)
        results.append(result)
    return results
