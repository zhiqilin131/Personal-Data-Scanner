from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class GmailService(MCPService):
    service_type = ServiceType.GMAIL
    latency_range = (0.1, 0.3)  # 100-300ms

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        base = datetime(2026, 3, 20, 9, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"sender": "alice@moccet.com", "to": "me", "subject": "Re: Q3 Launch Plan", "body_preview": "Here's the updated timeline for the Q3 product launch. Please review before Friday.", "thread_id": "t-001", "is_read": True, "labels": ["launch", "q3", "product"], "date": base},
            {"sender": "bob@moccet.com", "to": "me", "subject": "Deployment rollback issue", "body_preview": "The staging deployment failed last night. I've rolled back to the previous version.", "thread_id": "t-002", "is_read": False, "labels": ["deployment", "engineering"], "date": base - timedelta(hours=2)},
            {"sender": "sarah@moccet.com", "to": "me", "subject": "Re: Project update", "body_preview": "Thanks for the update on Project Phoenix. Let's sync tomorrow morning.", "thread_id": "t-003", "is_read": True, "labels": ["project", "phoenix"], "date": base - timedelta(hours=5)},
            {"sender": "marketing@moccet.com", "to": "team", "subject": "Q3 Marketing Campaign Results", "body_preview": "The email campaign achieved a 23% open rate. Full report attached.", "thread_id": "t-004", "is_read": True, "labels": ["marketing", "campaign", "q3"], "date": base - timedelta(days=1)},
            {"sender": "hr@moccet.com", "to": "me", "subject": "Onboarding checklist", "body_preview": "Welcome! Please complete the onboarding steps by end of week.", "thread_id": "t-005", "is_read": True, "labels": ["onboarding", "hr"], "date": base - timedelta(days=2)},
            {"sender": "sarah@moccet.com", "to": "me", "subject": "Meeting notes - Standup", "body_preview": "Notes from today's standup: discussed blockers on auth module and timeline.", "thread_id": "t-006", "is_read": True, "labels": ["meeting", "standup"], "date": base - timedelta(hours=8)},
            {"sender": "john@moccet.com", "to": "me", "subject": "Budget proposal for Q4", "body_preview": "Attached is the budget breakdown for the engineering team next quarter.", "thread_id": "t-007", "is_read": False, "labels": ["budget", "finance"], "date": base - timedelta(days=1, hours=3)},
            {"sender": "noreply@github.com", "to": "me", "subject": "PR #142 merged: Auth module refactor", "body_preview": "Your pull request has been merged into main.", "thread_id": "t-008", "is_read": True, "labels": ["github", "pr"], "date": base - timedelta(hours=12)},
            {"sender": "alice@moccet.com", "to": "me", "subject": "Deadline reminder: Q3 deliverables", "body_preview": "Friendly reminder that Q3 deliverables are due next Friday.", "thread_id": "t-009", "is_read": False, "labels": ["deadline", "q3"], "date": base - timedelta(days=3)},
            {"sender": "team@moccet.com", "to": "engineering", "subject": "All-hands agenda", "body_preview": "Topics for tomorrow's all-hands: product roadmap, hiring update, Q3 retrospective.", "thread_id": "t-010", "is_read": True, "labels": ["meeting", "all-hands"], "date": base - timedelta(days=1, hours=6)},
            {"sender": "bob@moccet.com", "to": "me", "subject": "CI pipeline fix", "body_preview": "I pushed a fix for the flaky CI test. Should be green now.", "thread_id": "t-011", "is_read": True, "labels": ["ci", "engineering"], "date": base - timedelta(hours=18)},
            {"sender": "sarah@moccet.com", "to": "me", "subject": "FYI: Q3 doc from Sarah Chen", "body_preview": "Forwarding the competitive analysis doc for your review.", "thread_id": "t-012", "is_read": False, "labels": ["q3", "docs"], "date": base - timedelta(days=4)},
            {"sender": "john@moccet.com", "to": "me", "subject": "Lunch tomorrow?", "body_preview": "Want to grab lunch tomorrow around noon? New place on Market St.", "thread_id": "t-013", "is_read": True, "labels": ["personal"], "date": base - timedelta(hours=20)},
            {"sender": "notifications@slack.com", "to": "me", "subject": "New messages in #product", "body_preview": "You have 5 unread messages in #product channel.", "thread_id": "t-014", "is_read": True, "labels": ["slack", "notification"], "date": base - timedelta(hours=1)},
            {"sender": "cto@moccet.com", "to": "engineering", "subject": "Project Phoenix kickoff", "body_preview": "Excited to announce Project Phoenix. Kickoff meeting scheduled for Monday.", "thread_id": "t-015", "is_read": True, "labels": ["phoenix", "project", "kickoff"], "date": base - timedelta(days=5)},
        ]

    def _get_searchable_text(self, item: dict) -> str:
        labels = " ".join(item.get("labels", []))
        return f"{item['subject']} {item['sender']} {item['body_preview']} {labels}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"gmail:{item['thread_id']}"),
            source=self.service_type,
            title=item["subject"],
            snippet=item["body_preview"],
            timestamp=item["date"],
            local_score=min(score, 1.0),
            metadata={
                "sender": item["sender"],
                "to": item["to"],
                "subject": item["subject"],
                "body_preview": item["body_preview"],
                "thread_id": item["thread_id"],
                "is_read": item["is_read"],
                "labels": item["labels"],
            },
        )
