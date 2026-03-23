from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.models.schemas import ServiceResult, ServiceType

from .base import MCPService


class CalendarService(MCPService):
    service_type = ServiceType.CALENDAR
    latency_range = (0.08, 0.2)  # 80-200ms

    def __init__(self, seed: int = 42) -> None:
        super().__init__(seed)
        today = datetime(2026, 3, 22, 0, 0, tzinfo=timezone.utc)
        self.data_pool: list[dict] = [
            {"event_title": "Team standup", "start_time": today.replace(hour=9, minute=30), "end_time": today.replace(hour=9, minute=45), "attendees": ["alice", "bob", "sarah"], "location": "Zoom", "is_recurring": True, "description": "Daily standup happening today to sync on blockers"},
            {"event_title": "1:1 with Sarah", "start_time": today.replace(hour=10), "end_time": today.replace(hour=10, minute=30), "attendees": ["sarah"], "location": "Conference Room B", "is_recurring": True, "description": "Weekly check-in happening today"},
            {"event_title": "Q3 Launch Review", "start_time": today.replace(hour=14), "end_time": today.replace(hour=15), "attendees": ["alice", "bob", "sarah", "john", "cto"], "location": "Main Conference Room", "is_recurring": False, "description": "Review launch readiness and timeline happening today"},
            {"event_title": "Lunch break", "start_time": today.replace(hour=12), "end_time": today.replace(hour=13), "attendees": [], "location": "", "is_recurring": True, "description": "Lunch happening today"},
            {"event_title": "Sprint planning", "start_time": (today + timedelta(days=1)).replace(hour=10), "end_time": (today + timedelta(days=1)).replace(hour=11), "attendees": ["alice", "bob", "sarah"], "location": "Zoom", "is_recurring": True, "description": "Plan upcoming sprint goals and deadlines"},
            {"event_title": "All-hands meeting", "start_time": (today + timedelta(days=1)).replace(hour=15), "end_time": (today + timedelta(days=1)).replace(hour=16), "attendees": ["everyone"], "location": "Auditorium", "is_recurring": False, "description": "Company-wide update on roadmap and hiring"},
            {"event_title": "Project Phoenix kickoff", "start_time": (today + timedelta(days=3)).replace(hour=9), "end_time": (today + timedelta(days=3)).replace(hour=10, minute=30), "attendees": ["alice", "cto", "john"], "location": "Main Conference Room", "is_recurring": False, "description": "Kick off the Phoenix project initiative"},
            {"event_title": "Upcoming deadlines: Q3 deliverables", "start_time": (today + timedelta(days=5)).replace(hour=17), "end_time": (today + timedelta(days=5)).replace(hour=17), "attendees": [], "location": "", "is_recurring": False, "description": "Final deadlines for Q3 deliverables"},
            {"event_title": "Dentist appointment", "start_time": (today + timedelta(days=2)).replace(hour=14), "end_time": (today + timedelta(days=2)).replace(hour=15), "attendees": [], "location": "Downtown Dental", "is_recurring": False, "description": "Routine dental checkup"},
            {"event_title": "Workout session", "start_time": today.replace(hour=7), "end_time": today.replace(hour=8), "attendees": [], "location": "Gym", "is_recurring": True, "description": "Morning exercise routine"},
            {"event_title": "Budget review meeting", "start_time": (today + timedelta(days=4)).replace(hour=11), "end_time": (today + timedelta(days=4)).replace(hour=12), "attendees": ["john", "cfo"], "location": "Finance Room", "is_recurring": False, "description": "Review Q4 budget proposals"},
            {"event_title": "Onboarding session - new hire", "start_time": (today + timedelta(days=1)).replace(hour=13), "end_time": (today + timedelta(days=1)).replace(hour=14), "attendees": ["hr", "new_hire"], "location": "Room 201", "is_recurring": False, "description": "New team member onboarding walkthrough"},
        ]

    def _get_searchable_text(self, item: dict) -> str:
        attendees = " ".join(item.get("attendees", []))
        description = item.get("description", "")
        return f"{item['event_title']} {attendees} {item['location']} {description}"

    def _build_result(self, item: dict, score: float) -> ServiceResult:
        return ServiceResult(
            result_id=self._make_id(f"calendar:{item['event_title']}"),
            source=self.service_type,
            title=item["event_title"],
            snippet=f"{item['start_time'].strftime('%b %d %I:%M %p')} - {item['end_time'].strftime('%I:%M %p')} @ {item['location'] or 'No location'}",
            timestamp=item["start_time"],
            local_score=min(score, 1.0),
            metadata={
                "event_title": item["event_title"],
                "start_time": item["start_time"].isoformat(),
                "end_time": item["end_time"].isoformat(),
                "attendees": item["attendees"],
                "location": item["location"],
                "is_recurring": item["is_recurring"],
            },
        )
