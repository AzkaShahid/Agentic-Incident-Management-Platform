import pytest

from app.agent_models import (
    AgentDecision,
    Diagnosis,
)
from app.agent import (
    SentinelAgent,
    validate_decision,
    fallback_decision,
    required_evidence_collected,
    route_after_decision,
    ALLOWED_TOOLS,
    REQUIRED_TOOLS,
)
from app.config import MAX_AGENT_STEPS
from app.service_metrics import get_service_metrics


class FakeMCPClient:

    async def list_tools(self):

        return [
            {"name": name}
            for name in ALLOWED_TOOLS
        ]

    async def call_tool(self, name, arguments):

        if name == "get_incident":

            return {
                "incident_id": "INC-001",
                "affected_services": [
                    "payment-service"
                ],
            }

        if name == "analyze_incident_logs":

            return {
                "error_rate": 60,
                "frequent_errors": {
                    "DB_POOL_EXHAUSTED": 18
                },
            }

        if name == "classify_incident_severity":

            return {
                "severity": "P1",
                "category": "DATABASE_FAILURE",
            }

        if name == "inspect_service_metrics":

            return get_service_metrics(
                arguments["service"]
            )

        if name == "search_runbooks":

            return {
                "results": [
                    {"runbook_id": "RB-001"}
                ]
            }

        raise ValueError("Unknown tool")


class FakeLLM:

    def __init__(self, decisions=None):
        self.decisions = list(decisions or [])

    async def generate_structured(
        self,
        system_prompt,
        user_prompt,
        schema,
    ):

        if schema is AgentDecision:

            if self.decisions:
                return self.decisions.pop(0)

            raise RuntimeError(
                "Simulated LLM failure"
            )

        return Diagnosis(
            probable_root_cause=(
                "Database connection pool exhaustion"
            ),
            confidence="MEDIUM",
            evidence_ids=[
    "OBS-002",
    "OBS-004",
],
            alternative_causes=[
                "Long-running queries"
            ],
            recommended_actions=[
                "Inspect database connections"
            ],
            requires_human_approval=False,
            limitations=[
                "Simulated test diagnosis"
            ],
        )


@pytest.fixture
def state():

    return {
        "incident_id": "INC-001",
        "goal": "Investigate payment incident",
        "observations": [],
        "trace": [],
        "steps": 0,
        "available_tools": [
            {"name": name}
            for name in ALLOWED_TOOLS
        ],
    }


@pytest.mark.parametrize(
    "service, expected_status",
    [
        ("payment-service", "DEGRADED"),
        ("auth-service", "DEGRADED"),
        ("inventory-service", "UNHEALTHY"),
        ("shipping-service", "DEGRADED"),
        ("notification-service", "HEALTHY"),
    ],
)
def test_service_metrics(
    service,
    expected_status,
):

    result = get_service_metrics(service)

    assert result["status"] == expected_status


def test_unknown_service():

    with pytest.raises(ValueError):

        get_service_metrics(
            "unknown-service"
        )


def test_metrics_are_not_mutated():

    result = get_service_metrics(
        "payment-service"
    )

    result["cpu_percent"] = 999

    assert get_service_metrics(
        "payment-service"
    )["cpu_percent"] == 48


def test_unknown_tool_rejected(state):

    decision = AgentDecision(
        action="CALL_TOOL",
        tool_name="delete_database",
        reason="Unauthorized action",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_cross_incident_rejected(state):

    decision = AgentDecision(
        action="CALL_TOOL",
        tool_name="get_incident",
        arguments={
            "incident_id": "INC-999"
        },
        reason="Wrong incident",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_premature_finish_rejected(state):

    decision = AgentDecision(
        action="FINISH",
        reason="No investigation",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_invalid_service_rejected(state):

    decision = AgentDecision(
        action="CALL_TOOL",
        tool_name="inspect_service_metrics",
        arguments={
            "service": "auth-service"
        },
        reason="Outside incident scope",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_invalid_top_k(state):

    decision = AgentDecision(
        action="CALL_TOOL",
        tool_name="search_runbooks",
        arguments={
            "query": "database failure",
            "top_k": 100,
        },
        reason="Invalid retrieval limit",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_repeated_tool_rejected(state):

    state["observations"] = [
        {
            "tool_name": "get_incident",
            "success": True,
        }
    ]

    decision = AgentDecision(
        action="CALL_TOOL",
        tool_name="get_incident",
        arguments={
            "incident_id": "INC-001"
        },
        reason="Repeated tool",
    )

    with pytest.raises(ValueError):

        validate_decision(
            state,
            decision,
        )


def test_required_evidence_missing(state):

    assert not required_evidence_collected(
        state
    )


def test_required_evidence_complete(state):

    state["observations"] = [
        {
            "tool_name": name,
            "success": True,
        }
        for name in REQUIRED_TOOLS
    ]

    assert required_evidence_collected(
        state
    )


def test_failed_tool_not_counted(state):

    state["observations"] = [
        {
            "tool_name": name,
            "success": False,
        }
        for name in REQUIRED_TOOLS
    ]

    assert not required_evidence_collected(
        state
    )


def test_fallback_first_tool(state):

    decision = fallback_decision(state)

    assert decision.tool_name == "get_incident"


def test_maximum_steps(state):

    state["steps"] = MAX_AGENT_STEPS

    assert route_after_decision(
        state
    ) == "diagnose"


def test_execute_route(state):

    state["decision"] = {
        "action": "CALL_TOOL"
    }

    assert route_after_decision(
        state
    ) == "execute_tool"


def test_finish_route(state):

    state["decision"] = {
        "action": "FINISH"
    }

    assert route_after_decision(
        state
    ) == "diagnose"


@pytest.mark.asyncio
async def test_agent_fallback_workflow():

    agent = SentinelAgent(
        client=FakeMCPClient(),
        llm=FakeLLM(),
    )

    result = await agent.investigate(
        "INC-001"
    )

    assert result["status"] == (
        "DIAGNOSIS_COMPLETE"
    )

    assert required_evidence_collected(
        result
    )

    assert result["steps"] <= MAX_AGENT_STEPS


@pytest.mark.asyncio
async def test_human_approval_enforced():

    agent = SentinelAgent(
        client=FakeMCPClient(),
        llm=FakeLLM(),
    )

    result = await agent.investigate(
        "INC-001"
    )

    assert result["diagnosis"][
        "requires_human_approval"
    ] is True


@pytest.mark.asyncio
async def test_llm_tool_selection():

    llm = FakeLLM(
        decisions=[
            AgentDecision(
                action="CALL_TOOL",
                tool_name="get_incident",
                arguments={
                    "incident_id": "INC-001"
                },
                reason="Inspect incident",
            )
        ]
    )

    agent = SentinelAgent(
        client=FakeMCPClient(),
        llm=llm,
    )

    result = await agent.investigate(
        "INC-001"
    )

    assert any(
        event.get("source") == "LOCAL_LLM"
        for event in result["trace"]
    )


@pytest.mark.asyncio
async def test_invalid_evidence_reference():

    class InvalidEvidenceLLM(FakeLLM):

        async def generate_structured(
            self,
            system_prompt,
            user_prompt,
            schema,
        ):

            result = (
                await super().generate_structured(
                    system_prompt,
                    user_prompt,
                    schema,
                )
            )

            if schema is Diagnosis:

                result.evidence_ids = [
                    "OBS-999"
                ]

            return result

    agent = SentinelAgent(
        client=FakeMCPClient(),
        llm=InvalidEvidenceLLM(),
    )

    result = await agent.investigate(
        "INC-001"
    )

    assert result["status"] == (
        "HUMAN_REVIEW_REQUIRED"
    )


@pytest.mark.asyncio
async def test_failed_tools_stop_at_limit():

    class FailingClient(FakeMCPClient):

        async def call_tool(
            self,
            name,
            arguments,
        ):

            raise RuntimeError(
                "Simulated tool failure"
            )

    agent = SentinelAgent(
        client=FailingClient(),
        llm=FakeLLM(),
    )

    result = await agent.investigate(
        "INC-001"
    )

    assert result["steps"] == MAX_AGENT_STEPS

    assert result["status"] != (
        "DIAGNOSIS_COMPLETE"
    )