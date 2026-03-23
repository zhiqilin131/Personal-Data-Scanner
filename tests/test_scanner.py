from __future__ import annotations

import asyncio

import pytest

from src.models.schemas import (
    PersonalContext,
    RoutingMode,
    ServiceResult,
    ServiceStatus,
    ServiceType,
)
from src.ranking.fusion import ResultRanker
from src.router.relevance import RelevanceRouter
from src.scanner import PersonalDataScanner
from src.services import (
    CalendarService,
    GitHubService,
    GmailService,
    HealthService,
    MCPService,
    NotionService,
    SlackService,
)
from src.services.base import MCPService as MCPServiceBase


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class ErrorService(MCPServiceBase):
    """A service that always raises, for testing partial-failure isolation."""

    service_type = ServiceType.GITHUB
    latency_range = (0.0, 0.0)
    data_pool: list[dict] = []

    def __init__(self, service_type: ServiceType = ServiceType.GITHUB, seed: int = 42) -> None:
        super().__init__(seed)
        self.service_type = service_type

    def _get_searchable_text(self, item: dict) -> str:
        return ""

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id("error"), source=self.service_type,
            title="err", snippet="err", timestamp=self._now(), local_score=0.0,
        )

    async def query(self, query: str, top_k: int = 5) -> list[ServiceResult]:
        raise RuntimeError("Connector unavailable")


def _default_scanner() -> PersonalDataScanner:
    return PersonalDataScanner()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


# ---------- Test 1: Full pipeline, single service ----------

@pytest.mark.asyncio
async def test_single_service_scan_returns_gmail_results() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Draft a reply to my last email")
    assert isinstance(ctx, PersonalContext)
    assert ctx.query == "Draft a reply to my last email"
    assert ServiceType.GMAIL in ctx.routing.selected_services
    gmail_resp = [r for r in ctx.service_responses if r.service == ServiceType.GMAIL]
    assert len(gmail_resp) == 1
    assert gmail_resp[0].status == ServiceStatus.SUCCESS
    assert len(gmail_resp[0].results) > 0


# ---------- Test 2: Full pipeline, multi-service ----------

@pytest.mark.asyncio
async def test_multi_service_scan_returns_ranked_results() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Help me prepare for my meeting")
    assert len(ctx.routing.selected_services) >= 3
    sources_in_results = {r.result.source for r in ctx.ranked_results}
    assert len(sources_in_results) >= 2, "Expected results from multiple services"
    assert len(ctx.ranked_results) > 0


# ---------- Test 3: Timeout resilience ----------

@pytest.mark.asyncio
async def test_very_short_timeout_does_not_crash() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Help me prepare for my meeting", timeout=0.05)
    assert isinstance(ctx, PersonalContext)
    # Some or all may have timed out — that's fine, no crash is the assertion


# ---------- Test 4: Mode passthrough ----------

@pytest.mark.asyncio
async def test_narrow_produces_fewer_services_than_broad() -> None:
    scanner = _default_scanner()
    query = "Summarize what my team discussed about Q3 launch"
    narrow_ctx = await scanner.scan(query, routing_mode=RoutingMode.NARROW)
    broad_ctx = await scanner.scan(query, routing_mode=RoutingMode.BROAD)
    assert len(narrow_ctx.routing.selected_services) <= len(broad_ctx.routing.selected_services)


# ---------- Test 5: Timing instrumentation ----------

@pytest.mark.asyncio
async def test_total_time_populated_and_reasonable() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Draft a reply to my last email", timeout=2.0)
    assert ctx.total_time_ms > 0
    assert ctx.total_time_ms < 2500  # timeout + some overhead


# ---------- Test 6: Timeout reporting ----------

@pytest.mark.asyncio
async def test_timed_out_services_reported() -> None:
    scanner = _default_scanner()
    # Notion has 300-1500ms latency; 0.01s timeout should cause it to time out
    ctx = await scanner.scan("Find the Notion doc about onboarding", timeout=0.01)
    # The model_validator auto-computes timed_out_services from service_responses
    timed_out_statuses = [r for r in ctx.service_responses if r.status == ServiceStatus.TIMEOUT]
    assert len(ctx.timed_out_services) == len(timed_out_statuses)


# ---------- Test 7: Error reporting ----------

@pytest.mark.asyncio
async def test_errored_services_reported() -> None:
    services = [
        GmailService(),
        ErrorService(ServiceType.GITHUB),
    ]
    scanner = PersonalDataScanner(services=services)
    ctx = await scanner.scan("Review the PR for the auth module")
    assert ServiceType.GITHUB in ctx.errored_services


# ---------- Test 8: Sort invariant through pipeline ----------

@pytest.mark.asyncio
async def test_ranked_results_sorted_descending() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Help me prepare for my meeting")
    if len(ctx.ranked_results) > 1:
        scores = [r.final_score for r in ctx.ranked_results]
        assert scores == sorted(scores, reverse=True)


# ---------- Test 9: Response count matches routed services ----------

@pytest.mark.asyncio
async def test_response_count_matches_routing() -> None:
    scanner = _default_scanner()
    ctx = await scanner.scan("Draft a reply to my last email")
    assert len(ctx.service_responses) == len(ctx.routing.selected_services)


# ---------- Test 10: Partial failure isolation ----------

@pytest.mark.asyncio
async def test_error_service_isolated_from_others() -> None:
    services = [
        GmailService(),
        SlackService(),
        ErrorService(ServiceType.GITHUB),
    ]
    scanner = PersonalDataScanner(services=services)
    ctx = await scanner.scan("Tell me everything about Project Phoenix")
    # GitHub errored but Gmail and Slack should still return results
    assert ServiceType.GITHUB in ctx.errored_services
    success_responses = [r for r in ctx.service_responses if r.status == ServiceStatus.SUCCESS]
    assert len(success_responses) >= 1
    assert len(ctx.ranked_results) > 0


# ---------- Test 11: Dependency injection ----------

@pytest.mark.asyncio
async def test_custom_router_is_used() -> None:
    class NarrowRouter(RelevanceRouter):
        def route(self, query, mode=RoutingMode.AUTO):
            decision = super().route(query, mode=RoutingMode.NARROW)
            return decision

    scanner = PersonalDataScanner(router=NarrowRouter())
    ctx = await scanner.scan("Tell me everything about Project Phoenix")
    # NarrowRouter forces NARROW mode, which should select fewer services
    assert ctx.routing.mode_used == RoutingMode.NARROW


# ---------- Test 12: Determinism ----------

@pytest.mark.asyncio
async def test_two_scans_produce_same_routing_and_results() -> None:
    scanner = _default_scanner()
    query = "Draft a reply to my last email from Sarah"
    ctx1 = await scanner.scan(query)
    ctx2 = await scanner.scan(query)
    assert ctx1.routing.selected_services == ctx2.routing.selected_services
    ids1 = sorted(r.result.result_id for r in ctx1.ranked_results)
    ids2 = sorted(r.result.result_id for r in ctx2.ranked_results)
    assert ids1 == ids2
