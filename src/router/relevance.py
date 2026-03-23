from __future__ import annotations

import re

from src.models.schemas import RoutingDecision, RoutingMode, ServiceType


class RelevanceRouter:
    """Maps a user query to the set of MCP services most likely to have relevant data."""

    PRIMARY_WEIGHT = 0.85   # max(keyword_overlap, intent_match)
    BREADTH_WEIGHT = 0.15   # broad-term bonus

    def __init__(self) -> None:
        self.keyword_map: dict[ServiceType, set[str]] = {
            ServiceType.GMAIL: {
                "email", "emails", "inbox", "reply", "send", "forward", "thread",
                "mail", "message", "draft", "from", "sent", "attachment", "unread",
            },
            ServiceType.CALENDAR: {
                "calendar", "meeting", "schedule", "free", "busy", "event",
                "appointment", "tomorrow", "today", "week", "agenda", "invite",
                "recurring",
            },
            ServiceType.SLACK: {
                "slack", "channel", "thread", "team", "discuss", "conversation",
                "message", "messages", "said", "mentioned", "reaction", "dm",
            },
            ServiceType.NOTION: {
                "notion", "doc", "page", "wiki", "document", "notes", "database",
                "workspace", "template", "onboarding", "handbook",
            },
            ServiceType.GITHUB: {
                "github", "repo", "pr", "pull", "request", "requests", "issue",
                "issues", "commit", "branch", "merge", "ci", "pipeline", "code",
                "review", "deploy", "deployment",
            },
            ServiceType.HEALTH: {
                "health", "steps", "heart", "rate", "sleep", "calories",
                "exercise", "workout", "weight", "fitness", "walk", "run",
            },
        }

        self.intent_patterns: list[tuple[re.Pattern[str], dict[ServiceType, float]]] = [
            (re.compile(r"draft.*(reply|response|email)", re.IGNORECASE),
             {ServiceType.GMAIL: 0.9}),
            (re.compile(r"(am i|are you) free", re.IGNORECASE),
             {ServiceType.CALENDAR: 0.9}),
            (re.compile(r"(pull requests?|PR|merge|commit|CI)\b", re.IGNORECASE),
             {ServiceType.GITHUB: 0.85}),
            (re.compile(r"(team|everyone) (said|discussed|discuss|talked)", re.IGNORECASE),
             {ServiceType.SLACK: 0.8, ServiceType.GMAIL: 0.5,
              ServiceType.NOTION: 0.5}),
            (re.compile(r"\b(steps|heart rate|sleep data|calories)\b", re.IGNORECASE),
             {ServiceType.HEALTH: 0.9}),
            (re.compile(r"(notion doc|wiki|handbook)", re.IGNORECASE),
             {ServiceType.NOTION: 0.85}),
            (re.compile(r"prepare for.*(meeting|call)", re.IGNORECASE),
             {ServiceType.CALENDAR: 0.7, ServiceType.GMAIL: 0.7,
              ServiceType.SLACK: 0.7, ServiceType.NOTION: 0.7}),
            (re.compile(r"(deadline|due date|upcoming)", re.IGNORECASE),
             {ServiceType.CALENDAR: 0.6, ServiceType.NOTION: 0.6,
              ServiceType.GMAIL: 0.6}),
            (re.compile(r"\b(emails?|mail)\b.*\bfrom\b", re.IGNORECASE),
             {ServiceType.GMAIL: 0.8}),
            (re.compile(r"\b(issues?|bugs?)\b.*\b(repo|repository)\b", re.IGNORECASE),
             {ServiceType.GITHUB: 0.7}),
            (re.compile(r"\bslack\b.*\bmessages?\b", re.IGNORECASE),
             {ServiceType.SLACK: 0.85}),
            (re.compile(r"\b(deployment|deploy)\b", re.IGNORECASE),
             {ServiceType.GITHUB: 0.5, ServiceType.SLACK: 0.5}),
            (re.compile(r"\b(said|told|mentioned)\b.*\babout\b", re.IGNORECASE),
             {ServiceType.SLACK: 0.7, ServiceType.GMAIL: 0.5}),
            (re.compile(r"\b(exercise|workout)\b", re.IGNORECASE),
             {ServiceType.HEALTH: 0.8, ServiceType.CALENDAR: 0.5}),
        ]

        self.broad_terms: set[str] = {
            "everything", "all", "summary", "summarize", "new", "help", "prepare",
        }

        self.thresholds: dict[RoutingMode, float] = {
            RoutingMode.NARROW: 0.4,
            RoutingMode.BROAD: 0.1,
        }

    def route(
        self, query: str, mode: RoutingMode = RoutingMode.AUTO
    ) -> RoutingDecision:
        query_lower = query.lower()
        query_tokens = set(re.findall(r"[a-z0-9]+", query_lower))

        scores: dict[ServiceType, float] = {}
        reasoning_parts: dict[ServiceType, list[str]] = {st: [] for st in ServiceType}

        for service_type in ServiceType:
            kw_score = self._keyword_score(query_tokens, service_type, reasoning_parts)
            intent_score = self._intent_score(query_lower, service_type, reasoning_parts)
            breadth_score = self._breadth_score(query_tokens, service_type, reasoning_parts)

            primary = max(kw_score, intent_score)
            raw = (
                self.PRIMARY_WEIGHT * primary
                + self.BREADTH_WEIGHT * breadth_score
            )
            scores[service_type] = min(max(raw, 0.0), 1.0)

        effective_mode = self._resolve_mode(mode, scores)
        threshold = self.thresholds[effective_mode]

        selected = [st for st, sc in scores.items() if sc >= threshold]

        if not selected:
            if effective_mode == RoutingMode.BROAD:
                selected = list(ServiceType)
            else:
                best = max(scores, key=scores.get)  # type: ignore[arg-type]
                selected = [best]

        excluded_services: dict[ServiceType, str] = {}
        reasoning: dict[ServiceType, str] = {}

        for st in ServiceType:
            parts = reasoning_parts[st]
            summary = ", ".join(parts) if parts else "no signal"
            score_str = f"({scores[st]:.2f})"
            if st in selected:
                reasoning[st] = f"{summary} {score_str}"
            else:
                excluded_services[st] = f"{summary} {score_str}"

        return RoutingDecision(
            query=query,
            mode_used=effective_mode,
            selected_services=selected,
            reasoning=reasoning,
            excluded_services=excluded_services,
            confidence_scores={st: round(sc, 4) for st, sc in scores.items()},
        )

    def _keyword_score(
        self,
        query_tokens: set[str],
        service_type: ServiceType,
        reasoning_parts: dict[ServiceType, list[str]],
    ) -> float:
        service_keywords = self.keyword_map[service_type]
        matched = query_tokens & service_keywords
        if not matched or not service_keywords:
            return 0.0
        score = len(matched) / len(service_keywords)
        reasoning_parts[service_type].append(f"keywords [{', '.join(sorted(matched))}]")
        return score

    def _intent_score(
        self,
        query_lower: str,
        service_type: ServiceType,
        reasoning_parts: dict[ServiceType, list[str]],
    ) -> float:
        best_score = 0.0
        best_pattern = ""
        for pattern, service_scores in self.intent_patterns:
            if service_type in service_scores and pattern.search(query_lower):
                if service_scores[service_type] > best_score:
                    best_score = service_scores[service_type]
                    best_pattern = pattern.pattern
        if best_score > 0.0:
            reasoning_parts[service_type].append(
                f"intent '{best_pattern}' ({best_score:.1f})"
            )
        return best_score

    def _breadth_score(
        self,
        query_tokens: set[str],
        service_type: ServiceType,
        reasoning_parts: dict[ServiceType, list[str]],
    ) -> float:
        if query_tokens & self.broad_terms:
            reasoning_parts[service_type].append("broad signal")
            return 1.0
        return 0.0

    def _resolve_mode(
        self, mode: RoutingMode, scores: dict[ServiceType, float]
    ) -> RoutingMode:
        if mode != RoutingMode.AUTO:
            return mode
        if any(s >= 0.5 for s in scores.values()):
            return RoutingMode.NARROW
        return RoutingMode.BROAD
