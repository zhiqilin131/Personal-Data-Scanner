from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class ServiceType(str, Enum):
    GMAIL = "gmail"
    CALENDAR = "calendar"
    SLACK = "slack"
    NOTION = "notion"
    GITHUB = "github"
    HEALTH = "health"


class RoutingMode(str, Enum):
    AUTO = "auto"
    BROAD = "broad"
    NARROW = "narrow"


class ServiceStatus(str, Enum):
    SUCCESS = "success"
    TIMEOUT = "timeout"
    ERROR = "error"


class ServiceResult(BaseModel):
    """A single hit returned by one MCP service."""

    result_id: str = Field(min_length=1)
    source: ServiceType
    title: str
    snippet: str
    timestamp: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)
    local_score: float = Field(default=0.0, ge=0.0, le=1.0)


class ServiceResponse(BaseModel):
    """
    One service's complete response, preserving local ordering.
    results[0] is rank 1, results[1] is rank 2, etc.
    The ranker uses this list-index as the local rank for RRF.
    """

    service: ServiceType
    status: ServiceStatus
    latency_ms: float = Field(ge=0.0)
    reason_selected: str
    results: list[ServiceResult] = Field(default_factory=list)
    error_message: str | None = None


class RoutingDecision(BaseModel):
    """Output of the relevance router."""

    query: str = Field(min_length=1)
    mode_used: RoutingMode
    selected_services: list[ServiceType] = Field(min_length=1)
    reasoning: dict[ServiceType, str]
    excluded_services: dict[ServiceType, str]
    confidence_scores: dict[ServiceType, float]

    @field_validator("confidence_scores")
    @classmethod
    def validate_confidence_scores(
        cls, confidence_scores: dict[ServiceType, float]
    ) -> dict[ServiceType, float]:
        for service, score in confidence_scores.items():
            if not 0.0 <= score <= 1.0:
                raise ValueError(
                    f"confidence score for {service.value} must be between 0.0 and 1.0"
                )
        return confidence_scores


class RankedResult(BaseModel):
    """A single result after cross-service fusion."""

    result: ServiceResult
    rrf_score: float
    keyword_score: float
    final_score: float
    contributing_services: list[ServiceType] = Field(min_length=1)


class PersonalContext(BaseModel):
    """Final output of a scan - everything the caller needs."""

    query: str = Field(min_length=1)
    routing: RoutingDecision
    service_responses: list[ServiceResponse] = Field(default_factory=list)
    ranked_results: list[RankedResult] = Field(default_factory=list)
    total_time_ms: float = Field(ge=0.0)
    timed_out_services: list[ServiceType] = Field(default_factory=list)
    errored_services: list[ServiceType] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def sync_failure_tracking(self) -> "PersonalContext":
        self.timed_out_services = [
            response.service
            for response in self.service_responses
            if response.status == ServiceStatus.TIMEOUT
        ]
        self.errored_services = [
            response.service
            for response in self.service_responses
            if response.status == ServiceStatus.ERROR
        ]
        return self
