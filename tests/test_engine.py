from __future__ import annotations

import asyncio
import time

import pytest

from src.engine.parallel import ParallelQueryEngine
from src.models.schemas import (
    RoutingDecision,
    RoutingMode,
    ServiceResponse,
    ServiceResult,
    ServiceStatus,
    ServiceType,
)
from src.services.base import MCPService


# ---------------------------------------------------------------------------
# Test fixtures: controllable mock services
# ---------------------------------------------------------------------------

class FastService(MCPService):
    """Returns instantly with deterministic results."""

    service_type = ServiceType.GMAIL
    latency_range = (0.0, 0.0)
    data_pool: list[dict] = []

    def __init__(
        self,
        service_type: ServiceType = ServiceType.GMAIL,
        seed: int = 42,
    ) -> None:
        super().__init__(seed)
        self.service_type = service_type

    def _get_searchable_text(self, item: dict) -> str:
        return ""

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id("fast"),
            source=self.service_type,
            title="fast result",
            snippet="instant",
            timestamp=self._now(),
            local_score=score,
        )

    async def query(self, query: str, top_k: int = 5) -> list[ServiceResult]:
        return [
            ServiceResult(
                result_id=self._make_id(f"fast:{query}:{i}"),
                source=self.service_type,
                title=f"Result for: {query[:20]}",
                snippet="fast response",
                timestamp=self._now(),
                local_score=0.8 - i * 0.1,
            )
            for i in range(min(top_k, 3))
        ]


class SlowService(MCPService):
    """Sleeps for a configurable duration before returning."""

    service_type = ServiceType.NOTION
    latency_range = (0.0, 0.0)
    data_pool: list[dict] = []

    def __init__(
        self,
        delay: float = 5.0,
        service_type: ServiceType = ServiceType.NOTION,
        seed: int = 42,
    ) -> None:
        super().__init__(seed)
        self.delay = delay
        self.service_type = service_type

    def _get_searchable_text(self, item: dict) -> str:
        return ""

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id("slow"),
            source=self.service_type,
            title="slow result",
            snippet="delayed",
            timestamp=self._now(),
            local_score=score,
        )

    async def query(self, query: str, top_k: int = 5) -> list[ServiceResult]:
        await asyncio.sleep(self.delay)
        return [
            ServiceResult(
                result_id=self._make_id(f"slow:{query}"),
                source=self.service_type,
                title="Slow result",
                snippet="arrived late",
                timestamp=self._now(),
                local_score=0.5,
            )
        ]


class ErrorService(MCPService):
    """Raises an exception on query."""

    service_type = ServiceType.GITHUB
    latency_range = (0.0, 0.0)
    data_pool: list[dict] = []

    def __init__(
        self,
        service_type: ServiceType = ServiceType.GITHUB,
        seed: int = 42,
    ) -> None:
        super().__init__(seed)
        self.service_type = service_type

    def _get_searchable_text(self, item: dict) -> str:
        return ""

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id("error"),
            source=self.service_type,
            title="error",
            snippet="error",
            timestamp=self._now(),
            local_score=0.0,
        )

    async def query(self, query: str, top_k: int = 5) -> list[ServiceResult]:
        raise RuntimeError("Connector unavailable")


def _make_routing_decision(
    services: list[MCPService],
) -> RoutingDecision:
    selected = [svc.service_type for svc in services]
    return RoutingDecision(
        query="test query",
        mode_used=RoutingMode.AUTO,
        selected_services=selected,
        reasoning={svc.service_type: f"test reason for {svc.service_type.value}" for svc in services},
        excluded_services={},
        confidence_scores={svc.service_type: 0.8 for svc in services},
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

# ---------- Test 1: Happy path ----------

@pytest.mark.asyncio
async def test_fast_services_all_succeed() -> None:
    services = [
        FastService(ServiceType.GMAIL),
        FastService(ServiceType.CALENDAR),
        FastService(ServiceType.SLACK),
    ]
    engine = ParallelQueryEngine(default_timeout=2.0)
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert all(r.status == ServiceStatus.SUCCESS for r in responses)
    assert all(len(r.results) > 0 for r in responses)


# ---------- Test 2: Timeout handling ----------

@pytest.mark.asyncio
async def test_slow_service_times_out() -> None:
    services = [SlowService(delay=5.0)]
    engine = ParallelQueryEngine(default_timeout=0.1)
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert len(responses) == 1
    assert responses[0].status == ServiceStatus.TIMEOUT
    assert responses[0].results == []
    assert "Timed out" in (responses[0].error_message or "")


# ---------- Test 3: Partial results (mix of fast and slow) ----------

@pytest.mark.asyncio
async def test_mix_fast_slow_returns_partial_results() -> None:
    services = [
        FastService(ServiceType.GMAIL),
        SlowService(delay=5.0, service_type=ServiceType.NOTION),
        FastService(ServiceType.SLACK),
    ]
    engine = ParallelQueryEngine(default_timeout=0.3)
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert responses[0].status == ServiceStatus.SUCCESS
    assert responses[1].status == ServiceStatus.TIMEOUT
    assert responses[2].status == ServiceStatus.SUCCESS


# ---------- Test 4: Parallelism is real (wall-clock bounded) ----------

@pytest.mark.asyncio
async def test_total_time_bounded_by_timeout() -> None:
    services = [
        SlowService(delay=0.15, service_type=ServiceType.GMAIL),
        SlowService(delay=0.15, service_type=ServiceType.CALENDAR),
        SlowService(delay=0.15, service_type=ServiceType.SLACK),
    ]
    engine = ParallelQueryEngine(default_timeout=2.0)
    start = time.perf_counter()
    await engine.execute("test", services, _make_routing_decision(services))
    elapsed = time.perf_counter() - start
    # Sequential would take ~0.45s; parallel should be ~0.15s + overhead
    assert elapsed < 0.15 + 0.1, f"Took {elapsed:.3f}s, expected < 0.25s"


# ---------- Test 5: Output count contract ----------

@pytest.mark.asyncio
async def test_response_count_matches_input() -> None:
    for n in [1, 3, 5]:
        services = [FastService(ServiceType(list(ServiceType)[i % 6].value)) for i in range(n)]
        engine = ParallelQueryEngine()
        responses = await engine.execute("test", services, _make_routing_decision(services))
        assert len(responses) == n


# ---------- Test 6: Order preservation ----------

@pytest.mark.asyncio
async def test_output_order_matches_input() -> None:
    types = [ServiceType.SLACK, ServiceType.GMAIL, ServiceType.HEALTH]
    services = [FastService(t) for t in types]
    engine = ParallelQueryEngine()
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert [r.service for r in responses] == types


# ---------- Test 7: Reason passthrough ----------

@pytest.mark.asyncio
async def test_reason_selected_matches_routing() -> None:
    services = [FastService(ServiceType.GMAIL), FastService(ServiceType.SLACK)]
    routing = _make_routing_decision(services)
    engine = ParallelQueryEngine()
    responses = await engine.execute("test", services, routing)
    for resp in responses:
        expected = routing.reasoning[resp.service]
        assert resp.reason_selected == expected


# ---------- Test 8: Local ordering preserved ----------

@pytest.mark.asyncio
async def test_results_preserve_local_ordering() -> None:
    services = [FastService(ServiceType.GMAIL)]
    engine = ParallelQueryEngine()
    responses = await engine.execute("test", services, _make_routing_decision(services))
    scores = [r.local_score for r in responses[0].results]
    assert scores == sorted(scores, reverse=True)


# ---------- Test 9: Empty service list ----------

@pytest.mark.asyncio
async def test_empty_service_list() -> None:
    engine = ParallelQueryEngine()
    routing = RoutingDecision(
        query="test",
        mode_used=RoutingMode.AUTO,
        selected_services=[ServiceType.GMAIL],
        reasoning={ServiceType.GMAIL: "fallback"},
        excluded_services={},
        confidence_scores={ServiceType.GMAIL: 0.5},
    )
    responses = await engine.execute("test", [], routing)
    assert responses == []


# ---------- Test 10: All services timeout ----------

@pytest.mark.asyncio
async def test_all_services_timeout() -> None:
    services = [
        SlowService(delay=5.0, service_type=ServiceType.GMAIL),
        SlowService(delay=5.0, service_type=ServiceType.SLACK),
    ]
    engine = ParallelQueryEngine(default_timeout=0.05)
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert all(r.status == ServiceStatus.TIMEOUT for r in responses)
    assert all(r.results == [] for r in responses)


# ---------- Test 11: Exception handling ----------

@pytest.mark.asyncio
async def test_service_exception_returns_error_status() -> None:
    services = [ErrorService(ServiceType.GITHUB)]
    engine = ParallelQueryEngine()
    responses = await engine.execute("test", services, _make_routing_decision(services))
    assert len(responses) == 1
    assert responses[0].status == ServiceStatus.ERROR
    assert "Connector unavailable" in (responses[0].error_message or "")
    assert responses[0].results == []


# ---------- Test 12: latency_ms populated for all outcomes ----------

@pytest.mark.asyncio
async def test_latency_populated_for_all_responses() -> None:
    services = [
        FastService(ServiceType.GMAIL),
        SlowService(delay=5.0, service_type=ServiceType.NOTION),
        ErrorService(ServiceType.GITHUB),
    ]
    engine = ParallelQueryEngine(default_timeout=0.1)
    responses = await engine.execute("test", services, _make_routing_decision(services))
    for resp in responses:
        assert resp.latency_ms >= 0.0, f"{resp.service.value} has no latency_ms"


# ---------- Test 13: timeout_seconds overrides default_timeout ----------

@pytest.mark.asyncio
async def test_timeout_override() -> None:
    services = [SlowService(delay=0.3, service_type=ServiceType.NOTION)]
    engine = ParallelQueryEngine(default_timeout=5.0)
    # Override to 0.05s — should timeout even though default is 5s
    responses = await engine.execute(
        "test", services, _make_routing_decision(services), timeout_seconds=0.05
    )
    assert responses[0].status == ServiceStatus.TIMEOUT

    # Override to 2.0s — should succeed
    responses2 = await engine.execute(
        "test", services, _make_routing_decision(services), timeout_seconds=2.0
    )
    assert responses2[0].status == ServiceStatus.SUCCESS


# ---------- Test 14: Sequential vs parallel speedup ----------

@pytest.mark.asyncio
async def test_parallel_faster_than_sequential() -> None:
    delay = 0.1
    services = [
        SlowService(delay=delay, service_type=ServiceType.GMAIL),
        SlowService(delay=delay, service_type=ServiceType.CALENDAR),
        SlowService(delay=delay, service_type=ServiceType.SLACK),
    ]
    routing = _make_routing_decision(services)
    engine = ParallelQueryEngine(default_timeout=2.0)

    # Parallel
    start_p = time.perf_counter()
    await engine.execute("test", services, routing)
    parallel_time = time.perf_counter() - start_p

    # Sequential
    start_s = time.perf_counter()
    for svc in services:
        await engine._execute_single("test", svc, "reason", timeout=2.0)
    sequential_time = time.perf_counter() - start_s

    assert parallel_time < sequential_time, (
        f"Parallel ({parallel_time:.3f}s) should be faster than sequential ({sequential_time:.3f}s)"
    )
