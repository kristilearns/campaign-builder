"""
BaseAgent: shared Anthropic client setup, JSON envelope construction,
and brand voice system prompt fragment for all Exfluential agents.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

import anthropic

from ..models import AgentOutput

# Shared brand voice instructions injected into every agent's system prompt.
BRAND_VOICE_RULES = """
BRAND VOICE RULES (non-negotiable):
- Audience: B2B healthcare marketers — Brand Directors, Field Enablement, Commercial Ops.
- Tone: Confident, direct, practitioner-level. No hype words (revolutionary, game-changing,
  transformative, seamless, best-in-class, unlock, leverage, cutting-edge).
- Use concrete outcomes and specific capabilities, not vague claims.
- Avoid passive voice. Never use "utilize" when "use" works.
- Do not invent statistics or customer quotes. Mark any placeholder with [PLACEHOLDER].
- Do not reference roadmap features as if they are live.
- Platform name: Exfluential (never "the platform" in isolation).
- Module focus: Learning module — structured learning for distributed provider networks.
""".strip()


class BaseAgent:
    """
    Abstract base for all Exfluential campaign agents.
    Wraps the Anthropic client and enforces the JSON output envelope.
    """

    AGENT_NAME: str = "base_agent"

    def __init__(self, api_key: str | None = None) -> None:
        self.agent_id = f"{self.AGENT_NAME}:{uuid.uuid4().hex[:8]}"
        self._client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _envelope(
        self,
        payload: dict,
        confidence: float,
        open_questions: list[str] | None = None,
        warnings: list[str] | None = None,
    ) -> AgentOutput:
        return AgentOutput(
            agent_id=self.agent_id,
            timestamp=self._now(),
            confidence=confidence,
            payload=payload,
            open_questions=open_questions or [],
            warnings=warnings or [],
        )

    def _stream_text(self, system: str, user: str, max_tokens: int = 4096) -> str:
        """Stream a completion and return the full text."""
        with self._client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            return stream.get_final_message().content[-1].text  # type: ignore[union-attr]

    def _call(self, system: str, user: str, max_tokens: int = 4096) -> str:
        """Non-streaming call, returns text of the last content block."""
        response = self._client.messages.create(
            model="claude-opus-4-6",
            max_tokens=max_tokens,
            thinking={"type": "adaptive"},
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        for block in reversed(response.content):
            if block.type == "text":
                return block.text
        return ""

    def _parse_json(self, raw: str) -> dict:
        """Extract and parse JSON from a model response (handles fenced blocks)."""
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.splitlines()
            # Drop opening fence and optional closing fence
            inner = lines[1:]
            if inner and inner[-1].startswith("```"):
                inner = inner[:-1]
            raw = "\n".join(inner).strip()
        return json.loads(raw)
