from __future__ import annotations

import re
from collections import defaultdict

from src.models.schemas import (
    RankedResult,
    RoutingDecision,
    ServiceResponse,
    ServiceResult,
    ServiceStatus,
    ServiceType,
)


class ResultRanker:
    """
    Merges results from multiple services into a single ranked list
    using Reciprocal Rank Fusion (RRF) with an optional keyword boost.
    """

    _STOPWORDS: frozenset[str] = frozenset({
        "the", "a", "an", "is", "are", "was", "were", "what", "how", "who",
        "my", "me", "i", "to", "for", "in", "on", "at", "of", "and", "or",
        "do", "did", "does", "about", "this", "that", "it", "be", "been",
        "with", "from", "by", "has", "have", "had", "not", "but", "if",
        "can", "will", "just", "so", "than", "then", "there", "here",
        "any", "all", "some", "no", "up", "out", "get", "got",
    })

    def __init__(
        self,
        rrf_k: int = 60,
        keyword_weight: float = 0.3,
        use_weighted_rrf: bool = True,
    ) -> None:
        self.rrf_k = rrf_k
        self.keyword_weight = keyword_weight
        self.use_weighted_rrf = use_weighted_rrf

    def rank(
        self,
        query: str,
        service_responses: list[ServiceResponse],
        routing_decision: RoutingDecision | None = None,
    ) -> list[RankedResult]:
        # Stage 1: RRF scores (raw)
        rrf_scores = self._compute_rrf_scores(service_responses, routing_decision)

        if not rrf_scores:
            return []

        # Stage 2: Normalize to [0.0, 1.0]
        max_rrf = max(rrf_scores.values())
        if max_rrf == 0.0:
            max_rrf = 1.0
        norm_rrf = {rid: score / max_rrf for rid, score in rrf_scores.items()}

        # Collect all unique results keyed by result_id
        all_results = self._collect_results(service_responses)
        contributing = self._get_all_contributing_services(service_responses)

        # Stages 3+4: Keyword boost + combination
        ranked: list[RankedResult] = []
        for result_id, result in all_results.items():
            kw_score = self._compute_keyword_score(query, result)
            final = (
                (1 - self.keyword_weight) * norm_rrf.get(result_id, 0.0)
                + self.keyword_weight * kw_score
            )
            ranked.append(
                RankedResult(
                    result=result,
                    rrf_score=rrf_scores.get(result_id, 0.0),
                    keyword_score=kw_score,
                    final_score=final,
                    contributing_services=contributing.get(result_id, [result.source]),
                )
            )

        # Stage 5: Stable sort descending by final_score
        ranked.sort(key=lambda r: r.final_score, reverse=True)
        return ranked

    # ------------------------------------------------------------------
    # Stage 1: RRF computation
    # ------------------------------------------------------------------

    def _compute_rrf_scores(
        self,
        service_responses: list[ServiceResponse],
        routing_decision: RoutingDecision | None = None,
    ) -> dict[str, float]:
        scores: dict[str, float] = defaultdict(float)

        for response in service_responses:
            if response.status != ServiceStatus.SUCCESS:
                continue

            weight = 1.0
            if self.use_weighted_rrf and routing_decision:
                weight = routing_decision.confidence_scores.get(response.service, 1.0)

            for index, result in enumerate(response.results):
                rank = index + 1
                scores[result.result_id] += weight / (self.rrf_k + rank)

        return dict(scores)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _collect_results(
        self, service_responses: list[ServiceResponse]
    ) -> dict[str, ServiceResult]:
        results: dict[str, ServiceResult] = {}
        for response in service_responses:
            if response.status != ServiceStatus.SUCCESS:
                continue
            for result in response.results:
                if result.result_id not in results:
                    results[result.result_id] = result
        return results

    def _get_all_contributing_services(
        self, service_responses: list[ServiceResponse]
    ) -> dict[str, list[ServiceType]]:
        mapping: dict[str, list[ServiceType]] = defaultdict(list)
        for response in service_responses:
            if response.status != ServiceStatus.SUCCESS:
                continue
            for result in response.results:
                if response.service not in mapping[result.result_id]:
                    mapping[result.result_id].append(response.service)
        return dict(mapping)

    def _compute_keyword_score(self, query: str, result: ServiceResult) -> float:
        query_tokens = self._tokenize(query)
        if not query_tokens:
            return 0.0
        result_text = f"{result.title} {result.snippet}"
        result_tokens = self._tokenize(result_text)
        overlap = query_tokens & result_tokens
        return len(overlap) / len(query_tokens)

    def _tokenize(self, text: str) -> set[str]:
        tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
        return tokens - self._STOPWORDS
