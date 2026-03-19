"""
ContentGenerationAgent: generates campaign content pieces from a ContentTask
and the parent Campaign's positioning.
"""

from __future__ import annotations

import json

from ..models import (
    AgentOutput,
    Campaign,
    ContentTask,
    GeneratedContent,
)
from .base import BRAND_VOICE_RULES, BaseAgent

SYSTEM_PROMPT = f"""
You are a B2B content strategist for Exfluential, a healthcare SaaS platform.
Your job is to write campaign content that converts brand marketers into champions
of Exfluential's Learning module.

{BRAND_VOICE_RULES}

OUTPUT FORMAT:
Return ONLY a JSON object — no prose, no markdown fences — with these fields:
{{
  "subject_or_title": "<string>",
  "body": "<string>",
  "call_to_action": "<string>",
  "word_count": <integer>,
  "confidence_rationale": "<one sentence explaining your confidence score>",
  "confidence": <float 0.0-1.0>,
  "open_questions": ["<string>", ...],
  "warnings": ["<string>", ...]
}}
""".strip()


class ContentGenerationAgent(BaseAgent):
    AGENT_NAME = "content_generation_agent"

    def run(self, task: ContentTask, campaign: Campaign) -> AgentOutput:
        positioning = campaign.positioning
        user_prompt = f"""
CAMPAIGN: {campaign.name}
OBJECTIVE: {campaign.objective}
MODULE FOCUS: {campaign.module_focus}

POSITIONING:
Primary message: {positioning.primary_message}
Proof points:
{json.dumps(positioning.proof_points, indent=2)}
Differentiation: {positioning.differentiation}

APPROVED CLAIMS (only use these — do not invent others):
{json.dumps(positioning.approved_claims, indent=2)}

FORBIDDEN PHRASES (never use):
{json.dumps(positioning.forbidden_phrases, indent=2)}

YOUR TASK:
Content type: {task.content_type.value}
Channel: {task.channel.value}
Target audience segment: {task.audience_segment.value}
Goal: {task.goal}
{f"Target word count: {task.word_count_target}" if task.word_count_target else ""}
{f"Context notes: {task.context_notes}" if task.context_notes else ""}

Write the content now. Return JSON only.
""".strip()

        raw = self._call(SYSTEM_PROMPT, user_prompt, max_tokens=8192)
        data = self._parse_json(raw)

        generated = GeneratedContent(
            task_id=task.task_id,
            content_type=task.content_type,
            channel=task.channel,
            audience_segment=task.audience_segment,
            subject_or_title=data.get("subject_or_title", ""),
            body=data.get("body", ""),
            call_to_action=data.get("call_to_action", ""),
            word_count=data.get("word_count", 0),
        )

        return self._envelope(
            payload=generated.model_dump(),
            confidence=float(data.get("confidence", 0.75)),
            open_questions=data.get("open_questions", []),
            warnings=data.get("warnings", []),
        )
