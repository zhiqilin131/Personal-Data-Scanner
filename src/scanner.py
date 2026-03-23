from __future__ import annotations

import argparse
import asyncio
import time

from src.engine.parallel import ParallelQueryEngine
from src.models.schemas import (
    PersonalContext,
    RoutingMode,
    ServiceStatus,
    ServiceType,
)
from src.ranking.fusion import ResultRanker
from src.router.relevance import RelevanceRouter
from src.services import (
    CalendarService,
    GitHubService,
    GmailService,
    HealthService,
    MCPService,
    NotionService,
    SlackService,
)


class PersonalDataScanner:
    """Top-level orchestrator: route → query → rank → package."""

    def __init__(
        self,
        services: list[MCPService] | None = None,
        router: RelevanceRouter | None = None,
        engine: ParallelQueryEngine | None = None,
        ranker: ResultRanker | None = None,
    ) -> None:
        self.services = services if services is not None else self._default_services()
        self.router = router or RelevanceRouter()
        self.engine = engine or ParallelQueryEngine()
        self.ranker = ranker or ResultRanker()

    async def scan(
        self,
        query: str,
        timeout: float = 2.0,
        routing_mode: RoutingMode = RoutingMode.AUTO,
    ) -> PersonalContext:
        scan_start = time.perf_counter()

        # 1. Route
        routing_decision = self.router.route(query, mode=routing_mode)

        # Short-circuit: skip querying if no service has meaningful signal
        if not any(s > 0.05 for s in routing_decision.confidence_scores.values()):
            return PersonalContext(
                query=query,
                routing=routing_decision,
                service_responses=[],
                ranked_results=[],
                total_time_ms=(time.perf_counter() - scan_start) * 1000,
            )

        # 2. Filter services to those selected by router
        selected_services = [
            svc for svc in self.services
            if svc.service_type in routing_decision.selected_services
        ]

        # 3. Execute in parallel
        service_responses = await self.engine.execute(
            query, selected_services, routing_decision, timeout_seconds=timeout
        )

        # 4. Rank
        ranked_results = self.ranker.rank(query, service_responses, routing_decision)

        # 5. Package
        total_time_ms = (time.perf_counter() - scan_start) * 1000
        timed_out = [
            r.service for r in service_responses
            if r.status == ServiceStatus.TIMEOUT
        ]
        errored = [
            r.service for r in service_responses
            if r.status == ServiceStatus.ERROR
        ]

        return PersonalContext(
            query=query,
            routing=routing_decision,
            service_responses=service_responses,
            ranked_results=ranked_results,
            total_time_ms=total_time_ms,
            timed_out_services=timed_out,
            errored_services=errored,
        )

    @staticmethod
    def _default_services() -> list[MCPService]:
        return [
            GmailService(),
            CalendarService(),
            SlackService(),
            NotionService(),
            GitHubService(),
            HealthService(),
        ]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

MODE_MAP = {
    "auto": RoutingMode.AUTO,
    "broad": RoutingMode.BROAD,
    "narrow": RoutingMode.NARROW,
}


def print_formatted_output(context: PersonalContext, top_k: int = 10) -> None:
    w = 62

    def row(text: str) -> None:
        print(f"║{text[:w]:<{w}}║")

    print("╔" + "═" * w + "╗")
    row(f"  Query: {context.query!r}")
    row(f"  Mode: {context.routing.mode_used.value.upper()}")
    row(f"  Total time: {context.total_time_ms:.1f}ms")
    print("╠" + "═" * w + "╣")

    row("  ROUTING DECISIONS")
    for st in ServiceType:
        score = context.routing.confidence_scores.get(st, 0.0)
        if st in context.routing.selected_services:
            reason = context.routing.reasoning.get(st, "")
            row(f"  ✓ {st.value.upper():<10} ({score:.2f}) — {reason}")
        else:
            reason = context.routing.excluded_services.get(st, "")
            row(f"  ✗ {st.value.upper():<10} ({score:.2f}) — {reason}")
    print("╠" + "═" * w + "╣")

    row("  SERVICE RESPONSES")
    for resp in context.service_responses:
        status_char = "✓" if resp.status == ServiceStatus.SUCCESS else "✗"
        n = len(resp.results)
        line = f"  {resp.service.value.upper():<10} {status_char} {resp.latency_ms:.0f}ms  {n} result{'s' if n != 1 else ''}"
        if resp.error_message:
            line += f"  ({resp.error_message})"
        row(line)
    print("╠" + "═" * w + "╣")

    shown = context.ranked_results[:top_k]
    row(f"  RANKED RESULTS (top {len(shown)})")
    for i, ranked in enumerate(shown, 1):
        src = ranked.result.source.value.upper()
        title = ranked.result.title[:33]
        row(f"  {i:>2}. [{src:<8}] {title:<33} ({ranked.final_score:.3f})")
    if len(context.ranked_results) > top_k:
        row(f"  ... {len(context.ranked_results) - top_k} more results")
    print("╚" + "═" * w + "╝")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Personal Data Scanner")
    parser.add_argument("query", type=str, help="User query to scan")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--mode", type=str, choices=["auto", "broad", "narrow"], default="auto")
    parser.add_argument("--top-k", type=int, default=10, help="Max ranked results to display")
    args = parser.parse_args()

    scanner = PersonalDataScanner()
    context = await scanner.scan(
        query=args.query,
        timeout=args.timeout,
        routing_mode=MODE_MAP[args.mode],
    )
    print_formatted_output(context, top_k=args.top_k)


if __name__ == "__main__":
    asyncio.run(main())
