"""
Demo Echo Agent implementation.

A trusted built-in agent for F0 testing. Uses mock model,
optionally calls char_count tool, returns structured result.

F0-003: Uses context.agent_id for verification, passes to tool dispatcher.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from sandiyudha.agents.demo.manifest import DEMO_MANIFEST
from sandiyudha.contracts.agent import AgentManifest, AgentResult
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification
from sandiyudha.contracts.tool import ToolRequest

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext
    from sandiyudha.gateway.model import ModelGatewayFacade
    from sandiyudha.integrations.tools import MockToolDispatcher


class DemoEchoAgent:
    """
    Demo Echo Agent for F0 testing.

    This agent:
    1. Takes synthetic input text
    2. Calls the mock model to process it
    3. Optionally calls the char_count tool
    4. Returns a structured result

    Security invariants:
    - Only uses mock model (no external calls)
    - Only calls granted capabilities
    - No real credentials or file reads
    - Input must be synthetic (not sensitive)
    - F0-003: Passes agent_id from context, not self-claimed
    """

    def __init__(
        self,
        model_gateway: ModelGatewayFacade,
        tool_dispatcher: MockToolDispatcher,
    ):
        """
        Initialize the demo agent.

        Args:
            model_gateway: Model gateway for inference.
            tool_dispatcher: Tool dispatcher for capabilities.
        """
        self._model_gateway = model_gateway
        self._tool_dispatcher = tool_dispatcher

    @property
    def manifest(self) -> AgentManifest:
        """Return the agent manifest."""
        return DEMO_MANIFEST

    def execute(self, context: RunContext, input_data: dict[str, Any]) -> AgentResult:
        """
        Execute the demo agent.

        Args:
            context: Run context with granted capabilities.
            input_data: Input containing "text" key with synthetic content.

        Returns:
            AgentResult with execution outcome.
        """
        start_time = time.monotonic()
        step_count = 0

        try:
            # Extract input text
            text = input_data.get("text", "")
            if not isinstance(text, str):
                return AgentResult.failure(
                    run_id=context.run_id,
                    agent_id=context.agent_id,  # Use context, not manifest
                    error_code="INVALID_INPUT",
                    error_message="INVALID_INPUT",  # Safe error message
                )

            # Default synthetic text if empty
            if not text:
                text = "Hello from SandiYudha demo agent!"

            step_count += 1
            output: dict[str, Any] = {
                "input_received": True,
                "input_length": len(text),
            }

            # Call mock model
            model_request = ModelRequest(
                model_alias="mock",
                messages=[
                    Message(
                        role=MessageRole.SYSTEM,
                        content="You are the SandiYudha demo agent. Echo the user's input.",
                    ),
                    Message(role=MessageRole.USER, content=text),
                ],
                purpose="demo_echo",
                classification=Classification.INTERNAL,
                request_id=f"{context.run_id}-model",
            )

            step_count += 1
            # F0-003: Pass context for verification
            model_response = self._model_gateway.generate(
                model_request,
                context.run_id,
                context=context,
            )
            output["model_response"] = model_response.content
            output["model_is_mock"] = model_response.is_mock

            # Optionally call char_count tool if granted
            if context.has_capability("tool:char_count"):
                step_count += 1
                tool_request = ToolRequest(
                    capability_id="tool:char_count",
                    arguments={"text": text},
                    run_id=context.run_id,
                )

                # F0-003: Pass agent_id from context for policy verification
                tool_result = self._tool_dispatcher.invoke(
                    tool_request,
                    context.granted_capabilities,
                    agent_id=context.agent_id,
                )

                if tool_result.status.value == "SUCCESS":
                    output["char_count"] = tool_result.result.get("char_count", 0)
                    output["word_count"] = tool_result.result.get("word_count", 0)
                    output["tool_called"] = True
                else:
                    output["tool_called"] = False
                    output["tool_error"] = tool_result.error_code  # Safe error code
            else:
                output["tool_called"] = False
                output["tool_reason"] = "CAPABILITY_NOT_GRANTED"

            # Calculate duration
            duration_ms = int((time.monotonic() - start_time) * 1000)

            return AgentResult.success(
                run_id=context.run_id,
                agent_id=context.agent_id,  # Use context, not manifest
                output=output,
                step_count=step_count,
                duration_ms=duration_ms,
            )

        except Exception:
            duration_ms = int((time.monotonic() - start_time) * 1000)

            # F0-005: Safe error message, not raw exception
            return AgentResult.failure(
                run_id=context.run_id,
                agent_id=context.agent_id,  # Use context, not manifest
                error_code="AGENT_ERROR",
                error_message="AGENT_ERROR",
                step_count=step_count,
                duration_ms=duration_ms,
            )
