from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class GitHubService(MCPService):
    service_type = ServiceType.GITHUB
    latency_range = (0.15, 0.5)  # 150-500ms

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        base = datetime(2026, 3, 22, 8, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"repo": "moccet/backend", "item_type": "PR", "title": "Auth module refactor", "body_preview": "Refactored the authentication module to use JWT tokens instead of sessions.", "state": "merged", "labels": ["refactor", "auth"], "author": "sarah", "date": base},
            {"repo": "moccet/backend", "item_type": "issue", "title": "Memory leak in worker pool", "body_preview": "Workers are not releasing connections properly, causing memory to grow unbounded.", "state": "open", "labels": ["bug", "critical"], "author": "bob", "date": base - timedelta(hours=5)},
            {"repo": "moccet/backend", "item_type": "PR", "title": "Add rate limiting middleware", "body_preview": "Implements rate limiting using token bucket algorithm. Configurable per endpoint.", "state": "open", "labels": ["feature", "middleware"], "author": "alice", "date": base - timedelta(hours=8)},
            {"repo": "moccet/frontend", "item_type": "issue", "title": "Dashboard loading slowly", "body_preview": "The main dashboard takes 5+ seconds to load. Need to investigate bundle size.", "state": "open", "labels": ["performance", "frontend"], "author": "john", "date": base - timedelta(days=1)},
            {"repo": "moccet/backend", "item_type": "commit", "title": "Fix CI pipeline configuration", "body_preview": "Updated the GitHub Actions workflow to fix the flaky integration test step.", "state": "committed", "labels": ["ci", "fix"], "author": "bob", "date": base - timedelta(hours=12)},
            {"repo": "moccet/backend", "item_type": "issue", "title": "Implement caching layer", "body_preview": "Add Redis caching for frequently accessed API endpoints to reduce latency.", "state": "open", "labels": ["feature", "performance"], "author": "alice", "date": base - timedelta(days=2)},
            {"repo": "moccet/infrastructure", "item_type": "PR", "title": "Terraform updates for staging", "body_preview": "Updated Terraform configs for the new staging environment setup.", "state": "merged", "labels": ["infrastructure", "deployment"], "author": "bob", "date": base - timedelta(days=1, hours=6)},
            {"repo": "moccet/backend", "item_type": "issue", "title": "API documentation outdated", "body_preview": "Several endpoints are missing from the OpenAPI spec. Need to update.", "state": "open", "labels": ["docs", "api"], "author": "sarah", "date": base - timedelta(days=3)},
            {"repo": "moccet/frontend", "item_type": "PR", "title": "Dark mode support", "body_preview": "Added dark mode theme toggle with system preference detection.", "state": "open", "labels": ["feature", "ui"], "author": "john", "date": base - timedelta(hours=18)},
            {"repo": "moccet/backend", "item_type": "commit", "title": "Merge branch 'feature/auth-refactor'", "body_preview": "Merged the auth refactor branch into main after passing all tests.", "state": "committed", "labels": ["auth", "merge"], "author": "sarah", "date": base - timedelta(hours=2)},
            {"repo": "moccet/backend", "item_type": "issue", "title": "Database migration for user roles", "body_preview": "Need to add new columns for role-based access control.", "state": "closed", "labels": ["database", "migration"], "author": "alice", "date": base - timedelta(days=4)},
            {"repo": "moccet/backend", "item_type": "PR", "title": "Project Phoenix API endpoints", "body_preview": "Initial implementation of Phoenix project REST API endpoints.", "state": "open", "labels": ["phoenix", "api", "feature"], "author": "alice", "date": base - timedelta(days=1, hours=3)},
            {"repo": "moccet/infrastructure", "item_type": "issue", "title": "Upgrade Kubernetes cluster", "body_preview": "Current cluster is running an outdated version. Plan upgrade to 1.28.", "state": "open", "labels": ["infrastructure", "upgrade"], "author": "bob", "date": base - timedelta(days=5)},
            {"repo": "moccet/backend", "item_type": "commit", "title": "Add health check endpoint", "body_preview": "Added /health endpoint returning service status and version info.", "state": "committed", "labels": ["health", "api"], "author": "bob", "date": base - timedelta(days=2, hours=8)},
            {"repo": "moccet/frontend", "item_type": "issue", "title": "Accessibility audit findings", "body_preview": "List of WCAG 2.1 AA violations found in the latest accessibility audit.", "state": "open", "labels": ["accessibility", "audit"], "author": "john", "date": base - timedelta(days=6)},
            {"repo": "moccet/backend", "item_type": "PR", "title": "Deployment automation improvements", "body_preview": "Improved the deployment script with better error handling and rollback support.", "state": "merged", "labels": ["deployment", "automation"], "author": "bob", "date": base - timedelta(days=3, hours=4)},
        ]

    _TYPE_EXPANSIONS = {
        "PR": "PR pull request requests",
        "issue": "issue issues",
        "commit": "commit commits",
    }

    def _get_searchable_text(self, item: dict) -> str:
        labels = " ".join(item.get("labels", []))
        type_text = self._TYPE_EXPANSIONS.get(item["item_type"], item["item_type"])
        return f"{item['repo']} {type_text} {item['title']} {item['body_preview']} {item['state']} {labels} {item['author']}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"github:{item['repo']}:{item['title']}"),
            source=self.service_type,
            title=f"[{item['item_type'].upper()}] {item['title']}",
            snippet=item["body_preview"],
            timestamp=item["date"],
            local_score=min(score, 1.0),
            metadata={
                "repo": item["repo"],
                "item_type": item["item_type"],
                "title": item["title"],
                "body_preview": item["body_preview"],
                "state": item["state"],
                "labels": item["labels"],
                "author": item["author"],
            },
        )
