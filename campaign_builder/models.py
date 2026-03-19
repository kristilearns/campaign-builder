"""
Pydantic models for Exfluential campaign execution.
All agent outputs must carry agent_id, timestamp, and confidence.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class ContentType(str, Enum):
    EMAIL = "email"
    LINKEDIN_POST = "linkedin_post"
    BLOG_POST = "blog_post"
    ONE_PAGER = "one_pager"
    WEBINAR_SCRIPT = "webinar_script"
    SALES_ENABLEMENT = "sales_enablement"


class Channel(str, Enum):
    EMAIL = "email"
    LINKEDIN = "linkedin"
    WEBSITE = "website"
    SALES = "sales"
    EVENTS = "events"


class AudienceSegment(str, Enum):
    BRAND_DIRECTORS = "brand_directors"
    FIELD_ENABLEMENT = "field_enablement"
    COMMERCIAL_OPS = "commercial_ops"
    MEDICAL_AFFAIRS = "medical_affairs"


# ---------------------------------------------------------------------------
# Campaign definition (input)
# ---------------------------------------------------------------------------


class Positioning(BaseModel):
    primary_message: str
    proof_points: list[str]
    differentiation: str
    approved_claims: list[str]
    forbidden_phrases: list[str] = Field(
        default_factory=list,
        description="Words/phrases that violate brand voice",
    )


class ContentTask(BaseModel):
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    content_type: ContentType
    channel: Channel
    audience_segment: AudienceSegment
    goal: str
    word_count_target: int | None = None
    context_notes: str = ""


class Campaign(BaseModel):
    campaign_id: str
    name: str
    objective: str
    module_focus: str = Field(description="Which Exfluential module this campaign promotes")
    positioning: Positioning
    target_audiences: list[AudienceSegment]
    content_tasks: list[ContentTask]
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Agent output envelope (all agents return this)
# ---------------------------------------------------------------------------


class AgentOutput(BaseModel):
    agent_id: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    confidence: float = Field(ge=0.0, le=1.0)
    payload: dict[str, Any]
    open_questions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Content generation output
# ---------------------------------------------------------------------------


class GeneratedContent(BaseModel):
    task_id: str
    content_type: ContentType
    channel: Channel
    audience_segment: AudienceSegment
    subject_or_title: str
    body: str
    call_to_action: str
    word_count: int


# ---------------------------------------------------------------------------
# Brand voice review output
# ---------------------------------------------------------------------------


class BrandViolation(BaseModel):
    phrase: str
    reason: str
    suggested_replacement: str


class BrandVoiceReview(BaseModel):
    task_id: str
    approved: bool
    violations: list[BrandViolation] = Field(default_factory=list)
    revised_body: str | None = None
    notes: str = ""


# ---------------------------------------------------------------------------
# Campaign execution summary
# ---------------------------------------------------------------------------


class CampaignExecutionResult(BaseModel):
    campaign_id: str
    campaign_name: str
    executed_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    content_items: list[dict[str, Any]] = Field(default_factory=list)
    total_tasks: int = 0
    approved_tasks: int = 0
    flagged_tasks: int = 0
    open_questions: list[str] = Field(default_factory=list)
