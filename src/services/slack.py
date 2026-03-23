from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class SlackService(MCPService):
    service_type = ServiceType.SLACK
    latency_range = (0.1, 0.4)  # 100-400ms

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        base = datetime(2026, 3, 22, 10, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"channel": "#product", "author": "alice", "message_text": "Q3 launch timeline looks good. Let's finalize the feature list by Wednesday.", "thread_ts": "1711100000.001", "reactions": ["thumbsup", "rocket"], "is_thread_reply": False, "date": base},
            {"channel": "#engineering", "author": "bob", "message_text": "The deployment pipeline is back online. Root cause was a misconfigured env variable.", "thread_ts": "1711100000.002", "reactions": ["tada"], "is_thread_reply": False, "date": base - timedelta(hours=3)},
            {"channel": "#product", "author": "sarah", "message_text": "Team discussed the Q3 launch blockers. Main concern is the auth module timeline.", "thread_ts": "1711100000.003", "reactions": ["eyes"], "is_thread_reply": True, "date": base - timedelta(hours=1)},
            {"channel": "#general", "author": "cto", "message_text": "Excited to announce Project Phoenix! Details in the kickoff doc.", "thread_ts": "1711100000.004", "reactions": ["fire", "rocket"], "is_thread_reply": False, "date": base - timedelta(days=1)},
            {"channel": "#engineering", "author": "alice", "message_text": "CI pipeline passed for the latest commit on main. All green.", "thread_ts": "1711100000.005", "reactions": ["white_check_mark"], "is_thread_reply": False, "date": base - timedelta(hours=6)},
            {"channel": "#product", "author": "john", "message_text": "Budget numbers for Q4 are ready. Shared the doc in Notion.", "thread_ts": "1711100000.006", "reactions": [], "is_thread_reply": False, "date": base - timedelta(hours=8)},
            {"channel": "#random", "author": "bob", "message_text": "Anyone up for lunch tomorrow? Thinking about that new Thai place.", "thread_ts": "1711100000.007", "reactions": ["yum"], "is_thread_reply": False, "date": base - timedelta(hours=10)},
            {"channel": "#engineering", "author": "sarah", "message_text": "Opened a PR for the auth module refactor. Please review when you get a chance.", "thread_ts": "1711100000.008", "reactions": [], "is_thread_reply": False, "date": base - timedelta(hours=12)},
            {"channel": "#product", "author": "alice", "message_text": "Meeting notes from the Q3 retrospective are in the shared drive.", "thread_ts": "1711100000.009", "reactions": ["memo"], "is_thread_reply": False, "date": base - timedelta(days=2)},
            {"channel": "#engineering", "author": "bob", "message_text": "Heads up: we're switching to the new CI provider starting Monday.", "thread_ts": "1711100000.010", "reactions": ["noted"], "is_thread_reply": False, "date": base - timedelta(days=1, hours=5)},
            {"channel": "#general", "author": "hr", "message_text": "Welcome our new team member! Onboarding starts tomorrow.", "thread_ts": "1711100000.011", "reactions": ["wave", "tada"], "is_thread_reply": False, "date": base - timedelta(days=3)},
            {"channel": "#product", "author": "john", "message_text": "Summarizing what the team said about the marketing strategy for Q3 launch.", "thread_ts": "1711100000.012", "reactions": [], "is_thread_reply": True, "date": base - timedelta(hours=4)},
            {"channel": "#engineering", "author": "alice", "message_text": "The backend repo has 12 open issues. Let's triage in sprint planning.", "thread_ts": "1711100000.013", "reactions": [], "is_thread_reply": False, "date": base - timedelta(hours=15)},
            {"channel": "#general", "author": "cto", "message_text": "Reminder: all-hands meeting tomorrow at 3pm. Agenda includes roadmap and hiring.", "thread_ts": "1711100000.014", "reactions": ["calendar"], "is_thread_reply": False, "date": base - timedelta(days=1, hours=2)},
            {"channel": "#product", "author": "sarah", "message_text": "Deadlines for the next sprint are posted in the project board.", "thread_ts": "1711100000.015", "reactions": [], "is_thread_reply": False, "date": base - timedelta(days=2, hours=4)},
            {"channel": "#engineering", "author": "john", "message_text": "Sleep-deprived after debugging that memory leak all night. Finally found it.", "thread_ts": "1711100000.016", "reactions": ["coffee"], "is_thread_reply": False, "date": base - timedelta(days=1, hours=8)},
            {"channel": "#product", "author": "bob", "message_text": "The exercise tracking feature is ready for QA. Docs updated in Notion.", "thread_ts": "1711100000.017", "reactions": ["muscle"], "is_thread_reply": False, "date": base - timedelta(days=3, hours=2)},
            {"channel": "#general", "author": "alice", "message_text": "What's new this week? Here's a quick summary of team updates.", "thread_ts": "1711100000.018", "reactions": ["star"], "is_thread_reply": False, "date": base - timedelta(hours=2)},
        ]

    def _get_searchable_text(self, item: dict) -> str:
        return f"{item['channel']} {item['author']} {item['message_text']}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"slack:{item['thread_ts']}"),
            source=self.service_type,
            title=f"{item['channel']}: {item['author']}",
            snippet=item["message_text"],
            timestamp=item["date"],
            local_score=min(score, 1.0),
            metadata={
                "channel": item["channel"],
                "author": item["author"],
                "message_text": item["message_text"],
                "thread_ts": item["thread_ts"],
                "reactions": item["reactions"],
                "is_thread_reply": item["is_thread_reply"],
            },
        )
