"""
Host-owned protected synthetic workload for F1-B privacy gateway demonstration.

F1B1-004: Dedicated host-controlled protected synthetic demonstration agent.
This agent sends multi-role messages containing synthetic PII through
the privacy-protected model gateway path.

Security invariants:
- BUILTIN trust level (assigned by host, not agent)
- Uses only the local-fast-protected model alias
- Sends synthetic-only workload (no user-provided sensitive data)
- All PII in messages is synthetic test data
- Does NOT weaken the existing synthetic-only boundary
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sandiyudha.contracts.agent import AgentManifest, AgentResult, TrustLevel
from sandiyudha.contracts.model import Message, MessageRole, ModelRequest
from sandiyudha.contracts.privacy import Classification

if TYPE_CHECKING:
    from sandiyudha.contracts.mission import RunContext
    from sandiyudha.gateway.model import ModelGatewayFacade

# =============================================================================
# Agent Constants
# =============================================================================

PROTECTED_PROXY_AGENT_ID = "demo.protected_proxy"
PROTECTED_PROXY_MODEL_ALIAS = "local-fast-protected"
PROTECTED_PROXY_PURPOSE = "protected_synthetic_demo"

# Synthetic PII for multi-role message fixture
# These are test values and NOT real sensitive data
_SYNTHETIC_NIK = "3171231505950001"
_SYNTHETIC_EMAIL = "synthetic.person@test.local"
_SYNTHETIC_PHONE = "+628123456789"


def create_protected_messages() -> list[Message]:
    """
    Create multi-role messages with synthetic PII for privacy testing.

    Returns messages with system, user, and assistant roles containing
    synthetic sensitive data that the privacy adapter should redact.

    Returns:
        List of Message objects covering all supported roles.
    """
    return [
        Message(
            role=MessageRole.SYSTEM,
            content=(
                f"User profile: email={_SYNTHETIC_EMAIL}, ID={_SYNTHETIC_NIK}. "
                "Process this request following privacy guidelines."
            ),
        ),
        Message(
            role=MessageRole.USER,
            content=(
                f"My phone is {_SYNTHETIC_PHONE}. Please verify my identity "
                "and help me with my account."
            ),
        ),
        Message(
            role=MessageRole.ASSISTANT,
            content=(
                f"I found your record with NIK {_SYNTHETIC_NIK}. "
                "I'll help you with your account inquiry."
            ),
        ),
    ]


class ProtectedSyntheticDemoAgent:
    """
    Protected synthetic demonstration agent for F1-B.

    Sends multi-role messages containing synthetic PII through the
    privacy-protected model gateway path. Used to verify:
    - Privacy adapter processes all message roles
    - Redaction markers appear in protected output
    - Original sensitive values never reach HTTP destination
    - Privacy evidence is properly recorded
    - Mission outcome is successful

    F1B1-004: Does NOT weaken the existing synthetic-only boundary.
    This agent is registered alongside (not replacing) the existing
    LocalProxyDemoAgent from F1-A.
    """

    manifest = AgentManifest(
        id=PROTECTED_PROXY_AGENT_ID,
        version="1.0.0",
        name="Protected Synthetic Demo",
        description=(
            "Host-controlled agent for testing privacy-protected model gateway. "
            "Sends synthetic PII through SandiRaksa SDK protection path."
        ),
        capabilities=[],
        trust_level=TrustLevel.BUILTIN,
    )

    def __init__(self, gateway: ModelGatewayFacade):
        """
        Initialize protected proxy agent.

        Args:
            gateway: Model gateway with privacy protection enabled.
        """
        self._gateway = gateway

    def execute(self, context: RunContext, input_data: dict) -> AgentResult:
        """
        Execute protected synthetic workload.

        Creates a multi-role model request with synthetic PII and sends it
        through the privacy-protected gateway. The gateway should:
        1. Apply SandiRaksa SDK protection to all message content
        2. Verify protection evidence before dispatch
        3. Send protected (redacted) content to HTTP endpoint
        4. Record privacy evidence in mission outcome

        Args:
            context: Run context with authorization info.
            input_data: Input data (mostly ignored, uses synthetic fixture).

        Returns:
            AgentResult with model response and privacy evidence.
        """
        from sandiyudha.gateway.model import ModelDenied

        # Create multi-role request with synthetic PII
        # This is host-controlled synthetic data, not user input
        messages = create_protected_messages()

        request = ModelRequest(
            model_alias=PROTECTED_PROXY_MODEL_ALIAS,
            messages=messages,
            purpose=PROTECTED_PROXY_PURPOSE,
            classification=Classification.INTERNAL,  # Host-controlled synthetic data
            max_tokens=64,
            temperature=0.0,
        )

        try:
            response = self._gateway.generate(request, context.run_id)
        except ModelDenied as error:
            return AgentResult.failure(
                run_id=context.run_id,
                agent_id=context.agent_id,
                error_code=error.reason_code,
                error_message=error.reason_code,  # Safe error code only
                step_count=1,
            )

        # Build output with model response info
        # Note: response.content may be from mock or real HTTP endpoint
        output = {
            "model_response": response.content,
            "model_is_mock": response.is_mock,
            "model_alias": response.model_alias,
            "message_count": len(messages),
            "roles_sent": [msg.role.value for msg in messages],
        }

        return AgentResult.success(
            run_id=context.run_id,
            agent_id=context.agent_id,
            output=output,
            step_count=1,
        )


__all__ = [
    "PROTECTED_PROXY_AGENT_ID",
    "PROTECTED_PROXY_MODEL_ALIAS",
    "PROTECTED_PROXY_PURPOSE",
    "ProtectedSyntheticDemoAgent",
    "create_protected_messages",
]
