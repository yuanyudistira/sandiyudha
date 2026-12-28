"""Host-owned synthetic workload for the local proxy demonstration."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sandiyudha.contracts.agent import AgentManifest, AgentResult, TrustLevel
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext
    from sandiyudha.gateway.model import ModelGatewayFacade

PROXY_AGENT_ID = "demo.local_proxy"
PROXY_MODEL_ALIAS = "local-fast"
PROXY_PURPOSE = "synthetic_proxy_demo"
PROXY_PROMPT = "SandiYudha synthetic local transport check."


class LocalProxyDemoAgent:
    """Send a fixed synthetic prompt, independent of mission inputs."""

    manifest = AgentManifest(
        id=PROXY_AGENT_ID,
        version="1.0.0",
        name="Synthetic Local Proxy Demo",
        capabilities=[],
        trust_level=TrustLevel.BUILTIN,
    )

    def __init__(self, gateway: ModelGatewayFacade):
        self._gateway = gateway

    def execute(self, context: RunContext, input_data: dict) -> AgentResult:
        from sandiyudha.gateway.model import ModelDenied

        request = ModelRequest(
            model_alias=PROXY_MODEL_ALIAS,
            messages=[Message(role=MessageRole.USER, content=PROXY_PROMPT)],
            purpose=PROXY_PURPOSE,
            classification=Classification.PUBLIC,
            max_tokens=32,
            temperature=0.0,
        )
        try:
            response = self._gateway.generate(request, context.run_id)
        except ModelDenied as error:
            return AgentResult.failure(
                run_id=context.run_id,
                agent_id=context.agent_id,
                error_code=error.reason_code,
                error_message=error.reason_code,
                step_count=1,
            )
        return AgentResult.success(
            run_id=context.run_id,
            agent_id=context.agent_id,
            output={"model_response": response.content, "model_is_mock": response.is_mock},
            step_count=1,
        )
