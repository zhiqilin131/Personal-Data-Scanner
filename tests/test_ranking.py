from __future__ import annotations

import time
from datetime import datetime, timezone

import pytest

from src.models.schemas import (
    RankedResult,
    RoutingDecision,
    RoutingMode,
    ServiceResponse,
    ServiceResult,
    ServiceStatus,
    ServiceType,
)
from src.ranking.fusion import ResultRanker


FIXED_TS = datetime(2026, 3, 22, 12, 0, tzinfo=timezone.utc)


def _result(rid: str, source: ServiceType, title: str = "", snippet: str = "") -> ServiceResult:
    return ServiceResult(
        result_id=rid,
        source=source,
        title=title or f"Title {rid}",
        snippet=snippet or f"Snippet {rid}",
        timestamp=FIXED_TS,
        local_score=0.5,
    )


def _success_response(
    service: ServiceType, results: list[ServiceResult], reason: str = "test"
) -> ServiceResponse:
    return ServiceResponse(
        service=service,
        status=ServiceStatus.SUCCESS,
        latency_ms=100.0,
        reason_selected=reason,
        results=results,
    )


def _timeout_response(service: ServiceType) -> ServiceResponse:
    return ServiceResponse(
        service=service,
        status=ServiceStatus.TIMEOUT,
        latency_ms=2000.0,
        reason_selected="test",
        error_message="Timed out",
    )


def _routing(
    services: list[ServiceType],
    confidences: dict[ServiceType, float] | None = None,
) -> RoutingDecision:
    if confidences is None:
        confidences = {s: 0.8 for s in services}
    return RoutingDecision(
        query="test",
        mode_used=RoutingMode.AUTO,
        selected_services=services,
        reasoning={s: "test" for s in services},
        excluded_services={},
        confidence_scores=confidences,
    )


# ===================================================================
# RRF Core (Tests 1-5)
# ===================================================================


def test_rrf_1_service_3_results_exact_scores() -> None:
    """Hand-computed RRF: 1 service, 3 results → 1/61, 1/62, 1/63."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("a", ServiceType.GMAIL),
            _result("b", ServiceType.GMAIL),
            _result("c", ServiceType.GMAIL),
        ]),
    ]
    routing = _routing([ServiceType.GMAIL])
    rrf = ranker._compute_rrf_scores(responses, routing)
    assert rrf["a"] == pytest.approx(1 / 61)
    assert rrf["b"] == pytest.approx(1 / 62)
    assert rrf["c"] == pytest.approx(1 / 63)


def test_rrf_2_services_shared_result_accumulates() -> None:
    """Shared result_id at rank 1 in both → 2/61."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("shared", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("shared", ServiceType.SLACK)]),
    ]
    routing = _routing([ServiceType.GMAIL, ServiceType.SLACK])
    rrf = ranker._compute_rrf_scores(responses, routing)
    assert rrf["shared"] == pytest.approx(2 / 61)


def test_rrf_mixed_ranks_accumulate() -> None:
    """Result at rank 1 in service A, rank 5 in service B → 1/61 + 1/65."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    filler = [_result(f"f{i}", ServiceType.SLACK) for i in range(4)]
    responses = [
        _success_response(ServiceType.GMAIL, [_result("x", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, filler + [_result("x", ServiceType.SLACK)]),
    ]
    routing = _routing([ServiceType.GMAIL, ServiceType.SLACK])
    rrf = ranker._compute_rrf_scores(responses, routing)
    assert rrf["x"] == pytest.approx(1 / 61 + 1 / 65)


def test_single_service_preserves_input_order() -> None:
    """Single service → RRF degenerates to rank-only (same order as input)."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("first", ServiceType.GMAIL),
            _result("second", ServiceType.GMAIL),
            _result("third", ServiceType.GMAIL),
        ]),
    ]
    ranked = ranker.rank("query", responses)
    assert [r.result.result_id for r in ranked] == ["first", "second", "third"]


def test_rrf_scores_bounded() -> None:
    """All raw RRF scores ≤ N_services / (k + 1)."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    n_services = 3
    shared = _result("shared", ServiceType.GMAIL)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("shared", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("shared", ServiceType.SLACK)]),
        _success_response(ServiceType.NOTION, [_result("shared", ServiceType.NOTION)]),
    ]
    routing = _routing([ServiceType.GMAIL, ServiceType.SLACK, ServiceType.NOTION])
    rrf = ranker._compute_rrf_scores(responses, routing)
    upper_bound = n_services / (60 + 1)
    for score in rrf.values():
        assert score <= upper_bound + 1e-9


# ===================================================================
# Weighted RRF (Tests 6-8)
# ===================================================================


def test_weighted_rrf_higher_confidence_contributes_more() -> None:
    """use_weighted_rrf=True: service with 0.8 confidence > service with 0.3 at same rank."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=True)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("g1", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("s1", ServiceType.SLACK)]),
    ]
    routing = _routing(
        [ServiceType.GMAIL, ServiceType.SLACK],
        confidences={ServiceType.GMAIL: 0.8, ServiceType.SLACK: 0.3},
    )
    rrf = ranker._compute_rrf_scores(responses, routing)
    assert rrf["g1"] > rrf["s1"]
    assert rrf["g1"] == pytest.approx(0.8 / 61)
    assert rrf["s1"] == pytest.approx(0.3 / 61)


def test_unweighted_rrf_equal_contributions() -> None:
    """use_weighted_rrf=False: same scenario as #6 but contributions are equal."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("g1", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("s1", ServiceType.SLACK)]),
    ]
    routing = _routing(
        [ServiceType.GMAIL, ServiceType.SLACK],
        confidences={ServiceType.GMAIL: 0.8, ServiceType.SLACK: 0.3},
    )
    rrf = ranker._compute_rrf_scores(responses, routing)
    assert rrf["g1"] == pytest.approx(rrf["s1"])


def test_weighted_rrf_all_ones_equals_unweighted() -> None:
    """All confidences = 1.0 → same as unweighted."""
    responses = [
        _success_response(ServiceType.GMAIL, [_result("g1", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("s1", ServiceType.SLACK)]),
    ]
    routing = _routing(
        [ServiceType.GMAIL, ServiceType.SLACK],
        confidences={ServiceType.GMAIL: 1.0, ServiceType.SLACK: 1.0},
    )
    weighted = ResultRanker(rrf_k=60, use_weighted_rrf=True)._compute_rrf_scores(responses, routing)
    unweighted = ResultRanker(rrf_k=60, use_weighted_rrf=False)._compute_rrf_scores(responses, routing)
    assert weighted["g1"] == pytest.approx(unweighted["g1"])
    assert weighted["s1"] == pytest.approx(unweighted["s1"])


# ===================================================================
# Keyword Boost (Tests 9-11)
# ===================================================================


def test_keyword_score_three_of_four_tokens() -> None:
    """Result matching 3/4 query tokens → 0.75."""
    ranker = ResultRanker()
    result = _result("r1", ServiceType.GMAIL, title="Q3 launch discuss", snippet="timeline")
    score = ranker._compute_keyword_score("team discuss Q3 launch", result)
    # query tokens (after stopwords): {team, discuss, q3, launch}
    # result tokens: {q3, launch, discuss, timeline}
    # overlap: {discuss, q3, launch} = 3/4 = 0.75
    assert score == pytest.approx(0.75)


def test_keyword_score_zero_overlap() -> None:
    """Result matching 0 query tokens → 0.0."""
    ranker = ResultRanker()
    result = _result("r1", ServiceType.GMAIL, title="Dentist appointment", snippet="downtown")
    score = ranker._compute_keyword_score("quantum physics lecture", result)
    assert score == pytest.approx(0.0)


def test_stopwords_excluded_from_query_tokens() -> None:
    """Stopwords in query don't count toward the token set."""
    ranker = ResultRanker()
    result = _result("r1", ServiceType.GMAIL, title="launch plan", snippet="overview")
    # "what is the" are all stopwords
    score_with_stopwords = ranker._compute_keyword_score("what is the launch plan", result)
    score_without = ranker._compute_keyword_score("launch plan", result)
    assert score_with_stopwords == pytest.approx(score_without)


# ===================================================================
# Score Combination (Tests 12-15)
# ===================================================================


def test_keyword_weight_zero_equals_pure_rrf() -> None:
    """keyword_weight=0.0: final_score == normalized RRF score."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("a", ServiceType.GMAIL, title="Q3 launch", snippet="plan"),
        ]),
    ]
    ranked = ranker.rank("Q3 launch plan", responses)
    # Only one result → normalized RRF = 1.0, keyword_weight=0 → final = 1.0
    assert ranked[0].final_score == pytest.approx(1.0)
    assert ranked[0].keyword_score > 0  # keyword computed but not used in final


def test_keyword_weight_one_equals_pure_keyword() -> None:
    """keyword_weight=1.0: final_score == keyword_score."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=1.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("a", ServiceType.GMAIL, title="Q3 launch", snippet="plan"),
        ]),
    ]
    ranked = ranker.rank("Q3 launch plan", responses)
    assert ranked[0].final_score == pytest.approx(ranked[0].keyword_score)


def test_keyword_breaks_ties() -> None:
    """High keyword overlap outranks low overlap when RRF scores are tied."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.3, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("low_kw", ServiceType.GMAIL, title="Dentist visit", snippet="downtown office"),
        ]),
        _success_response(ServiceType.SLACK, [
            _result("high_kw", ServiceType.SLACK, title="Q3 launch discuss", snippet="team update"),
        ]),
    ]
    ranked = ranker.rank("team discuss Q3 launch", responses)
    # Both at rank 1 in their respective services → same RRF. Keyword breaks tie.
    assert ranked[0].result.result_id == "high_kw"
    assert ranked[-1].result.result_id == "low_kw"


def test_cross_source_result_outranks_single_source() -> None:
    """Result in 2 services outranks result in 1 service (same keyword scores)."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("shared", ServiceType.GMAIL, title="X", snippet="Y"),
            _result("only_gmail", ServiceType.GMAIL, title="X", snippet="Y"),
        ]),
        _success_response(ServiceType.SLACK, [
            _result("shared", ServiceType.SLACK, title="X", snippet="Y"),
        ]),
    ]
    ranked = ranker.rank("anything", responses)
    shared_rank = next(r for r in ranked if r.result.result_id == "shared")
    single_rank = next(r for r in ranked if r.result.result_id == "only_gmail")
    assert shared_rank.final_score > single_rank.final_score


# ===================================================================
# Output Invariants (Tests 16-19)
# ===================================================================


def test_output_sorted_descending_by_final_score() -> None:
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.3, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("a", ServiceType.GMAIL, title="Q3 launch", snippet="plan"),
            _result("b", ServiceType.GMAIL, title="Dentist", snippet="appointment"),
            _result("c", ServiceType.GMAIL, title="Budget review", snippet="Q4 numbers"),
        ]),
    ]
    ranked = ranker.rank("Q3 launch plan", responses)
    scores = [r.final_score for r in ranked]
    assert scores == sorted(scores, reverse=True)


def test_stable_sort_for_tied_scores() -> None:
    """Results with identical final_scores maintain insertion order."""
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    # 3 results from 3 services, all at rank 1, no keyword differentiation
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("g", ServiceType.GMAIL, title="X", snippet="Y"),
        ]),
        _success_response(ServiceType.SLACK, [
            _result("s", ServiceType.SLACK, title="X", snippet="Y"),
        ]),
        _success_response(ServiceType.NOTION, [
            _result("n", ServiceType.NOTION, title="X", snippet="Y"),
        ]),
    ]
    ranked = ranker.rank("query", responses)
    # All have same score → stable sort preserves insertion order: g, s, n
    ids = [r.result.result_id for r in ranked]
    assert ids == ["g", "s", "n"]


def test_contributing_services_populated() -> None:
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("shared", ServiceType.GMAIL)]),
        _success_response(ServiceType.SLACK, [_result("shared", ServiceType.SLACK)]),
        _success_response(ServiceType.NOTION, [_result("only_notion", ServiceType.NOTION)]),
    ]
    ranked = ranker.rank("query", responses)
    shared_r = next(r for r in ranked if r.result.result_id == "shared")
    notion_r = next(r for r in ranked if r.result.result_id == "only_notion")
    assert set(shared_r.contributing_services) == {ServiceType.GMAIL, ServiceType.SLACK}
    assert notion_r.contributing_services == [ServiceType.NOTION]


def test_all_sub_scores_populated() -> None:
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.3, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("a", ServiceType.GMAIL, title="Launch", snippet="Q3"),
        ]),
    ]
    ranked = ranker.rank("Q3 launch", responses)
    for r in ranked:
        assert isinstance(r.rrf_score, float)
        assert isinstance(r.keyword_score, float)
        assert isinstance(r.final_score, float)
        assert r.rrf_score > 0


# ===================================================================
# Edge Cases (Tests 20-24)
# ===================================================================


def test_empty_input_returns_empty() -> None:
    ranker = ResultRanker()
    assert ranker.rank("query", []) == []


def test_all_timeouts_returns_empty() -> None:
    ranker = ResultRanker()
    responses = [
        _timeout_response(ServiceType.GMAIL),
        _timeout_response(ServiceType.SLACK),
    ]
    assert ranker.rank("query", responses) == []


def test_partial_success_only_includes_successful() -> None:
    ranker = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    responses = [
        _success_response(ServiceType.GMAIL, [_result("g1", ServiceType.GMAIL)]),
        _timeout_response(ServiceType.SLACK),
        _timeout_response(ServiceType.NOTION),
    ]
    ranked = ranker.rank("query", responses)
    assert len(ranked) == 1
    assert ranked[0].result.result_id == "g1"


def test_k_parameter_sensitivity() -> None:
    """Smaller k increases the gap between rank 1 and rank 5."""
    responses = [
        _success_response(ServiceType.GMAIL, [
            _result("r1", ServiceType.GMAIL),
            _result("r2", ServiceType.GMAIL),
            _result("r3", ServiceType.GMAIL),
            _result("r4", ServiceType.GMAIL),
            _result("r5", ServiceType.GMAIL),
        ]),
    ]
    routing = _routing([ServiceType.GMAIL])

    ranker_k60 = ResultRanker(rrf_k=60, keyword_weight=0.0, use_weighted_rrf=False)
    rrf_60 = ranker_k60._compute_rrf_scores(responses, routing)
    gap_60 = rrf_60["r1"] - rrf_60["r5"]

    ranker_k10 = ResultRanker(rrf_k=10, keyword_weight=0.0, use_weighted_rrf=False)
    rrf_10 = ranker_k10._compute_rrf_scores(responses, routing)
    gap_10 = rrf_10["r1"] - rrf_10["r5"]

    assert gap_10 > gap_60, "Smaller k should produce larger rank-position gaps"


def test_large_result_set_performance() -> None:
    """100+ results across services completes in < 50ms."""
    results_per_service = 20
    services = [ServiceType.GMAIL, ServiceType.SLACK, ServiceType.NOTION,
                ServiceType.CALENDAR, ServiceType.GITHUB, ServiceType.HEALTH]
    responses = []
    for svc in services:
        results = [
            _result(f"{svc.value}-{i}", svc, title=f"Result {i}", snippet=f"Content {i}")
            for i in range(results_per_service)
        ]
        responses.append(_success_response(svc, results))

    ranker = ResultRanker(rrf_k=60, keyword_weight=0.3, use_weighted_rrf=True)
    routing = _routing(services)

    start = time.perf_counter()
    ranked = ranker.rank("test query about results", responses, routing)
    elapsed_ms = (time.perf_counter() - start) * 1000

    assert len(ranked) == results_per_service * len(services)
    assert elapsed_ms < 50, f"Ranking took {elapsed_ms:.1f}ms, expected < 50ms"
