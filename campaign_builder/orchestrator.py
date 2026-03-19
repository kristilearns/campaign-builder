"""
CampaignOrchestrator: drives the full campaign execution pipeline.

Flow per ContentTask:
  1. ContentGenerationAgent  →  draft content
  2. BrandVoiceAgent         →  review + approve/revise
  3. Emit a final CampaignExecutionResult with all outputs as JSON
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .agents import BrandVoiceAgent, ContentGenerationAgent
from .models import (
    Campaign,
    CampaignExecutionResult,
    GeneratedContent,
)


class CampaignOrchestrator:
    def __init__(self, api_key: str | None = None) -> None:
        self._content_agent = ContentGenerationAgent(api_key=api_key)
        self._brand_agent = BrandVoiceAgent(api_key=api_key)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute(self, campaign: Campaign, verbose: bool = False) -> dict:
        """
        Run the full campaign and return a JSON-serialisable dict that includes
        agent_id, timestamp, confidence, and the CampaignExecutionResult payload.
        """
        result = CampaignExecutionResult(
            campaign_id=campaign.campaign_id,
            campaign_name=campaign.name,
            total_tasks=len(campaign.content_tasks),
        )

        all_open_questions: list[str] = []
        confidence_scores: list[float] = []

        for task in campaign.content_tasks:
            if verbose:
                print(f"  [task {task.task_id}] generating {task.content_type.value} …")

            # Step 1 — generate content
            content_output = self._content_agent.run(task, campaign)
            all_open_questions.extend(content_output.open_questions)
            confidence_scores.append(content_output.confidence)

            generated = GeneratedContent(**content_output.payload)

            # Step 2 — brand voice review
            if verbose:
                print(f"  [task {task.task_id}] reviewing brand voice …")

            review_output = self._brand_agent.review(generated, campaign)
            all_open_questions.extend(review_output.open_questions)
            confidence_scores.append(review_output.confidence)

            review_data = review_output.payload
            approved = review_data.get("approved", False)

            # Use revised body if brand voice agent rewrote it
            final_body = (
                review_data.get("revised_body") or generated.body
            )

            if approved:
                result.approved_tasks += 1
            else:
                result.flagged_tasks += 1

            result.content_items.append(
                {
                    "task_id": task.task_id,
                    "content_type": task.content_type.value,
                    "channel": task.channel.value,
                    "audience_segment": task.audience_segment.value,
                    "subject_or_title": generated.subject_or_title,
                    "body": final_body,
                    "call_to_action": generated.call_to_action,
                    "word_count": generated.word_count,
                    "brand_voice_approved": approved,
                    "brand_voice_violations": review_data.get("violations", []),
                    "brand_voice_notes": review_data.get("notes", ""),
                    "generation_agent_id": self._content_agent.agent_id,
                    "review_agent_id": self._brand_agent.agent_id,
                    "generation_confidence": content_output.confidence,
                    "review_confidence": review_output.confidence,
                }
            )

        result.open_questions = list(dict.fromkeys(all_open_questions))  # dedupe

        avg_confidence = (
            sum(confidence_scores) / len(confidence_scores)
            if confidence_scores
            else 0.0
        )

        # Wrap in the standard agent output envelope
        return {
            "agent_id": f"orchestrator:{campaign.campaign_id}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "confidence": round(avg_confidence, 3),
            "open_questions": result.open_questions,
            "payload": result.model_dump(),
        }

    @staticmethod
    def load_campaign(path: str) -> Campaign:
        with open(path, "r") as fh:
            data = json.load(fh)
        return Campaign.model_validate(data)

    @staticmethod
    def dump_result(result: dict, path: str | None = None) -> str:
        serialised = json.dumps(result, indent=2)
        if path:
            with open(path, "w") as fh:
                fh.write(serialised)
        return serialised
