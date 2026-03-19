"""
BrandVoiceAgent: reviews generated content against Exfluential brand voice
rules, flags violations, and returns an approved/revised version.
"""

from __future__ import annotations

import json

from ..models import (
    AgentOutput,
    BrandViolation,
    BrandVoiceReview,
    Campaign,
    GeneratedContent,
)
from .base import BRAND_VOICE_RULES, BaseAgent

SYSTEM_PROMPT = f"""
You are the brand voice guardian for Exfluential, a B2B healthcare SaaS platform.
Your role is to review content written by other agents and ensure it strictly
adheres to brand guidelines before it is approved for distribution.

{BRAND_VOICE_RULES}

REVIEW CRITERIA:
1. No hype/filler words (revolutionary, game-changing, transformative, seamless,
   best-in-class, unlock, leverage, cutting-edge, innovative, powerful, robust).
2. No passive voice.
3. No invented statistics or quotes — flag anything that should be [PLACEHOLDER].
4. No vague claims — every assertion must be specific and defensible.
5. Correct product name usage (Exfluential, not "the platform").
6. Tone matches B2B healthcare audience: direct, confident, practitioner-level.

OUTPUT FORMAT:
Return ONLY a JSON object — no prose, no markdown fences — with these fields:
{{
  "approved": <true|false>,
  "violations": [
    {{
      "phrase": "<the offending phrase>",
      "reason": "<why it violates brand voice>",
      "suggested_replacement": "<concrete alternative>"
    }}
  ],
  "revised_body": "<full revised body if approved=false, else null>",
  "notes": "<brief summary of changes or why it passed>",
  "confidence": <float 0.0-1.0>,
  "open_questions": ["<string>", ...],
  "warnings": ["<string>", ...]
}}
""".strip()


class BrandVoiceAgent(BaseAgent):
    AGENT_NAME = "brand_voice_agent"

    def review(
        self,
        content: GeneratedContent,
        campaign: Campaign,
    ) -> AgentOutput:
        positioning = campaign.positioning

        user_prompt = f"""
Review the following content piece for brand voice compliance.

APPROVED CLAIMS:
{json.dumps(positioning.approved_claims, indent=2)}

FORBIDDEN PHRASES:
{json.dumps(positioning.forbidden_phrases, indent=2)}

--- CONTENT TO REVIEW ---
Type: {content.content_type.value}
Channel: {content.channel.value}
Audience: {content.audience_segment.value}

Subject/Title: {content.subject_or_title}

Body:
{content.body}

CTA: {content.call_to_action}
--- END CONTENT ---

Return your review as JSON only.
""".strip()

        raw = self._call(SYSTEM_PROMPT, user_prompt, max_tokens=4096)
        data = self._parse_json(raw)

        violations = [
            BrandViolation(**v) for v in data.get("violations", [])
        ]
        review = BrandVoiceReview(
            task_id=content.task_id,
            approved=bool(data.get("approved", False)),
            violations=violations,
            revised_body=data.get("revised_body"),
            notes=data.get("notes", ""),
        )

        return self._envelope(
            payload=review.model_dump(),
            confidence=float(data.get("confidence", 0.8)),
            open_questions=data.get("open_questions", []),
            warnings=data.get("warnings", []),
        )
