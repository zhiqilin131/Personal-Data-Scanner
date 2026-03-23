from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class HealthService(MCPService):
    service_type = ServiceType.HEALTH
    latency_range = (0.05, 0.15)  # 50-150ms (fastest service)

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        today = datetime(2026, 3, 22, 0, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"metric_type": "steps", "value": 8432, "unit": "steps", "date": today, "source_device": "Apple Watch"},
            {"metric_type": "steps", "value": 10251, "unit": "steps", "date": today - timedelta(days=1), "source_device": "Apple Watch"},
            {"metric_type": "steps", "value": 6100, "unit": "steps", "date": today - timedelta(days=2), "source_device": "Apple Watch"},
            {"metric_type": "heart_rate", "value": 72, "unit": "bpm", "date": today, "source_device": "Apple Watch"},
            {"metric_type": "heart_rate", "value": 68, "unit": "bpm", "date": today - timedelta(days=1), "source_device": "Apple Watch"},
            {"metric_type": "sleep", "value": 7.2, "unit": "hours", "date": today, "source_device": "Apple Watch"},
            {"metric_type": "sleep", "value": 6.5, "unit": "hours", "date": today - timedelta(days=1), "source_device": "Apple Watch"},
            {"metric_type": "sleep", "value": 8.1, "unit": "hours", "date": today - timedelta(days=2), "source_device": "Apple Watch"},
            {"metric_type": "sleep", "value": 5.9, "unit": "hours", "date": today - timedelta(days=3), "source_device": "Apple Watch"},
            {"metric_type": "calories", "value": 2150, "unit": "kcal", "date": today, "source_device": "MyFitnessPal"},
            {"metric_type": "calories", "value": 1980, "unit": "kcal", "date": today - timedelta(days=1), "source_device": "MyFitnessPal"},
            {"metric_type": "exercise", "value": 45, "unit": "minutes", "date": today, "source_device": "Apple Watch"},
            {"metric_type": "exercise", "value": 30, "unit": "minutes", "date": today - timedelta(days=1), "source_device": "Apple Watch"},
            {"metric_type": "exercise", "value": 60, "unit": "minutes", "date": today - timedelta(days=3), "source_device": "Apple Watch"},
        ]

    def _get_searchable_text(self, item: dict) -> str:
        return f"{item['metric_type']} {item['value']} {item['unit']} {item['source_device']}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"health:{item['metric_type']}:{item['date'].isoformat()}"),
            source=self.service_type,
            title=f"{item['metric_type'].replace('_', ' ').title()}: {item['value']} {item['unit']}",
            snippet=f"Recorded on {item['date'].strftime('%b %d, %Y')} via {item['source_device']}",
            timestamp=item["date"],
            local_score=min(score, 1.0),
            metadata={
                "metric_type": item["metric_type"],
                "value": item["value"],
                "unit": item["unit"],
                "date": item["date"].isoformat(),
                "source_device": item["source_device"],
            },
        )
