from __future__ import annotations

import asyncio
import random
import re
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from src.models.schemas import ServiceResult, ServiceType


class MCPService(ABC):
    """Abstract base for all simulated MCP services."""

    service_type: ServiceType
    latency_range: tuple[float, float]  # (min_seconds, max_seconds)
    data_pool: list[dict]

    _STOPWORDS: set[str] = frozenset({
        "the", "a", "an", "is", "are", "was", "were", "what", "how", "who",
        "my", "me", "i", "to", "for", "in", "on", "at", "of", "and", "or",
        "do", "did", "does", "about", "this", "that", "it", "be", "been",
        "with", "from", "by", "has", "have", "had", "not", "but", "if",
        "can", "will", "just", "so", "than", "then", "there", "here",
        "any", "all", "some", "no", "up", "out", "get", "got",
    })

    def __init__(self, seed: int = 42) -> None:
        self._rng = random.Random(seed)

    @abstractmethod
    def _get_searchable_text(self, item: dict) -> str:
        """Concatenate fields relevant for keyword matching."""
        ...

    @abstractmethod
    def _build_result(self, item: dict, score: float) -> ServiceResult:
        """Convert a raw data-pool item into a ServiceResult."""
        ...

    async def query(self, query: str, top_k: int = 5) -> list[ServiceResult]:
        await self._simulate_latency()
        scored: list[tuple[float, dict]] = []
        for item in self.data_pool:
            text = self._get_searchable_text(item)
            score = self._compute_local_score(query, text)
            if score > 0.0:
                scored.append((score, item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [self._build_result(item, score) for score, item in scored[:top_k]]

    async def _simulate_latency(self) -> float:
        lo, hi = self.latency_range
        delay = self._rng.uniform(lo, hi)
        start = time.perf_counter()
        await asyncio.sleep(delay)
        return (time.perf_counter() - start) * 1000

    def _compute_local_score(self, query: str, text: str) -> float:
        query_tokens = self._tokenize(query)
        text_tokens = self._tokenize(text)
        if not query_tokens:
            return 0.0
        overlap = query_tokens & text_tokens
        return len(overlap) / len(query_tokens)

    def _tokenize(self, text: str) -> set[str]:
        tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
        return tokens - self._STOPWORDS

    @staticmethod
    def _make_id(key: str) -> str:
        import hashlib
        return hashlib.md5(key.encode()).hexdigest()[:12]

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)
