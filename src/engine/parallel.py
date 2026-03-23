from __future__ import annotations

import asyncio
import time

from src.models.schemas import (
    RoutingDecision,
    ServiceResponse,
    ServiceStatus,
)
from src.services.base import MCPService


class ParallelQueryEngine:
    """Executes service queries concurrently with per-service timeout."""

    def __init__(self, default_timeout: float = 2.0) -> None:
        self.default_timeout = default_timeout

    async def execute(
        self,
        query: str,
        services: list[MCPService],
        routing_decision: RoutingDecision,
        timeout_seconds: float | None = None,
    ) -> list[ServiceResponse]:
        """
        Query all services in parallel. Returns one ServiceResponse per
        input service, regardless of success/timeout/error.

        Guarantees:
        - len(output) == len(services)
        - output order matches services input order
        - Per-service results are locally ordered (best first)
        - Total wall-clock time <= timeout + small overhead
        """
        effective_timeout = timeout_seconds if timeout_seconds is not None else self.default_timeout

        if not services:
            return []

        tasks = [
            self._execute_single(
                query,
                svc,
                reason=routing_decision.reasoning.get(svc.service_type, ""),
                timeout=effective_timeout,
            )
            for svc in services
        ]
        responses = await asyncio.gather(*tasks)
        return list(responses)

    async def _execute_single(
        self,
        query: str,
        service: MCPService,
        reason: str,
        timeout: float,
    ) -> ServiceResponse:
        start = time.perf_counter()
        try:
            results = await asyncio.wait_for(
                service.query(query),
                timeout=timeout,
            )
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ServiceResponse(
                service=service.service_type,
                status=ServiceStatus.SUCCESS,
                latency_ms=elapsed_ms,
                reason_selected=reason,
                results=results,
            )
        except asyncio.TimeoutError:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ServiceResponse(
                service=service.service_type,
                status=ServiceStatus.TIMEOUT,
                latency_ms=elapsed_ms,
                reason_selected=reason,
                results=[],
                error_message=f"Timed out after {timeout}s",
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ServiceResponse(
                service=service.service_type,
                status=ServiceStatus.ERROR,
                latency_ms=elapsed_ms,
                reason_selected=reason,
                results=[],
                error_message=str(e),
            )
