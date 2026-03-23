from __future__ import annotations

import asyncio
import time

import pytest

from src.models.schemas import ServiceResult, ServiceType
from src.services import (
    CalendarService,
    GitHubService,
    GmailService,
    HealthService,
    MCPService,
    NotionService,
    SlackService,
)

ALL_SERVICE_CLASSES: list[type[MCPService]] = [
    GmailService,
    CalendarService,
    SlackService,
    NotionService,
    GitHubService,
    HealthService,
]

EXPECTED_METADATA_KEYS: dict[ServiceType, set[str]] = {
    ServiceType.GMAIL: {"sender", "to", "subject", "body_preview", "thread_id", "is_read", "labels"},
    ServiceType.CALENDAR: {"event_title", "start_time", "end_time", "attendees", "location", "is_recurring"},
    ServiceType.SLACK: {"channel", "author", "message_text", "thread_ts", "reactions", "is_thread_reply"},
    ServiceType.NOTION: {"page_title", "content_snippet", "database_name", "last_edited_by", "tags"},
    ServiceType.GITHUB: {"repo", "item_type", "title", "body_preview", "state", "labels", "author"},
    ServiceType.HEALTH: {"metric_type", "value", "unit", "date", "source_device"},
}

TARGETED_QUERIES: dict[ServiceType, str] = {
    ServiceType.GMAIL: "email from Sarah",
    ServiceType.CALENDAR: "meeting standup tomorrow",
    ServiceType.SLACK: "team discussed Q3 launch",
    ServiceType.NOTION: "onboarding handbook doc",
    ServiceType.GITHUB: "pull request auth module",
    ServiceType.HEALTH: "steps walked today",
}


def _make_service(cls: type[MCPService]) -> MCPService:
    return cls(seed=42)


def _all_services() -> list[MCPService]:
    return [_make_service(cls) for cls in ALL_SERVICE_CLASSES]


# ---------- Test 1: Return type contract ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_each_service_returns_list_of_service_results(svc: MCPService) -> None:
    query = TARGETED_QUERIES[svc.service_type]
    results = await svc.query(query)
    assert isinstance(results, list)
    for r in results:
        assert isinstance(r, ServiceResult)


# ---------- Test 2: Source attribution ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_every_result_has_correct_source(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type])
    for r in results:
        assert r.source == svc.service_type


# ---------- Test 3: Local ranking invariant ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_results_ordered_by_local_score_descending(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type])
    if len(results) > 1:
        scores = [r.local_score for r in results]
        assert scores == sorted(scores, reverse=True)


# ---------- Test 4: Keyword filtering ----------

@pytest.mark.asyncio
async def test_targeted_query_returns_relevant_results() -> None:
    gmail = _make_service(GmailService)
    results = await gmail.query("email from Sarah")
    assert len(results) > 0
    has_sarah = any("sarah" in r.metadata.get("sender", "").lower() for r in results)
    assert has_sarah, "Expected at least one result with Sarah as sender"


# ---------- Test 5: Noise rejection ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_irrelevant_query_returns_empty_or_low_scores(svc: MCPService) -> None:
    results = await svc.query("xylophone quantum entanglement medieval tapestry")
    # Either empty, or all scores very low
    for r in results:
        assert r.local_score < 0.3, f"Irrelevant query produced high score {r.local_score}"


# ---------- Test 6: Top-k enforcement ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_results_respect_top_k(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type], top_k=3)
    assert len(results) <= 3


# ---------- Test 7: Metadata schema compliance ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_metadata_contains_expected_keys(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type])
    expected_keys = EXPECTED_METADATA_KEYS[svc.service_type]
    for r in results:
        missing = expected_keys - set(r.metadata.keys())
        assert not missing, f"{svc.service_type.value}: missing metadata keys {missing}"


# ---------- Test 8: Simulated latency calibration (10 iterations, mean) ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc_cls", ALL_SERVICE_CLASSES, ids=lambda c: c.service_type.value)
async def test_mean_latency_within_configured_range(svc_cls: type[MCPService]) -> None:
    svc = svc_cls(seed=42)
    lo, hi = svc.latency_range
    durations: list[float] = []
    for i in range(10):
        s = svc_cls(seed=42 + i)
        start = time.perf_counter()
        await s.query("test query")
        elapsed = time.perf_counter() - start
        durations.append(elapsed)
    mean_duration = sum(durations) / len(durations)
    # Allow generous tolerance: mean should be within [lo*0.5, hi*3.0]
    # to account for asyncio scheduling jitter
    assert lo * 0.5 <= mean_duration <= hi * 3.0, (
        f"{svc_cls.service_type.value}: mean latency {mean_duration:.3f}s "
        f"outside [{lo * 0.5:.3f}, {hi * 3.0:.3f}]"
    )


# ---------- Test 9: local_score in [0.0, 1.0] ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_local_score_in_valid_range(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type])
    for r in results:
        assert 0.0 <= r.local_score <= 1.0, f"Score {r.local_score} out of range"


# ---------- Test 10: result_id uniqueness ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_result_ids_are_unique(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type])
    ids = [r.result_id for r in results]
    assert len(ids) == len(set(ids)), "Duplicate result_ids found"


# ---------- Test 11: Deterministic pool (reproducibility) ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc_cls", ALL_SERVICE_CLASSES, ids=lambda c: c.service_type.value)
async def test_same_seed_produces_same_data(svc_cls: type[MCPService]) -> None:
    svc1 = svc_cls(seed=99)
    svc2 = svc_cls(seed=99)
    query = TARGETED_QUERIES[svc1.service_type]
    r1 = await svc1.query(query)
    r2 = await svc2.query(query)
    # Same number of results, same titles, same scores
    assert len(r1) == len(r2)
    for a, b in zip(r1, r2):
        assert a.title == b.title
        assert a.local_score == pytest.approx(b.local_score)
        assert a.snippet == b.snippet


# ---------- Test 12: top_k=1 edge case ----------

@pytest.mark.asyncio
@pytest.mark.parametrize("svc", _all_services(), ids=lambda s: s.service_type.value)
async def test_top_k_one_returns_single_result(svc: MCPService) -> None:
    results = await svc.query(TARGETED_QUERIES[svc.service_type], top_k=1)
    assert len(results) <= 1
    if results:
        assert isinstance(results[0], ServiceResult)


# ---------- Test 13: Benchmark query coverage ----------
# Validates that every §7.1 benchmark query returns ≥1 result from its
# expected primary service. Catches data pool gaps before Phase 7.

BENCHMARK_COVERAGE: list[tuple[type[MCPService], str]] = [
    (GmailService,    "Draft a reply to my last email from Sarah"),
    (CalendarService, "Am I free for lunch tomorrow?"),
    (SlackService,    "What did the team discuss about Q3 launch?"),
    (GitHubService,   "Show me my recent GitHub pull requests"),
    (HealthService,   "How many steps did I walk today?"),
    (CalendarService, "Help me prepare for my 2pm meeting"),
    (NotionService,   "Find the Notion doc about onboarding"),
    (GmailService,    "What emails did I get from the marketing team?"),
    (SlackService,    "Any Slack messages about the deployment?"),
    (HealthService,   "What's my sleep data for this week?"),
    (GitHubService,   "Summarize the open issues on the backend repo"),
    (CalendarService, "What's happening today?"),
    (SlackService,    "Remind me what John said about the budget"),
    (GitHubService,   "Check if the CI pipeline passed for the latest commit"),
    (CalendarService, "What are my upcoming deadlines?"),
    (HealthService,   "Should I exercise today?"),
    (SlackService,    "What's new?"),
    # Query 16 targets ALL services — test each individually.
    # Health returning 0 for "Project Phoenix" is correct (no health data
    # is relevant); benchmark assertion §7.4 #5 handles empty results.
    (GmailService,    "Tell me everything about Project Phoenix"),
    (CalendarService, "Tell me everything about Project Phoenix"),
    (SlackService,    "Tell me everything about Project Phoenix"),
    (NotionService,   "Tell me everything about Project Phoenix"),
    (GitHubService,   "Tell me everything about Project Phoenix"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "svc_cls,query",
    BENCHMARK_COVERAGE,
    ids=[f"{cls.service_type.value}-q{i}" for i, (cls, _) in enumerate(BENCHMARK_COVERAGE)],
)
async def test_benchmark_query_returns_at_least_one_result(
    svc_cls: type[MCPService], query: str
) -> None:
    svc = svc_cls(seed=42)
    results = await svc.query(query)
    assert len(results) >= 1, (
        f"{svc_cls.service_type.value} returned 0 results for benchmark query: {query!r}"
    )
