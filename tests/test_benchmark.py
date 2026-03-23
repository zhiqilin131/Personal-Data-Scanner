"""Phase 7: Benchmark — 18 queries, parallel vs sequential comparison, and report generation."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.models.schemas import (
    PersonalContext,
    RoutingMode,
    ServiceStatus,
    ServiceType,
)
from src.scanner import PersonalDataScanner
from src.services import (
    CalendarService,
    GitHubService,
    GmailService,
    HealthService,
    NotionService,
    SlackService,
)


# ---------------------------------------------------------------------------
# §7.1 — Query definitions
# ---------------------------------------------------------------------------

@dataclass
class QuerySpec:
    num: int
    text: str
    expected_primary: list[ServiceType]
    category: str


QUERIES: list[QuerySpec] = [
    QuerySpec(1, "Draft a reply to my last email from Sarah", [ServiceType.GMAIL], "Single-service, specific"),
    QuerySpec(2, "Am I free for lunch tomorrow?", [ServiceType.CALENDAR], "Single-service, specific"),
    QuerySpec(3, "What did the team discuss about Q3 launch?", [ServiceType.SLACK, ServiceType.GMAIL, ServiceType.NOTION], "Multi-service, moderate"),
    QuerySpec(4, "Show me my recent GitHub pull requests", [ServiceType.GITHUB], "Single-service, specific"),
    QuerySpec(5, "How many steps did I walk today?", [ServiceType.HEALTH], "Single-service, specific"),
    QuerySpec(6, "Help me prepare for my 2pm meeting", [ServiceType.CALENDAR, ServiceType.GMAIL, ServiceType.SLACK, ServiceType.NOTION], "Multi-service, broad"),
    QuerySpec(7, "Find the Notion doc about onboarding", [ServiceType.NOTION], "Single-service, specific"),
    QuerySpec(8, "What emails did I get from the marketing team?", [ServiceType.GMAIL], "Single-service, specific"),
    QuerySpec(9, "Any Slack messages about the deployment?", [ServiceType.SLACK], "Multi-service, moderate"),
    QuerySpec(10, "What's my sleep data for this week?", [ServiceType.HEALTH], "Single-service, specific"),
    QuerySpec(11, "Summarize the open issues on the backend repo", [ServiceType.GITHUB], "Single-service, specific"),
    QuerySpec(12, "What's happening today?", [ServiceType.CALENDAR, ServiceType.GMAIL, ServiceType.SLACK], "Multi-service, broad"),
    QuerySpec(13, "Remind me what John said about the budget", [ServiceType.SLACK, ServiceType.GMAIL], "Multi-service, moderate"),
    QuerySpec(14, "Check if the CI pipeline passed for the latest commit", [ServiceType.GITHUB], "Single-service, specific"),
    QuerySpec(15, "What are my upcoming deadlines?", [ServiceType.CALENDAR, ServiceType.NOTION, ServiceType.GMAIL], "Multi-service, moderate"),
    QuerySpec(16, "Tell me everything about Project Phoenix", list(ServiceType), "Full scan"),
    QuerySpec(17, "Should I exercise today?", [ServiceType.HEALTH, ServiceType.CALENDAR], "Multi-service, moderate"),
    QuerySpec(18, "What's new?", [ServiceType.GMAIL, ServiceType.CALENDAR, ServiceType.SLACK, ServiceType.NOTION], "Ambiguous, broad"),
]

SINGLE_SERVICE_QUERY_NUMS = {1, 2, 4, 5, 7, 8, 10, 11, 14}


# ---------------------------------------------------------------------------
# Benchmark data structures
# ---------------------------------------------------------------------------

@dataclass
class BenchmarkResult:
    spec: QuerySpec
    context: PersonalContext
    parallel_time_ms: float
    sequential_time_ms: float
    speedup: float


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_services():
    """Create services with benchmark-pinned latency (minimum 50ms per §7.4)."""
    services = [
        GmailService(), CalendarService(), SlackService(),
        NotionService(), GitHubService(), HealthService(),
    ]
    for svc in services:
        lo, hi = svc.latency_range
        svc.latency_range = (max(lo, 0.05), max(hi, 0.10))
    return services


async def _measure_sequential(services, query: str, selected_types: set[ServiceType]) -> float:
    """Sum of per-service wall-clock durations, executed in a loop (not gathered)."""
    selected = [s for s in services if s.service_type in selected_types]
    total_ms = 0.0
    for svc in selected:
        start = time.perf_counter()
        await svc.query(query)
        total_ms += (time.perf_counter() - start) * 1000
    return total_ms


async def _run_all_benchmarks() -> tuple[list[BenchmarkResult], str]:
    parallel_services = _create_services()
    sequential_services = _create_services()

    scanner = PersonalDataScanner(services=parallel_services)
    results: list[BenchmarkResult] = []

    for spec in QUERIES:
        ctx = await scanner.scan(spec.text, timeout=2.0, routing_mode=RoutingMode.AUTO)
        parallel_ms = ctx.total_time_ms

        seq_ms = await _measure_sequential(
            sequential_services, spec.text, set(ctx.routing.selected_services),
        )

        speedup = seq_ms / parallel_ms if parallel_ms > 0 else 1.0
        results.append(BenchmarkResult(
            spec=spec, context=ctx,
            parallel_time_ms=parallel_ms,
            sequential_time_ms=seq_ms,
            speedup=speedup,
        ))

    report_path = _generate_report(results)
    return results, report_path


# ---------------------------------------------------------------------------
# §7.3 — Report generation
# ---------------------------------------------------------------------------

def _generate_report(results: list[BenchmarkResult]) -> str:
    multi = [r for r in results if len(r.context.routing.selected_services) > 1]
    avg_par = sum(r.parallel_time_ms for r in results) / len(results)
    avg_seq = sum(r.sequential_time_ms for r in results) / len(results)
    speedups = [r.speedup for r in multi] if multi else [1.0]
    avg_speedup = sum(speedups) / len(speedups)
    max_speedup = max(speedups)
    timeout_queries = sum(1 for r in results if r.context.timed_out_services)
    avg_services = sum(len(r.context.routing.selected_services) for r in results) / len(results)

    lines: list[str] = []
    a = lines.append

    a("# Benchmark Results\n")
    a(f"**Date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    a("**Timeout:** 2.0s")
    a("**RRF k:** 60")
    a("**Keyword weight:** 0.3\n")

    a("## Summary\n")
    a("| Metric | Value |")
    a("|--------|-------|")
    a(f"| Total queries | {len(results)} |")
    a(f"| Avg parallel time | {avg_par:.1f} ms |")
    a(f"| Avg sequential time | {avg_seq:.1f} ms |")
    a(f"| Avg speedup (multi-service) | {avg_speedup:.2f}x |")
    a(f"| Max speedup | {max_speedup:.2f}x |")
    a(f"| Queries with timeouts | {timeout_queries} |")
    a(f"| Avg services per query | {avg_services:.1f} |\n")

    a("## Per-Query Results\n")

    for r in results:
        ctx = r.context
        a(f"### Query {r.spec.num}: \"{r.spec.text}\"\n")
        mode_str = ctx.routing.mode_used.value.upper()
        svc_names = ", ".join(s.value.capitalize() for s in ctx.routing.selected_services)
        excluded = []
        for st in ServiceType:
            if st not in ctx.routing.selected_services:
                score = ctx.routing.confidence_scores.get(st, 0.0)
                excluded.append(f"{st.value.capitalize()} ({score:.2f})")
        excluded_str = ", ".join(excluded) if excluded else "None"
        timeouts_str = ", ".join(s.value for s in ctx.timed_out_services) if ctx.timed_out_services else "None"
        total_results = sum(len(resp.results) for resp in ctx.service_responses if resp.status == ServiceStatus.SUCCESS)

        a("| Field | Value |")
        a("|-------|-------|")
        a(f"| Category | {r.spec.category} |")
        a(f"| Routing mode | AUTO -> {mode_str} |")
        a(f"| Services queried | {svc_names} |")
        a(f"| Services excluded | {excluded_str} |")
        a(f"| Parallel time | {r.parallel_time_ms:.1f} ms |")
        a(f"| Sequential time | {r.sequential_time_ms:.1f} ms |")
        a(f"| Speedup | {r.speedup:.2f}x |")
        a(f"| Timeouts | {timeouts_str} |")
        a(f"| Results returned | {total_results} |\n")

        a("**Service Details:**\n")
        a("| Service | Status | Latency (ms) | Results |")
        a("|---------|--------|-------------|---------|")
        for resp in ctx.service_responses:
            status_str = resp.status.value.upper()
            a(f"| {resp.service.value.capitalize()} | {status_str} | {resp.latency_ms:.1f} | {len(resp.results)} |")
        a("")

        top3 = ctx.ranked_results[:3]
        if top3:
            a("**Top 3 Results:**\n")
            a("| Rank | Source | Title | Score |")
            a("|------|--------|-------|-------|")
            for i, ranked in enumerate(top3, 1):
                a(f"| {i} | {ranked.result.source.value.capitalize()} | {ranked.result.title[:50]} | {ranked.final_score:.3f} |")
            a("")

        a("---\n")

    report = "\n".join(lines)
    out_path = Path(__file__).resolve().parent.parent / "benchmark_results.md"
    out_path.write_text(report, encoding="utf-8")
    return str(out_path)


# ---------------------------------------------------------------------------
# Module-level benchmark execution
# ---------------------------------------------------------------------------

_results: list[BenchmarkResult] = []
_report_path: str = ""


def setup_module() -> None:
    global _results, _report_path
    data, path = asyncio.run(_run_all_benchmarks())
    _results.extend(data)
    _report_path = path


# ---------------------------------------------------------------------------
# §7.4 — Assertion tests
# ---------------------------------------------------------------------------


# Assertion 1: All 18 queries complete without exceptions
def test_all_queries_complete_without_exceptions() -> None:
    assert len(_results) == len(QUERIES) == 18
    for r in _results:
        assert isinstance(r.context, PersonalContext)


# Assertion 2: Parallel ≤ sequential for multi-service queries with sequential > 100ms
def test_parallel_leq_sequential_for_multi_service() -> None:
    for r in _results:
        n_services = len(r.context.routing.selected_services)
        if n_services > 1 and r.sequential_time_ms > 100:
            assert r.parallel_time_ms <= r.sequential_time_ms, (
                f"Query {r.spec.num} ({r.spec.text!r}): parallel {r.parallel_time_ms:.1f}ms "
                f"> sequential {r.sequential_time_ms:.1f}ms"
            )


# Assertion 3: Average speedup ≥ 1.2x across multi-service queries
def test_average_speedup_at_least_1_2x() -> None:
    multi = [r for r in _results if len(r.context.routing.selected_services) > 1]
    assert len(multi) > 0, "No multi-service queries found"
    avg = sum(r.speedup for r in multi) / len(multi)
    assert avg >= 1.2, f"Average speedup {avg:.2f}x < 1.2x"


# Assertion 4: No parallel query exceeds timeout + 200ms
def test_no_query_exceeds_timeout_plus_overhead() -> None:
    timeout_ms = 2000
    overhead_ms = 200
    for r in _results:
        assert r.parallel_time_ms <= timeout_ms + overhead_ms, (
            f"Query {r.spec.num}: {r.parallel_time_ms:.1f}ms exceeds "
            f"{timeout_ms + overhead_ms}ms limit"
        )


# Assertion 5: Non-empty ranked results when at least one service succeeds with results
def test_no_silent_failures() -> None:
    for r in _results:
        has_success_with_results = any(
            resp.status == ServiceStatus.SUCCESS and len(resp.results) > 0
            for resp in r.context.service_responses
        )
        if has_success_with_results:
            assert len(r.context.ranked_results) > 0, (
                f"Query {r.spec.num}: service returned results but ranked_results is empty"
            )


# Assertion 6: Single-service queries route to exactly 1 service
def test_single_service_queries_route_to_one() -> None:
    for r in _results:
        if r.spec.num in SINGLE_SERVICE_QUERY_NUMS:
            n = len(r.context.routing.selected_services)
            assert n == 1, (
                f"Query {r.spec.num} ({r.spec.text!r}) is single-service but "
                f"routed to {n}: {r.context.routing.selected_services}"
            )


# Assertion 7: Query 16 routes to all 6 services
def test_query_16_routes_to_all_services() -> None:
    q16 = next(r for r in _results if r.spec.num == 16)
    routed = set(q16.context.routing.selected_services)
    all_types = set(ServiceType)
    assert routed == all_types, (
        f"Query 16 routed to {routed}, expected all {all_types}"
    )


# Assertion 8: Benchmark report file generated and non-empty
def test_benchmark_report_generated() -> None:
    path = Path(_report_path)
    assert path.exists(), f"Report not found at {_report_path}"
    content = path.read_text(encoding="utf-8")
    assert len(content) > 100, "Report is too short"
    assert "# Benchmark Results" in content
    assert "## Per-Query Results" in content


# Assertion 9: Tight timeout returns partial results (timeout demonstration)
def test_timeout_returns_partial_results() -> None:
    """Demonstrates partial result handling under a tight timeout.

    Notion (300-1500ms) should time out while faster services succeed.
    This directly addresses the challenge requirement: "If a service times out,
    return partial results from the services that did respond."
    """
    scanner = PersonalDataScanner(services=_create_services())
    ctx = asyncio.run(scanner.scan(
        "Help me prepare for my 2pm meeting",
        timeout=0.2,
        routing_mode=RoutingMode.AUTO,
    ))

    success = [r for r in ctx.service_responses if r.status == ServiceStatus.SUCCESS]
    assert len(success) >= 1, "Expected at least one service to respond in time"

    assert len(ctx.timed_out_services) >= 1, "Expected at least one timeout"

    assert len(ctx.ranked_results) > 0, "Should have results from fast services"

    timed_out_set = set(ctx.timed_out_services)
    for ranked in ctx.ranked_results:
        assert ranked.result.source not in timed_out_set, (
            f"Result from timed-out service {ranked.result.source} should not appear"
        )

    _append_timeout_demo_to_report(ctx)


def _append_timeout_demo_to_report(ctx: PersonalContext) -> None:
    """Append a Timeout Demonstration section to the benchmark report."""
    report_path = Path(__file__).resolve().parent.parent / "benchmark_results.md"
    if not report_path.exists():
        return

    lines: list[str] = ["\n## Timeout Demonstration\n"]
    a = lines.append
    a(f"**Query:** \"{ctx.query}\" (timeout=200ms)\n")
    a("Demonstrates the challenge requirement: *\"A user shouldn't wait 10 seconds")
    a("because Notion is slow when Gmail already has the answer.\"*\n")

    a("| Service | Status | Latency (ms) | Results |")
    a("|---------|--------|-------------|---------|")
    for resp in ctx.service_responses:
        a(f"| {resp.service.value.capitalize()} | {resp.status.value.upper()} | {resp.latency_ms:.0f} | {len(resp.results)} |")
    a("")

    n_success = sum(1 for r in ctx.service_responses if r.status == ServiceStatus.SUCCESS)
    n_results = len(ctx.ranked_results)
    timed_out = ", ".join(s.value.capitalize() for s in ctx.timed_out_services)
    svc_word = "service" if n_success == 1 else "services"
    a(f"**Partial results:** {n_results} results ranked from {n_success} {svc_word}.")
    a(f"{timed_out} timed out but the user still gets answers from the remaining services.")

    report_path.write_text(
        report_path.read_text(encoding="utf-8") + "\n".join(lines) + "\n",
        encoding="utf-8",
    )
