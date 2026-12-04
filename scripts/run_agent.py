import argparse
import asyncio
import json
import time

from app.config import AGENT_REPORT_DIR
from app.mcp_client import SentinelMCPClient
from app.agent import SentinelAgent


async def main(incident_id: str):

    start = time.perf_counter()

    async with SentinelMCPClient() as client:

        agent = SentinelAgent(client)

        print(f"\nInvestigating {incident_id}...")

        result = await agent.investigate(
            incident_id
        )

    duration = round(
        time.perf_counter() - start,
        2,
    )

    print("\n=== AGENT EXECUTION TRACE ===")

    for event in result["trace"]:

        if event["event"] == "DECISION":

            decision = event["decision"]

            print(
                f"[{event['source']}] "
                f"{decision['action']} | "
                f"{decision['tool_name']}"
            )

            print("Reason:", decision["reason"])

        elif event["event"] == "TOOL_EXECUTION":

            print(
                f"Tool: {event['tool']} | "
                f"Success: {event['success']} | "
                f"Evidence: {event['observation_id']}"
            )

        elif event["event"] == "DECISION_FALLBACK":

            print(
                "Fallback:",
                event["error"],
            )

    print("\n=== FINAL DIAGNOSIS ===")

    print(json.dumps(
        result["diagnosis"],
        indent=2,
    ))

    print("\nStatus:", result["status"])
    print("Tool attempts:", result["steps"])
    print("Duration:", duration, "seconds")

    result["duration_seconds"] = duration

    output = (
        AGENT_REPORT_DIR
        / f"{incident_id}_agent.json"
    )

    output.write_text(
        json.dumps(result, indent=2),
        encoding="utf-8",
    )

    print("\nSaved:", output.name)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "incident_id",
        nargs="?",
        default="INC-001",
    )

    args = parser.parse_args()

    asyncio.run(main(args.incident_id))