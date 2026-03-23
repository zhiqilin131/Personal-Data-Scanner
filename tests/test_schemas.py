from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.models.schemas import (
    PersonalContext,
    RankedResult,
    RoutingDecision,
    RoutingMode,
    ServiceResponse,
    ServiceResult,
    ServiceStatus,
    ServiceType,
)


FIXED_TIMESTAMP = datetime(2026, 3, 22, 12, 0, tzinfo=timezone.utc)


def make_service_result(
    *,
    result_id: str = "gmail-1",
    source: ServiceType = ServiceType.GMAIL,
    title: str = "Re: Launch plan",
    snippet: str = "Here is the updated Q3 launch plan.",
    metadata: dict | None = None,
    local_score: float = 0.42,
) -> ServiceResult:
    return ServiceResult(
        result_id=result_id,
        source=source,
        title=title,
        snippet=snippet,
        timestamp=FIXED_TIMESTAMP,
        metadata=metadata or {},
        local_score=local_score,
    )


def make_routing_decision() -> RoutingDecision:
    return RoutingDecision(
        query="Summarize the Q3 launch discussion",
        mode_used=RoutingMode.BROAD,
        selected_services=[ServiceType.GMAIL, ServiceType.SLACK],
        reasoning={
            ServiceType.GMAIL: "Matched 'launch' and 'summary'.",
            ServiceType.SLACK: "Matched 'discussion' and team context.",
        },
        excluded_services={
            ServiceType.CALENDAR: "No scheduling signal.",
            ServiceType.NOTION: "No doc-specific signal.",
            ServiceType.GITHUB: "No code or repo signal.",
            ServiceType.HEALTH: "No health-related terms.",
        },
        confidence_scores={
            ServiceType.GMAIL: 0.62,
            ServiceType.SLACK: 0.79,
            ServiceType.CALENDAR: 0.08,
            ServiceType.NOTION: 0.18,
            ServiceType.GITHUB: 0.05,
            ServiceType.HEALTH: 0.01,
        },
    )


def test_service_result_constructs_with_all_fields() -> None:
    result = make_service_result(
        metadata={"sender": "alice@moccet.com", "labels": ["launch", "q3"]},
        local_score=0.9,
    )

    assert result.result_id == "gmail-1"
    assert result.source is ServiceType.GMAIL
    assert result.timestamp == FIXED_TIMESTAMP
    assert result.metadata["sender"] == "alice@moccet.com"
    assert result.local_score == pytest.approx(0.9)


def test_service_result_rejects_invalid_service_type() -> None:
    with pytest.raises(ValidationError):
        ServiceResult(
            result_id="bad-1",
            source="teams",
            title="Bad source",
            snippet="This should fail validation.",
            timestamp=FIXED_TIMESTAMP,
        )


def test_service_result_local_score_defaults_to_zero() -> None:
    result = ServiceResult(
        result_id="gmail-2",
        source=ServiceType.GMAIL,
        title="Inbox summary",
        snippet="Latest email thread.",
        timestamp=FIXED_TIMESTAMP,
    )

    assert result.local_score == pytest.approx(0.0)


def test_service_response_allows_empty_results_for_timeout() -> None:
    response = ServiceResponse(
        service=ServiceType.NOTION,
        status=ServiceStatus.TIMEOUT,
        latency_ms=2000.0,
        reason_selected="Broad query matched docs.",
        error_message="Timed out after 2.0s",
    )

    assert response.status is ServiceStatus.TIMEOUT
    assert response.results == []
    assert response.error_message == "Timed out after 2.0s"


def test_service_response_preserves_result_insertion_order() -> None:
    first = make_service_result(result_id="slack-1", source=ServiceType.SLACK)
    second = make_service_result(result_id="slack-2", source=ServiceType.SLACK)
    response = ServiceResponse(
        service=ServiceType.SLACK,
        status=ServiceStatus.SUCCESS,
        latency_ms=123.4,
        reason_selected="Matched team discussion keywords.",
        results=[first, second],
    )

    assert [result.result_id for result in response.results] == ["slack-1", "slack-2"]


def test_routing_decision_round_trips_through_json() -> None:
    decision = make_routing_decision()

    serialized = decision.model_dump_json()
    restored = RoutingDecision.model_validate_json(serialized)

    assert restored == decision
    assert restored.mode_used is RoutingMode.BROAD
    assert restored.reasoning[ServiceType.SLACK].startswith("Matched 'discussion'")


def test_ranked_result_allows_negative_final_score() -> None:
    ranked = RankedResult(
        result=make_service_result(),
        rrf_score=0.01,
        keyword_score=0.0,
        final_score=-0.25,
        contributing_services=[ServiceType.GMAIL],
    )

    assert isinstance(ranked.final_score, float)
    assert ranked.final_score == pytest.approx(-0.25)


def test_personal_context_syncs_timed_out_and_errored_services() -> None:
    # We pass empty timed_out_services / errored_services on purpose:
    # the model_validator should auto-compute them from service_responses,
    # overriding whatever the caller provides. This tests that the validator
    # is the single source of truth for failure tracking.
    success = ServiceResponse(
        service=ServiceType.GMAIL,
        status=ServiceStatus.SUCCESS,
        latency_ms=110.0,
        reason_selected="Matched reply intent.",
        results=[make_service_result()],
    )
    timeout = ServiceResponse(
        service=ServiceType.NOTION,
        status=ServiceStatus.TIMEOUT,
        latency_ms=2000.0,
        reason_selected="Broad prep query.",
        error_message="Timed out after 2.0s",
    )
    error = ServiceResponse(
        service=ServiceType.GITHUB,
        status=ServiceStatus.ERROR,
        latency_ms=90.0,
        reason_selected="Matched repo keyword.",
        error_message="Connector unavailable",
    )

    context = PersonalContext(
        query="Help me prepare for launch review",
        routing=make_routing_decision(),
        service_responses=[success, timeout, error],
        ranked_results=[
            RankedResult(
                result=success.results[0],
                rrf_score=0.016,
                keyword_score=0.5,
                final_score=0.78,
                contributing_services=[ServiceType.GMAIL],
            )
        ],
        total_time_ms=512.0,
        timed_out_services=[],
        errored_services=[],
        metadata={"benchmark": {"parallel": True}},
    )

    assert context.timed_out_services == [ServiceType.NOTION]
    assert context.errored_services == [ServiceType.GITHUB]
    assert context.service_responses[0].service is ServiceType.GMAIL


def test_routing_mode_enum_values_match_expected_strings() -> None:
    assert RoutingMode.AUTO.value == "auto"
    assert RoutingMode.BROAD.value == "broad"
    assert RoutingMode.NARROW.value == "narrow"


def test_metadata_fields_accept_nested_dicts() -> None:
    result = make_service_result(
        metadata={
            "thread": {"id": "thread-123", "participants": ["alice", "bob"]},
            "labels": ["important", "launch"],
        }
    )
    context = PersonalContext(
        query="Summarize launch updates",
        routing=make_routing_decision(),
        service_responses=[],
        ranked_results=[
            RankedResult(
                result=result,
                rrf_score=0.02,
                keyword_score=0.5,
                final_score=0.81,
                contributing_services=[ServiceType.GMAIL],
            )
        ],
        total_time_ms=88.0,
        metadata={"report": {"query_count": 18, "has_timeouts": False}},
    )

    assert result.metadata["thread"]["id"] == "thread-123"
    assert context.metadata["report"]["query_count"] == 18
