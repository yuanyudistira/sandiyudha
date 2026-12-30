"""
Mock tool dispatcher for SandiYudha.

Authorized tool invocation with policy enforcement.
F0 supports only the char_count mock tool.

F0-002 remediation: Reserve budget BEFORE adapter invocation.
F0-003 remediation: Mandatory run authorization via ActiveRunRegistry.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from sandiyudha.contracts.agent import AgentResult, TrustLevel
from sandiyudha.contracts.approval import AGENT, CAP, Decision
from sandiyudha.contracts.tool import ToolRequest, ToolResult
from sandiyudha.runtime.run_registry import RunAuthorizationError

if TYPE_CHECKING:
    from collections.abc import Callable

    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.governance.policy import Policy
    from sandiyudha.runtime.run_registry import ActiveRunRegistry


class AgentTools:
    """Expose only ordinary ToolRequest dispatch to built-ins."""

    __slots__ = ("__dispatcher",)

    def __init__(self, dispatcher: MockToolDispatcher):
        self.__dispatcher = dispatcher

    def invoke(self, request: ToolRequest, run_id: str) -> ToolResult:
        return self.__dispatcher.invoke(request, run_id)


class SyntheticGrant:
    """Process-local fixture. Never changes access rights."""

    version = "1"

    def __init__(self, sink):
        self._sink = sink
        self.effects = []

    def apply(self, action):
        if self._sink is not None and self._sink(action) is False:
            raise RuntimeError("SINK_UNCERTAIN")
        self.effects.append(action)


class MockToolDispatcher:
    """
    Mock tool dispatcher for F0.

    Provides authorized mock tool invocations. Only supports
    explicitly registered tools.

    F0-002: Reserves budget BEFORE tool execution.
    F0-003: Requires mandatory run authorization.

    Security invariants:
    - Run authorization required (not optional)
    - Budget reserved BEFORE any tool execution
    - Policy check through run registry
    - Only registered tools available
    - No arbitrary code execution
    - Operation recorded even on tool failure
    """

    def __init__(
        self,
        policy: Policy,
        audit_log: AuditLog | None = None,
        run_registry: ActiveRunRegistry | None = None,
        action_sink=None,
    ):
        """
        Initialize the mock tool dispatcher.

        Args:
            policy: Policy engine for authorization.
            audit_log: Audit log for recording events.
            run_registry: Active run registry for authorization.
        """
        self._grant_adapter = SyntheticGrant(action_sink)
        self.action_invocations = 0
        self.action_gate = None
        self._policy = policy
        self._audit_log = audit_log
        self._run_registry = run_registry
        self._tools: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        # F0-002: Track invocation count (for testing)
        self._tool_invocation_count = 0

        # Register built-in mock tools
        self._register_builtin_tools()

    def _register_builtin_tools(self) -> None:
        """Register built-in mock tools for F0."""
        self._tools["tool:char_count"] = self._tool_char_count

    def set_run_registry(self, run_registry: ActiveRunRegistry) -> None:
        """
        Set the run registry (for bootstrap wiring).

        Args:
            run_registry: The active run registry.
        """
        self._run_registry = run_registry

    @property
    def tool_invocation_count(self) -> int:
        """Return total tool invocations (for testing F0-002)."""
        return self._tool_invocation_count

    def _tool_char_count(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """
        Character count tool.

        Args:
            arguments: {"text": str}

        Returns:
            {"char_count": int, "word_count": int}
        """
        text = arguments.get("text", "")
        if not isinstance(text, str):
            raise ValueError("INVALID_INPUT")

        return {
            "char_count": len(text),
            "word_count": len(text.split()) if text.strip() else 0,
        }

    def invoke(
        self,
        request: ToolRequest,
        run_id: str,
    ) -> ToolResult:
        """
        Invoke a tool with authorization check.

        F0-002: Reserves budget BEFORE tool execution.
        F0-003: Requires mandatory run authorization.

        Args:
            request: The tool request.
            run_id: The run identifier (must be registered in run_registry).

        Returns:
            ToolResult with invocation outcome.
        """
        start_time = time.monotonic()
        budget_reserved = False

        # F0-003: Mandatory run authorization
        if self._run_registry is None:
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    run_id,
                    request.capability_id,
                    "CONFIGURATION_ERROR",
                    self._policy.version,
                )
            return ToolResult.failure(
                request.request_id,
                request.capability_id,
                error_code="CONFIGURATION_ERROR",
                error_message="CONFIGURATION_ERROR",
            )

        if request.capability_id == CAP:
            self._run_registry.record_denied_operation(run_id, "HOST_EXECUTION_REQUIRED")
            if self.action_gate:
                repo = self.action_gate.repo
                with repo._transaction():
                    repo._append(None, "APPROVAL_BINDING_DENIED")
            return ToolResult.denied(request.request_id, CAP, "HOST_EXECUTION_REQUIRED")

        # F0-002/F0-003: Authorize and RESERVE budget through run registry
        try:
            active_run = self._run_registry.authorize_tool_operation(run_id, request.capability_id)
            budget_reserved = True
        except RunAuthorizationError as e:
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    run_id,
                    request.capability_id,
                    e.reason_code,
                    self._policy.version,
                )
            return ToolResult.denied(
                request.request_id,
                request.capability_id,
                e.reason_code,
            )
        except Exception:
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    run_id,
                    request.capability_id,
                    "RUN_AUTHORIZATION_FAILED",
                    self._policy.version,
                )
            return ToolResult.denied(
                request.request_id,
                request.capability_id,
                "RUN_AUTHORIZATION_FAILED",
            )

        # F0-003: Verify policy version matches (same check as model gateway)
        if active_run.policy_version != self._policy.version:
            # Budget was reserved, record operation even though it failed
            self._run_registry.record_tool_operation(run_id)
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    run_id,
                    request.capability_id,
                    "POLICY_VERSION_MISMATCH",
                    self._policy.version,
                )
            return ToolResult.denied(
                request.request_id,
                request.capability_id,
                "POLICY_VERSION_MISMATCH",
            )

        try:
            if (
                active_run.trust_level != TrustLevel.BUILTIN
                or self._policy.decide_tool(active_run.agent_id, request.capability_id)
                != Decision.ALLOW
            ):
                self._run_registry.record_denied_operation(run_id, "CAPABILITY_NOT_GRANTED")
                if self._audit_log:
                    self._audit_log.log_tool_denied(
                        run_id,
                        request.capability_id,
                        "CAPABILITY_NOT_GRANTED",
                        self._policy.version,
                    )
                return ToolResult.denied(
                    request.request_id,
                    request.capability_id,
                    "CAPABILITY_NOT_GRANTED",
                )
            # 2. Check if tool exists
            tool_func = self._tools.get(request.capability_id)
            if tool_func is None:
                if self._audit_log:
                    self._audit_log.log_tool_denied(
                        run_id,
                        request.capability_id,
                        "TOOL_NOT_FOUND",
                        self._policy.version,
                    )
                return ToolResult.not_found(request.request_id, request.capability_id)

            # 3. Execute tool
            self._tool_invocation_count += 1
            result_data = tool_func(request.arguments)
            duration_ms = int((time.monotonic() - start_time) * 1000)

            if self._audit_log:
                self._audit_log.log_tool_invoked(
                    run_id,
                    request.capability_id,
                    duration_ms,
                    self._policy.version,
                )

            return ToolResult.success(
                request.request_id,
                request.capability_id,
                result_data,
                duration_ms,
            )

        except Exception:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            # F0-005: Safe error message, not raw exception
            return ToolResult.failure(
                request.request_id,
                request.capability_id,
                error_code="TOOL_ERROR",
                error_message="TOOL_ERROR",
                duration_ms=duration_ms,
            )

        finally:
            # F0-002: Always record operation if budget was reserved
            if budget_reserved:
                self._run_registry.record_tool_operation(run_id)

    def dispatch_approved(self, run_id, intent):
        """Accept only host-bound execution with a committed, unused attempt link."""
        gate = self.action_gate
        if not gate:
            raise ValueError("ACTION_DENIED")
        self._run_registry.authorize_tool_operation(run_id, CAP)
        try:
            p = gate.start(intent, run_id)
            if p is None:
                raise ValueError("ACTION_DENIED")
            if not gate.checkpoint(intent, run_id) or not gate.valid_run(run_id):
                gate.receipt(run_id, "ACTION_FAILED")
                raise ValueError("ACTION_DENIED")
            self.action_invocations += 1
            try:
                gate.apply(p.action)
            except Exception:
                gate.receipt(run_id, "ACTION_UNCERTAIN")
                raise ValueError("ACTION_UNCERTAIN") from None
            gate.receipt(run_id, "ACTION_COMPLETED")
            return AgentResult.success(run_id, AGENT, {"effect": "COMPLETED"}, step_count=1)
        finally:
            self._run_registry.record_tool_operation(run_id)

    def is_tool_available(self, capability_id: str) -> bool:
        """Check if a tool is available."""
        return capability_id in self._tools

    @property
    def available_tools(self) -> list[str]:
        """List available tool capability IDs."""
        return list(self._tools.keys())
