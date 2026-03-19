#!/usr/bin/env python3
"""
run_campaign.py — CLI entry point for the Exfluential campaign execution system.

Usage:
    python run_campaign.py <campaign_json> [--output <output_json>] [--verbose]

Example:
    python run_campaign.py campaigns/learning_module_q1_2026.json \\
        --output results/learning_module_q1_2026_result.json \\
        --verbose
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from campaign_builder import CampaignOrchestrator  # noqa: E402  (after load_dotenv)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Execute an Exfluential campaign and emit JSON results."
    )
    parser.add_argument(
        "campaign",
        help="Path to campaign definition JSON file",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Path to write the JSON result (defaults to stdout)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print progress to stderr",
    )
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(
            "ERROR: ANTHROPIC_API_KEY environment variable is not set.",
            file=sys.stderr,
        )
        return 1

    campaign_path = args.campaign
    if not Path(campaign_path).exists():
        print(f"ERROR: Campaign file not found: {campaign_path}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"Loading campaign: {campaign_path}", file=sys.stderr)

    orchestrator = CampaignOrchestrator()
    campaign = CampaignOrchestrator.load_campaign(campaign_path)

    if args.verbose:
        print(
            f"Executing campaign '{campaign.name}' "
            f"({len(campaign.content_tasks)} tasks) …",
            file=sys.stderr,
        )

    result = orchestrator.execute(campaign, verbose=args.verbose)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        serialised = CampaignOrchestrator.dump_result(result, path=args.output)
        if args.verbose:
            print(f"Results written to: {args.output}", file=sys.stderr)
        # Also print summary to stdout
        payload = result.get("payload", {})
        print(
            f"Campaign: {payload.get('campaign_name')}\n"
            f"  Total tasks:    {payload.get('total_tasks')}\n"
            f"  Approved:       {payload.get('approved_tasks')}\n"
            f"  Flagged:        {payload.get('flagged_tasks')}\n"
            f"  Confidence:     {result.get('confidence')}\n"
            f"  Open questions: {len(result.get('open_questions', []))}"
        )
    else:
        print(CampaignOrchestrator.dump_result(result))

    return 0


if __name__ == "__main__":
    sys.exit(main())
