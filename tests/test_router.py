from __future__ import annotations

import pytest

from src.models.schemas import RoutingDecision, RoutingMode, ServiceType
from src.router.relevance import RelevanceRouter


@pytest.fixture
def router() -> RelevanceRouter:
    return RelevanceRouter()


# ---------- Test 1: Strong single-service intent (Gmail) ----------

def test_draft_reply_routes_to_gmail_only(router: RelevanceRouter) -> None:
    decision = router.route("Draft a reply to my last email from Sarah")
    assert decision.selected_services == [ServiceType.GMAIL]


# ---------- Test 2: Calendar-specific intent ----------

def test_am_i_free_routes_to_calendar_only(router: RelevanceRouter) -> None:
    decision = router.route("Am I free for lunch tomorrow?")
    assert decision.selected_services == [ServiceType.CALENDAR]


# ---------- Test 3: Multi-service broad query ----------

def test_team_discussed_q3_routes_to_slack_and_more(router: RelevanceRouter) -> None:
    decision = router.route("Summarize what my team discussed about Q3 launch")
    assert ServiceType.SLACK in decision.selected_services
    assert len(decision.selected_services) >= 2


# ---------- Test 4: Meeting prep = broad scan ----------

def test_prepare_for_meeting_routes_broadly(router: RelevanceRouter) -> None:
    decision = router.route("Help me prepare for my 2pm meeting")
    for svc in [ServiceType.CALENDAR, ServiceType.GMAIL, ServiceType.SLACK, ServiceType.NOTION]:
        assert svc in decision.selected_services, f"{svc.value} missing from meeting prep routing"


# ---------- Test 5: Health-specific ----------

def test_heart_rate_routes_to_health_only(router: RelevanceRouter) -> None:
    decision = router.route("What's my heart rate today?")
    assert ServiceType.HEALTH in decision.selected_services
    non_health = [s for s in decision.selected_services if s != ServiceType.HEALTH]
    assert len(non_health) == 0, f"Unexpected services: {non_health}"


# ---------- Test 6: GitHub-specific ----------

def test_review_pr_routes_to_github_only(router: RelevanceRouter) -> None:
    decision = router.route("Review the PR for the auth module")
    assert decision.selected_services == [ServiceType.GITHUB]


# ---------- Test 7: Ambiguous → broad scan ----------

def test_whats_new_routes_broadly(router: RelevanceRouter) -> None:
    decision = router.route("What's new?")
    assert len(decision.selected_services) >= 4


# ---------- Test 8: Maximally broad ----------

def test_everything_about_phoenix_routes_to_all_services(router: RelevanceRouter) -> None:
    decision = router.route("Tell me everything about Project Phoenix")
    assert set(decision.selected_services) == set(ServiceType)


# ---------- Test 9: Fallback guarantee ----------

def test_nonsensical_query_never_returns_empty(router: RelevanceRouter) -> None:
    decision = router.route("asdf jkl")
    assert len(decision.selected_services) >= 1


# ---------- Test 10: Reasoning populated for every selected service ----------

def test_reasoning_populated_for_all_selected(router: RelevanceRouter) -> None:
    decision = router.route("Help me prepare for my 2pm meeting")
    for svc in decision.selected_services:
        assert svc in decision.reasoning
        assert len(decision.reasoning[svc]) > 0, f"Empty reasoning for {svc.value}"


# ---------- Test 11: Excluded services have exclusion reasoning ----------

def test_excluded_services_have_reasoning(router: RelevanceRouter) -> None:
    decision = router.route("Draft a reply to my last email from Sarah")
    all_excluded = set(ServiceType) - set(decision.selected_services)
    for svc in all_excluded:
        assert svc in decision.excluded_services, f"Missing exclusion reason for {svc.value}"
        assert len(decision.excluded_services[svc]) > 0


# ---------- Test 12: Confidence scores in [0.0, 1.0] ----------

def test_confidence_scores_in_valid_range(router: RelevanceRouter) -> None:
    for query in [
        "Draft a reply to my last email",
        "What's new?",
        "Tell me everything about Project Phoenix",
        "asdf jkl",
    ]:
        decision = router.route(query)
        for svc, score in decision.confidence_scores.items():
            assert 0.0 <= score <= 1.0, (
                f"Score {score} for {svc.value} on query {query!r} out of range"
            )


# ---------- Test 13: NARROW returns fewer services than BROAD ----------

def test_narrow_returns_fewer_than_broad(router: RelevanceRouter) -> None:
    ambiguous_query = "Summarize what my team discussed about Q3 launch"
    narrow = router.route(ambiguous_query, mode=RoutingMode.NARROW)
    broad = router.route(ambiguous_query, mode=RoutingMode.BROAD)
    assert len(narrow.selected_services) <= len(broad.selected_services)


# ---------- Test 14: AUTO on specific query behaves like NARROW ----------

def test_auto_on_specific_query_resolves_to_narrow(router: RelevanceRouter) -> None:
    query = "Draft a reply to my last email from Sarah"
    auto_decision = router.route(query, mode=RoutingMode.AUTO)
    narrow_decision = router.route(query, mode=RoutingMode.NARROW)
    assert auto_decision.mode_used == RoutingMode.NARROW
    assert set(auto_decision.selected_services) == set(narrow_decision.selected_services)


# ---------- Test 15: AUTO on ambiguous query behaves like BROAD ----------

def test_auto_on_ambiguous_query_resolves_to_broad(router: RelevanceRouter) -> None:
    query = "asdf jkl"
    auto_decision = router.route(query, mode=RoutingMode.AUTO)
    assert auto_decision.mode_used == RoutingMode.BROAD


# ---------- Test 16: mode_used reflects effective mode, not input ----------

def test_mode_used_reflects_effective_mode(router: RelevanceRouter) -> None:
    specific = router.route("Draft a reply to my last email", mode=RoutingMode.AUTO)
    assert specific.mode_used == RoutingMode.NARROW, (
        f"Expected NARROW for specific query, got {specific.mode_used}"
    )

    ambiguous = router.route("What's new?", mode=RoutingMode.AUTO)
    # "new" is a broad term → breadth signal fires, but no service hits ≥0.5
    # so AUTO resolves to BROAD
    assert ambiguous.mode_used == RoutingMode.BROAD, (
        f"Expected BROAD for ambiguous query, got {ambiguous.mode_used}"
    )

    explicit_narrow = router.route("What's new?", mode=RoutingMode.NARROW)
    assert explicit_narrow.mode_used == RoutingMode.NARROW, (
        "Explicit NARROW mode should be preserved"
    )
