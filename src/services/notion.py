from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class NotionService(MCPService):
    service_type = ServiceType.NOTION
    latency_range = (0.3, 1.5)  # 300-1500ms (deliberately slowest)

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        base = datetime(2026, 3, 21, 15, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"page_title": "Q3 Launch - Project Brief", "content_snippet": "Overview of the Q3 product launch including timeline, milestones, and team responsibilities.", "database_name": "Projects", "last_edited_by": "alice", "tags": ["q3", "launch", "project"], "date": base},
            {"page_title": "Product Roadmap 2026", "content_snippet": "Full roadmap for 2026 with quarterly milestones and feature priorities.", "database_name": "Strategy", "last_edited_by": "cto", "tags": ["roadmap", "strategy"], "date": base - timedelta(days=5)},
            {"page_title": "Onboarding Handbook", "content_snippet": "Step-by-step onboarding guide for new engineers. Covers tools, access, and first-week tasks.", "database_name": "HR", "last_edited_by": "hr", "tags": ["onboarding", "handbook", "new-hire"], "date": base - timedelta(days=10)},
            {"page_title": "Sprint Planning Template", "content_snippet": "Template for weekly sprint planning meetings. Includes sections for goals, blockers, and action items.", "database_name": "Engineering", "last_edited_by": "bob", "tags": ["sprint", "planning", "template"], "date": base - timedelta(days=3)},
            {"page_title": "Project Phoenix - Design Doc", "content_snippet": "Technical design document for Project Phoenix. Architecture decisions, API contracts, and data models.", "database_name": "Projects", "last_edited_by": "alice", "tags": ["phoenix", "design", "architecture"], "date": base - timedelta(days=1)},
            {"page_title": "Q3 Budget Breakdown", "content_snippet": "Detailed budget allocation for Q3 across engineering, marketing, and operations.", "database_name": "Finance", "last_edited_by": "john", "tags": ["budget", "q3", "finance"], "date": base - timedelta(days=7)},
            {"page_title": "Meeting Notes - All Hands", "content_snippet": "Notes from the latest all-hands meeting. Topics: roadmap updates, hiring, and team celebrations.", "database_name": "Meetings", "last_edited_by": "sarah", "tags": ["meeting", "all-hands", "notes"], "date": base - timedelta(days=2)},
            {"page_title": "Engineering Wiki - CI/CD", "content_snippet": "Documentation for the CI/CD pipeline setup, configuration, and troubleshooting guide.", "database_name": "Engineering", "last_edited_by": "bob", "tags": ["ci", "cd", "pipeline", "docs"], "date": base - timedelta(days=8)},
            {"page_title": "Marketing Campaign Playbook", "content_snippet": "Playbook for running email and social media campaigns. Includes templates and KPIs.", "database_name": "Marketing", "last_edited_by": "marketing", "tags": ["marketing", "campaign", "playbook"], "date": base - timedelta(days=12)},
            {"page_title": "Team Health Dashboard", "content_snippet": "Weekly team health metrics: velocity, bug count, deployment frequency, and morale surveys.", "database_name": "Engineering", "last_edited_by": "alice", "tags": ["health", "metrics", "dashboard"], "date": base - timedelta(days=4)},
            {"page_title": "Competitive Analysis Q3", "content_snippet": "Analysis of competitor features, pricing, and market positioning for Q3 planning.", "database_name": "Strategy", "last_edited_by": "sarah", "tags": ["competitive", "analysis", "q3"], "date": base - timedelta(days=6)},
            {"page_title": "API Reference - Auth Module", "content_snippet": "REST API documentation for the authentication module. Endpoints, request/response schemas.", "database_name": "Engineering", "last_edited_by": "bob", "tags": ["api", "auth", "reference"], "date": base - timedelta(days=9)},
            {"page_title": "Upcoming Deadlines Tracker", "content_snippet": "Shared tracker for all upcoming deadlines across teams. Updated weekly.", "database_name": "Projects", "last_edited_by": "alice", "tags": ["deadlines", "tracker", "schedule"], "date": base - timedelta(days=1)},
            {"page_title": "Exercise and Wellness Program", "content_snippet": "Company wellness initiative details. Gym memberships, step challenges, and health resources.", "database_name": "HR", "last_edited_by": "hr", "tags": ["exercise", "wellness", "health"], "date": base - timedelta(days=15)},
            {"page_title": "Deployment Runbook", "content_snippet": "Step-by-step deployment runbook for production releases. Includes rollback procedures.", "database_name": "Engineering", "last_edited_by": "bob", "tags": ["deployment", "runbook", "production"], "date": base - timedelta(days=11)},
        ]

    def _get_searchable_text(self, item: dict) -> str:
        tags = " ".join(item.get("tags", []))
        return f"{item['page_title']} {item['content_snippet']} {item['database_name']} {tags}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"notion:{item['page_title']}"),
            source=self.service_type,
            title=item["page_title"],
            snippet=item["content_snippet"],
            timestamp=item["date"],
            local_score=min(score, 1.0),
            metadata={
                "page_title": item["page_title"],
                "content_snippet": item["content_snippet"],
                "database_name": item["database_name"],
                "last_edited_by": item["last_edited_by"],
                "tags": item["tags"],
            },
        )
