import argparse
import asyncio
import json

from time import perf_counter

from app.config import (
    AGENT_REPORT_DIR,
    EVALUATION_DIR,
)

from app.agent import SentinelAgent
from app.mcp_client import SentinelMCPClient

from app.evaluation import (
    EXPECTED_RESULTS,
    evaluate_report,
    summarize_evaluations,
)


async def evaluate_live(incident_ids):

    reports = {}

    async with SentinelMCPClient() as client:

        agent = SentinelAgent(client)

        for incident_id in incident_ids:

            print(
                f"\nInvestigating {incident_id}..."
            )

            started = perf_counter()

            report = await agent.investigate(
                incident_id
            )

            report["duration_seconds"] = round(
                perf_counter() - started,
                2,
            )

            reports[incident_id] = report

            path = (
                AGENT_REPORT_DIR
                / f"{incident_id}_agent.json"
            )

            path.write_text(
                json.dumps(report, indent=2),
                encoding="utf-8",
            )

    return reports


def load_saved_reports(incident_ids):

    reports = {}

    for incident_id in incident_ids:

        path = (
            AGENT_REPORT_DIR
            / f"{incident_id}_agent.json"
        )

        if not path.exists():

            print(
                f"Skipping {incident_id}: "
                "No saved report"
            )

            continue

        reports[incident_id] = json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

    return reports


async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--live",
        action="store_true",
    )

    parser.add_argument(
        "--incident",
        choices=list(EXPECTED_RESULTS),
    )

    args = parser.parse_args()

    incident_ids = (
        [args.incident]
        if args.incident
        else list(EXPECTED_RESULTS)
    )

    if args.live:

        reports = await evaluate_live(
            incident_ids
        )

    else:

        reports = load_saved_reports(
            incident_ids
        )

    results = []

    for incident_id, report in reports.items():

        evaluation = evaluate_report(
            incident_id,
            report,
        )

        results.append(evaluation)

        print("\n=== INCIDENT EVALUATION ===")

        print(json.dumps(
            evaluation,
            indent=2,
        ))

    summary = summarize_evaluations(
        results
    )

    output = {
        "mode": (
            "LIVE"
            if args.live
            else "SAVED_REPORTS"
        ),

        "requested_incidents": incident_ids,

        "evaluated_incidents": list(reports),

        "summary": summary,

        "results": results,
    }

    print("\n=== EVALUATION SUMMARY ===")

    print(json.dumps(
        summary,
        indent=2,
    ))

    output_path = (
        EVALUATION_DIR
        / "agent_evaluation.json"
    )

    output_path.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print("\nSaved:", output_path)


if __name__ == "__main__":

    asyncio.run(main())