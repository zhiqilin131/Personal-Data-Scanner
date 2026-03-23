# Personal Data Scanner with Parallel MCP Service Queries

A personal data scanner that queries connected services (Gmail, Calendar, Slack, Notion, GitHub, Health) in parallel, routes queries intelligently to relevant services, and fuses results using Reciprocal Rank Fusion (RRF). Built as a demonstration of how an AI assistant can scan a user's personal data before searching the web or reasoning from scratch.

## Deliverables


| Requirement                                                                             | Location                                                                                                    |
| --------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Working Python implementation with parallel query engine, relevance router, and ranking | `src/` — scanner, router, engine, ranker, 6 simulated services                                              |
| Test results showing service routing decisions and timing for 15+ queries               | `[benchmark_results.md](benchmark_results.md)` — 18 queries with per-query routing, timing, and top results |
| Brief writeup of architecture and what you'd change at production scale                 | This file — Architecture, Design Decisions, and What Changes at Production Scale sections                   |
| GitHub repo or shared link                                                              | This repository                                                                                             |


## Architecture

```
                          ┌──────────────┐
                          │  User Query  │
                          └──────┬───────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │  PersonalDataScanner  │
                     │  scan(query, timeout, │
                     │    routing_mode=AUTO) │
                     └───────────┬───────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   RelevanceRouter       │
                    │   route(query, mode)    │
                    │   → RoutingDecision     │
                    │    (services + reasons) │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │  ParallelQueryEngine    │
                    │  execute(query,services)│
                    │  → list[ServiceResponse]│
                    │    (per-service grouped,│
                    │     locally ordered)    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │     ResultRanker        │
                    │  rank(query,            │
                    │    service_responses)   │
                    │  → list[RankedResult]   │
                    │    (RRF + keyword boost)│
                    └────────────┬────────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │   PersonalContext     │
                     │   (routing, responses,│
                     │    ranked_results,    │
                     │    timing, metadata)  │
                     └───────────────────────┘
```

**Data flow:** A user query enters the `PersonalDataScanner`, which delegates to four components in sequence. The `RelevanceRouter` determines which of the 6 services are relevant using keyword overlap and intent pattern matching, producing a `RoutingDecision` with confidence scores and reasoning. The `ParallelQueryEngine` dispatches queries to selected services concurrently via `asyncio.gather`, wrapping each call with `asyncio.wait_for` for per-service timeout enforcement. Each service returns locally ranked results inside a `ServiceResponse` wrapper. The `ResultRanker` fuses these heterogeneous result lists using weighted Reciprocal Rank Fusion, applies a keyword boost for tie-breaking, and produces a unified ranked list. Everything is packaged into a `PersonalContext` object with full metadata: routing decisions, per-service latencies, ranked results, and timing.

The critical invariant: per-service result ordering is preserved from engine through to ranker. The ranker uses list-index position as local rank for RRF — at no point is a flat merged list passed between components.

**Per-request logging.** “Which services were queried and why” is not emitted to a separate log stream; it is carried in structured fields (`RoutingDecision` with per-service `reasoning` and scores, `ServiceResponse.reason_selected` for each call) and shown in the CLI’s boxed output, with the same routing and timing summarized per query in `benchmark_results.md`.

## Installation

Requires Python 3.11+.

```bash
pip install -r requirements.txt
```

Dependencies are minimal — only Pydantic for data models and pytest for testing:

```
pydantic>=2.0
pytest>=8.0
pytest-asyncio>=0.23
pytest-cov>=4.0
```

## Quick Start

Run the scanner from the command line:

```bash
python -m src.scanner "Help me prepare for my 2pm meeting"
```

With options:

```bash
python -m src.scanner "Draft a reply to my last email from Sarah" --timeout 2.0 --mode auto --top-k 5
```

Example output:

```
╔══════════════════════════════════════════════════════════════╗
║  Query: 'Help me prepare for my 2pm meeting'                 ║
║  Mode: NARROW                                                ║
║  Total time: 487.3ms                                         ║
╠══════════════════════════════════════════════════════════════╣
║  ROUTING DECISIONS                                           ║
║  ✓ CALENDAR  (0.75) — keywords [meeting], intent, broad      ║
║  ✓ GMAIL     (0.75) — keywords [meeting], intent, broad      ║
║  ✓ SLACK     (0.75) — intent, broad signal                   ║
║  ✓ NOTION    (0.75) — intent, broad signal                   ║
║  ✗ GITHUB    (0.15) — broad signal only                      ║
║  ✗ HEALTH    (0.15) — broad signal only                      ║
╠══════════════════════════════════════════════════════════════╣
║  SERVICE RESPONSES                                           ║
║  CALENDAR  ✓ 200ms  3 results                                ║
║  GMAIL     ✓ 145ms  4 results                                ║
║  SLACK     ✓ 312ms  2 results                                ║
║  NOTION    ✓ 478ms  1 result                                 ║
╠══════════════════════════════════════════════════════════════╣
║  RANKED RESULTS (top 5)                                      ║
║   1. [CALENDAR] Team standup — 2:00 PM today     (0.847)     ║
║   2. [GMAIL]    Re: Standup agenda — from Alice   (0.723)    ║
║   3. [SLACK]    #product: meeting prep notes      (0.651)    ║
║   ...                                                        ║
╚══════════════════════════════════════════════════════════════╝
```

## Running Tests

```bash
# Full suite (174 tests)
pytest tests/ -v --tb=short

# Unit tests only (schemas, router, ranking — fast, no async)
pytest tests/test_schemas.py tests/test_router.py tests/test_ranking.py -v

# Async tests (services, engine, scanner integration)
pytest tests/test_services.py tests/test_engine.py tests/test_scanner.py -v

# Benchmark with output (18 queries, timing data, report generation)
pytest tests/test_benchmark.py -v -s --tb=short

# Coverage
pytest tests/ --cov=src --cov-report=term-missing --cov-report=html
```

## Project Structure

```
src/
├── models/
│   └── schemas.py          # Pydantic models: ServiceResult, ServiceResponse,
│                            #   RoutingDecision, RankedResult, PersonalContext
├── services/
│   ├── base.py             # MCPService abstract base class
│   ├── gmail.py            # Simulated Gmail service (15 emails)
│   ├── calendar_svc.py     # Simulated Calendar service (12 events)
│   ├── slack.py            # Simulated Slack service (15 messages)
│   ├── notion.py           # Simulated Notion service (12 pages)
│   ├── github.py           # Simulated GitHub service (16 items)
│   └── health.py           # Simulated Health service (15 metrics)
├── router/
│   └── relevance.py        # RelevanceRouter: keyword + intent heuristic
├── engine/
│   └── parallel.py         # ParallelQueryEngine: asyncio-based execution
├── ranking/
│   └── fusion.py           # ResultRanker: RRF + keyword boost
└── scanner.py              # PersonalDataScanner orchestrator + CLI

tests/
├── test_schemas.py         # 10 model validation tests
├── test_services.py        # 84 service tests (12 core + 22 benchmark coverage)
├── test_router.py          # 16 routing tests
├── test_engine.py          # 14 parallel engine tests
├── test_ranking.py         # 24 RRF ranking tests
├── test_scanner.py         # 12 integration tests
└── test_benchmark.py       # 9 benchmark assertions (18 queries + timeout demo)
```

## Design Decisions

**Why RRF (k=60) as the primary fusion method.** Reciprocal Rank Fusion is designed specifically for merging ranked lists where scores are incomparable — exactly the situation when combining Gmail email relevance with Calendar event matching with Slack message search. RRF uses only rank position, not raw scores, so it works without cross-service score calibration. The k=60 parameter follows the original Cormack et al. paper and provides a good balance between rewarding top-ranked results and allowing lower-ranked results to contribute.

**Why a keyword + intent heuristic router over ML.** The router needs to be fast (<1ms), interpretable (log why each service was selected or excluded), and work with zero training data. A keyword overlap + regex intent pattern approach meets all three. It produces confidence scores per service, supports three routing modes (AUTO/NARROW/BROAD), and generates human-readable reasoning for every decision. It's also straightforward to upgrade — the pattern structure is a natural stepping stone to a learned classifier trained on routing logs.

**Why per-service timeout via `asyncio.wait_for`.** A single global timeout would force all services to wait for the slowest one. Per-service `wait_for` means a slow Notion query (300-1500ms) can time out independently without blocking Gmail results that arrived in 150ms. This is the same pattern used in production service meshes, and it maps cleanly to the MCP protocol's per-tool invocation model.

**Why Pydantic models.** Schema enforcement at component boundaries catches bugs early — a `ServiceResponse` with an invalid `ServiceStatus` fails at construction, not deep in the ranking pipeline. Pydantic also provides JSON serialization for free, makes the data contracts self-documenting, and supports field validators for invariants (e.g., confidence scores must be between 0 and 1).

**Why the `ServiceResponse` wrapper preserves local ordering.** The ranker needs to know each result's rank within its source service. Rather than adding a `local_rank` field to every result, the engine returns results inside `ServiceResponse` wrappers where list position is the rank. This structure flows from engine to ranker without flattening, preserving the information RRF needs.

**Why `max(keyword, intent)` instead of a weighted sum.** Scoring uses `0.85 × max(keyword, intent) + 0.15 × breadth` rather than a weighted sum of all three signals. Intent patterns are high-precision signals — a strong intent match like "draft a reply" (→ Gmail at 0.9) should not be diluted by a low keyword overlap ratio. The max operator ensures the strongest signal dominates, so a query that clearly matches an intent pattern routes correctly even when its keyword overlap is modest.

**Why services expand type codes into natural language synonyms.** Services expand terse type codes into natural language for keyword matching (e.g., GitHub's `item_type: "PR"` becomes "PR pull request requests" in searchable text). This bridges the gap between how data is stored internally and how users phrase queries — a user asking for "pull requests" will match PR items even though the raw data uses the abbreviation "PR".

## What Changes at Production Scale

The architecture is designed so each component can be upgraded independently.

**Real MCP connections.** Replace simulated services with actual MCP client calls. The `MCPService` abstract base class defines the interface — implement `query()` to call the real MCP tool and transform the response into `ServiceResult` objects.

**Caching layer.** Add Redis or Memcached in front of service calls, keyed by `(user_id, service, query_hash, ttl)`. Recent results for the same user and query can be served without re-querying the service, reducing latency for repeated or similar queries.

**ML-based relevance router.** Train a lightweight classifier (or use embedding similarity) on historical routing logs to replace or augment the keyword heuristic. The router interface (`route() → RoutingDecision`) stays the same, so the rest of the pipeline doesn't change.

**Streaming partial results.** Instead of waiting for all services to complete, stream results to the UI via SSE or WebSocket as each service responds. The user sees Gmail results immediately while Calendar is still loading.

**Rate limiting and circuit breakers.** Add per-service rate limits with exponential backoff and circuit breaker patterns (half-open detection) to handle MCP services that become slow or unresponsive without degrading the entire system.

**User-specific preference learning.** Track which services produce results the user actually clicks on. Over time, deprioritize services that never deliver value for a given user (e.g., if they never use Health data, stop querying it for ambiguous queries).

**Observability.** Add OpenTelemetry spans per service call, Prometheus metrics for latency p50/p95/p99, and Grafana dashboards. Trace the full path from query → routing → service calls → ranking to identify bottlenecks.

**Result deduplication.** Use embedding-based near-duplicate detection to merge results that appear in multiple services (e.g., a meeting discussed in both Gmail and Slack).

**Ranking feedback loop.** Use click-through data to learn per-service weights over time, replacing the static RRF weights with personalized fusion.

## Benchmark Results

Full results are in `[benchmark_results.md](benchmark_results.md)`. Summary from 18 test queries:


| Metric                      | Value  |
| --------------------------- | ------ |
| Total queries               | 18     |
| Avg parallel time           | 483 ms |
| Avg sequential time         | 753 ms |
| Avg speedup (multi-service) | 1.83x  |
| Max speedup                 | 2.47x  |
| Queries with timeouts       | 0      |
| Avg services per query      | 2.4    |


The scanner correctly narrows single-service queries (e.g., "Draft a reply to my last email" → Gmail only) while broadening ambiguous ones (e.g., "Tell me everything about Project Phoenix" → all 6 services). Parallel execution provides measurable speedup for every multi-service query, with the largest gains on broad queries that hit 4+ services simultaneously.