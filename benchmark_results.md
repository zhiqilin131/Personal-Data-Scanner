# Benchmark Results

**Date:** 2026-03-23 05:39 UTC
**Timeout:** 2.0s
**RRF k:** 60
**Keyword weight:** 0.3

## Summary

| Metric | Value |
|--------|-------|
| Total queries | 18 |
| Avg parallel time | 483.5 ms |
| Avg sequential time | 753.7 ms |
| Avg speedup (multi-service) | 1.83x |
| Max speedup | 2.47x |
| Queries with timeouts | 0 |
| Avg services per query | 2.4 |

## Per-Query Results

### Query 1: "Draft a reply to my last email from Sarah"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail |
| Services excluded | Calendar (0.00), Slack (0.00), Notion (0.00), Github (0.00), Health (0.00) |
| Parallel time | 235.7 ms |
| Sequential time | 228.5 ms |
| Speedup | 0.97x |
| Timeouts | None |
| Results returned | 5 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 235.4 | 5 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Gmail | Deployment rollback issue | 0.760 |
| 2 | Gmail | Q3 Marketing Campaign Results | 0.738 |
| 3 | Gmail | FYI: Q3 doc from Sarah Chen | 0.717 |

---

### Query 2: "Am I free for lunch tomorrow?"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Calendar |
| Services excluded | Gmail (0.00), Slack (0.00), Notion (0.00), Github (0.00), Health (0.00) |
| Parallel time | 158.5 ms |
| Sequential time | 158.0 ms |
| Speedup | 1.00x |
| Timeouts | None |
| Results returned | 1 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Calendar | SUCCESS | 158.2 | 1 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Calendar | Lunch break | 0.775 |

---

### Query 3: "What did the team discuss about Q3 launch?"

| Field | Value |
|-------|-------|
| Category | Multi-service, moderate |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail, Slack, Notion |
| Services excluded | Calendar (0.00), Github (0.00), Health (0.00) |
| Parallel time | 1069.9 ms |
| Sequential time | 1468.9 ms |
| Speedup | 1.37x |
| Timeouts | None |
| Results returned | 15 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 106.6 | 5 |
| Slack | SUCCESS | 293.9 | 5 |
| Notion | SUCCESS | 1068.8 | 5 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Slack | #product: sarah | 0.925 |
| 2 | Slack | #product: john | 0.914 |
| 3 | Slack | #product: alice | 0.828 |

---

### Query 4: "Show me my recent GitHub pull requests"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Github |
| Services excluded | Gmail (0.00), Calendar (0.00), Slack (0.00), Notion (0.00), Health (0.00) |
| Parallel time | 376.8 ms |
| Sequential time | 376.0 ms |
| Speedup | 1.00x |
| Timeouts | None |
| Results returned | 5 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Github | SUCCESS | 376.2 | 5 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Github | [PR] Auth module refactor | 0.700 |
| 2 | Github | [PR] Add rate limiting middleware | 0.689 |
| 3 | Github | [PR] Terraform updates for staging | 0.678 |

---

### Query 5: "How many steps did I walk today?"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Health |
| Services excluded | Gmail (0.00), Calendar (0.07), Slack (0.00), Notion (0.00), Github (0.00) |
| Parallel time | 116.8 ms |
| Sequential time | 115.8 ms |
| Speedup | 0.99x |
| Timeouts | None |
| Results returned | 3 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Health | SUCCESS | 116.0 | 3 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Health | Steps: 8432 steps | 0.775 |
| 2 | Health | Steps: 10251 steps | 0.764 |
| 3 | Health | Steps: 6100 steps | 0.753 |

---

### Query 6: "Help me prepare for my 2pm meeting"

| Field | Value |
|-------|-------|
| Category | Multi-service, broad |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail, Calendar, Slack, Notion |
| Services excluded | Github (0.15), Health (0.15) |
| Parallel time | 333.4 ms |
| Sequential time | 682.9 ms |
| Speedup | 2.05x |
| Timeouts | None |
| Results returned | 8 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 157.0 | 3 |
| Calendar | SUCCESS | 85.0 | 2 |
| Slack | SUCCESS | 109.3 | 2 |
| Notion | SUCCESS | 332.2 | 1 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Gmail | Meeting notes - Standup | 0.775 |
| 2 | Calendar | All-hands meeting | 0.775 |
| 3 | Slack | #product: alice | 0.775 |

---

### Query 7: "Find the Notion doc about onboarding"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Notion |
| Services excluded | Gmail (0.00), Calendar (0.00), Slack (0.00), Github (0.00), Health (0.00) |
| Parallel time | 632.9 ms |
| Sequential time | 631.9 ms |
| Speedup | 1.00x |
| Timeouts | None |
| Results returned | 2 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Notion | SUCCESS | 632.1 | 2 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Notion | Onboarding Handbook | 0.775 |
| 2 | Notion | Project Phoenix - Design Doc | 0.764 |

---

### Query 8: "What emails did I get from the marketing team?"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail |
| Services excluded | Calendar (0.00), Slack (0.07), Notion (0.00), Github (0.00), Health (0.00) |
| Parallel time | 147.5 ms |
| Sequential time | 146.4 ms |
| Speedup | 0.99x |
| Timeouts | None |
| Results returned | 3 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 146.8 | 3 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Gmail | Q3 Marketing Campaign Results | 0.800 |
| 2 | Gmail | Budget proposal for Q4 | 0.789 |
| 3 | Gmail | All-hands agenda | 0.678 |

---

### Query 9: "Any Slack messages about the deployment?"

| Field | Value |
|-------|-------|
| Category | Multi-service, moderate |
| Routing mode | AUTO -> NARROW |
| Services queried | Slack, Github |
| Services excluded | Gmail (0.00), Calendar (0.00), Notion (0.00), Health (0.00) |
| Parallel time | 184.9 ms |
| Sequential time | 344.9 ms |
| Speedup | 1.87x |
| Timeouts | None |
| Results returned | 3 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Slack | SUCCESS | 184.3 | 1 |
| Github | SUCCESS | 160.9 | 2 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Slack | #engineering: bob | 0.800 |
| 2 | Github | [PR] Deployment automation improvements | 0.505 |
| 3 | Github | [PR] Terraform updates for staging | 0.412 |

---

### Query 10: "What's my sleep data for this week?"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Health |
| Services excluded | Gmail (0.00), Calendar (0.07), Slack (0.00), Notion (0.00), Github (0.00) |
| Parallel time | 54.8 ms |
| Sequential time | 54.0 ms |
| Speedup | 0.99x |
| Timeouts | None |
| Results returned | 4 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Health | SUCCESS | 54.2 | 4 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Health | Sleep: 7.2 hours | 0.775 |
| 2 | Health | Sleep: 6.5 hours | 0.764 |
| 3 | Health | Sleep: 8.1 hours | 0.753 |

---

### Query 11: "Summarize the open issues on the backend repo"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Github |
| Services excluded | Gmail (0.15), Calendar (0.15), Slack (0.15), Notion (0.15), Health (0.15) |
| Parallel time | 248.7 ms |
| Sequential time | 248.2 ms |
| Speedup | 1.00x |
| Timeouts | None |
| Results returned | 5 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Github | SUCCESS | 248.1 | 5 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Github | [ISSUE] Memory leak in worker pool | 0.700 |
| 2 | Github | [ISSUE] Implement caching layer | 0.689 |
| 3 | Github | [ISSUE] API documentation outdated | 0.678 |

---

### Query 12: "What's happening today?"

| Field | Value |
|-------|-------|
| Category | Multi-service, broad |
| Routing mode | AUTO -> BROAD |
| Services queried | Gmail, Calendar, Slack, Notion, Github, Health |
| Services excluded | None |
| Parallel time | 570.2 ms |
| Sequential time | 1409.5 ms |
| Speedup | 2.47x |
| Timeouts | None |
| Results returned | 11 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 249.2 | 4 |
| Calendar | SUCCESS | 114.6 | 4 |
| Slack | SUCCESS | 169.1 | 3 |
| Notion | SUCCESS | 569.3 | 0 |
| Github | SUCCESS | 229.9 | 0 |
| Health | SUCCESS | 78.5 | 0 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Calendar | Team standup | 0.700 |
| 2 | Calendar | 1:1 with Sarah | 0.689 |
| 3 | Calendar | Q3 Launch Review | 0.678 |

---

### Query 13: "Remind me what John said about the budget"

| Field | Value |
|-------|-------|
| Category | Multi-service, moderate |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail, Slack |
| Services excluded | Calendar (0.00), Notion (0.00), Github (0.00), Health (0.00) |
| Parallel time | 323.7 ms |
| Sequential time | 560.3 ms |
| Speedup | 1.73x |
| Timeouts | None |
| Results returned | 5 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 237.0 | 2 |
| Slack | SUCCESS | 322.7 | 3 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Slack | #product: john | 0.850 |
| 2 | Slack | #product: john | 0.839 |
| 3 | Slack | #engineering: john | 0.753 |

---

### Query 14: "Check if the CI pipeline passed for the latest commit"

| Field | Value |
|-------|-------|
| Category | Single-service, specific |
| Routing mode | AUTO -> NARROW |
| Services queried | Github |
| Services excluded | Gmail (0.00), Calendar (0.00), Slack (0.00), Notion (0.00), Health (0.00) |
| Parallel time | 411.1 ms |
| Sequential time | 409.6 ms |
| Speedup | 1.00x |
| Timeouts | None |
| Results returned | 4 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Github | SUCCESS | 410.2 | 4 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Github | [COMMIT] Fix CI pipeline configuration | 0.850 |
| 2 | Github | [COMMIT] Add health check endpoint | 0.789 |
| 3 | Github | [COMMIT] Merge branch 'feature/auth-refactor' | 0.728 |

---

### Query 15: "What are my upcoming deadlines?"

| Field | Value |
|-------|-------|
| Category | Multi-service, moderate |
| Routing mode | AUTO -> NARROW |
| Services queried | Gmail, Calendar, Notion |
| Services excluded | Slack (0.00), Github (0.00), Health (0.00) |
| Parallel time | 1186.5 ms |
| Sequential time | 1574.7 ms |
| Speedup | 1.33x |
| Timeouts | None |
| Results returned | 3 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 280.2 | 0 |
| Calendar | SUCCESS | 109.0 | 2 |
| Notion | SUCCESS | 1185.7 | 1 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Notion | Upcoming Deadlines Tracker | 1.000 |
| 2 | Calendar | Upcoming deadlines: Q3 deliverables | 0.989 |
| 3 | Calendar | Sprint planning | 0.700 |

---

### Query 16: "Tell me everything about Project Phoenix"

| Field | Value |
|-------|-------|
| Category | Full scan |
| Routing mode | AUTO -> BROAD |
| Services queried | Gmail, Calendar, Slack, Notion, Github, Health |
| Services excluded | None |
| Parallel time | 1114.5 ms |
| Sequential time | 2169.6 ms |
| Speedup | 1.95x |
| Timeouts | None |
| Results returned | 8 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 119.3 | 2 |
| Calendar | SUCCESS | 170.3 | 1 |
| Slack | SUCCESS | 304.7 | 2 |
| Notion | SUCCESS | 1113.7 | 2 |
| Github | SUCCESS | 388.5 | 1 |
| Health | SUCCESS | 73.9 | 0 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Gmail | Re: Project update | 0.850 |
| 2 | Calendar | Project Phoenix kickoff | 0.850 |
| 3 | Slack | #general: cto | 0.850 |

---

### Query 17: "Should I exercise today?"

| Field | Value |
|-------|-------|
| Category | Multi-service, moderate |
| Routing mode | AUTO -> NARROW |
| Services queried | Calendar, Health |
| Services excluded | Gmail (0.00), Slack (0.00), Notion (0.00), Github (0.00) |
| Parallel time | 164.0 ms |
| Sequential time | 288.5 ms |
| Speedup | 1.76x |
| Timeouts | None |
| Results returned | 8 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Calendar | SUCCESS | 162.5 | 5 |
| Health | SUCCESS | 125.6 | 3 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Health | Exercise: 45 minutes | 0.800 |
| 2 | Health | Exercise: 30 minutes | 0.789 |
| 3 | Health | Exercise: 60 minutes | 0.778 |

---

### Query 18: "What's new?"

| Field | Value |
|-------|-------|
| Category | Ambiguous, broad |
| Routing mode | AUTO -> BROAD |
| Services queried | Gmail, Calendar, Slack, Notion, Github, Health |
| Services excluded | None |
| Parallel time | 1373.3 ms |
| Sequential time | 2699.7 ms |
| Speedup | 1.97x |
| Timeouts | None |
| Results returned | 14 |

**Service Details:**

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | SUCCESS | 186.4 | 5 |
| Calendar | SUCCESS | 187.7 | 1 |
| Slack | SUCCESS | 369.7 | 5 |
| Notion | SUCCESS | 1372.4 | 1 |
| Github | SUCCESS | 464.2 | 2 |
| Health | SUCCESS | 119.5 | 0 |

**Top 3 Results:**

| Rank | Source | Title | Score |
|------|--------|-------|-------|
| 1 | Slack | #general: alice | 1.000 |
| 2 | Gmail | Re: Q3 Launch Plan | 0.850 |
| 3 | Calendar | Onboarding session - new hire | 0.850 |

---

## Timeout Demonstration

**Query:** "Help me prepare for my 2pm meeting" (timeout=200ms)

Demonstrates the challenge requirement: *"A user shouldn't wait 10 seconds
because Notion is slow when Gmail already has the answer."*

| Service | Status | Latency (ms) | Results |
|---------|--------|-------------|---------|
| Gmail | TIMEOUT | 201 | 0 |
| Calendar | SUCCESS | 158 | 2 |
| Slack | TIMEOUT | 201 | 0 |
| Notion | TIMEOUT | 201 | 0 |

**Partial results:** 2 results ranked from 1 service.
Gmail, Slack, Notion timed out but the user still gets answers from the remaining services.
