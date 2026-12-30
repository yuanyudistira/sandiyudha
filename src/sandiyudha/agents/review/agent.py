"""A stateless advisory agent without gateway or dispatcher references."""

from sandiyudha.contracts.agent import AgentManifest, AgentResult
from sandiyudha.contracts.review import AGENT_ID

from .catalog import select
from .rules import assess


class ManualApprovalReviewAgent:
    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            id=AGENT_ID,
            name="Manual Approval Review",
            version="1.0.0",
            capabilities=[],
            requested_permissions=[],
        )

    def execute(self, context, input_data) -> AgentResult:
        output = assess(*select(input_data["case_id"]))
        return AgentResult.success(context.run_id, AGENT_ID, output, step_count=1)
