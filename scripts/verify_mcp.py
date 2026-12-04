import asyncio
import json

from app.mcp_client import SentinelMCPClient


async def main():

    async with SentinelMCPClient() as client:

        tools = await client.list_tools()

        print("\n=== DISCOVERED MCP TOOLS ===")

        for tool in tools:
            print(tool["name"])

        print(f"\nTotal tools: {len(tools)}")

        print("\n=== INCIDENT DETAILS ===")

        incident = await client.call_tool(
            "get_incident",
            {"incident_id": "INC-001"},
        )

        print(json.dumps(incident, indent=2))

        print("\n=== LOG ANALYSIS ===")

        logs = await client.call_tool(
            "analyze_incident_logs",
            {"incident_id": "INC-001"},
        )

        print("Error rate:", logs["error_rate"])
        print("Errors:", logs["frequent_errors"])

        print("\n=== SERVICE METRICS ===")

        metrics = await client.call_tool(
            "inspect_service_metrics",
            {"service": "payment-service"},
        )

        print(json.dumps(metrics, indent=2))

        print("\n=== RUNBOOK SEARCH ===")

        runbooks = await client.call_tool(
            "search_runbooks",
            {
                "query": "Database connection pool exhausted",
                "top_k": 1,
            },
        )

        print(json.dumps(runbooks, indent=2))

        print("\nMCP verification successful")


if __name__ == "__main__":
    asyncio.run(main())