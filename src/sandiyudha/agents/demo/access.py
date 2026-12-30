"""Fixed recommendation only. No gateway or approval handle is given to this agent."""

from dataclasses import asdict

from sandiyudha.contracts.agent import AgentManifest, AgentResult, Capability
from sandiyudha.contracts.approval import AGENT, CAP, Grant


class AccessAgent:
    manifest = AgentManifest(
        id=AGENT,
        name="Synthetic access proposal",
        version="1",
        capabilities=[
            Capability(id=CAP, name="Synthetic grant", description="Requires local approval")
        ],
    )

    def execute(self, context, input_data):
        return AgentResult.success(context.run_id, AGENT, asdict(Grant()))
