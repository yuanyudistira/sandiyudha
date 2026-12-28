"""
Mock tool dispatcher for SandiYudha.

Authorized tool invocation with policy enforcement.
F0 supports only the char_count mock tool.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from sandiyudha.contracts.tool import ToolRequest, ToolResult

if TYPE_CHECKING:
    from collections.abc import Callable

    from sandiyudha.governance.audit import AuditLog
    from sandiyudha.governance.policy import Policy


class MockToolDispatcher:
    """
    Mock tool dispatcher for F0.

    Provides authorized mock tool invocations. Only supports
    explicitly registered tools.

    Security invariants:
    - Policy check before dispatch
    - Only registered tools available
    - No arbitrary code execution
    """

    def __init__(
        self,
        policy: Policy,
        audit_log: AuditLog | None = None,
    ):
        """
        Initialize the mock tool dispatcher.

        Args:
            policy: Policy engine for authorization.
            audit_log: Audit log for recording events.
        """
        self._policy = policy
        self._audit_log = audit_log
        self._tools: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}

        # Register built-in mock tools
        self._register_builtin_tools()

    def _register_builtin_tools(self) -> None:
        """Register built-in mock tools for F0."""
        self._tools["tool:char_count"] = self._tool_char_count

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
            raise ValueError("text must be a string")

        return {
            "char_count": len(text),
            "word_count": len(text.split()) if text.strip() else 0,
        }

    def invoke(
        self,
        request: ToolRequest,
        granted_capabilities: frozenset[str],
    ) -> ToolResult:
        """
        Invoke a tool with authorization check.

        Args:
            request: The tool request.
            granted_capabilities: Set of capabilities granted to the caller.

        Returns:
            ToolResult with invocation outcome.
        """
        start_time = time.monotonic()

        # 1. Check if capability is granted
        if request.capability_id not in granted_capabilities:
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    request.run_id,
                    request.capability_id,
                    "Capability not granted",
                    self._policy.version,
                )
            return ToolResult.denied(
                request.request_id,
                request.capability_id,
                "Capability not granted to caller",
            )

        # 2. Check if tool exists
        tool_func = self._tools.get(request.capability_id)
        if tool_func is None:
            if self._audit_log:
                self._audit_log.log_tool_denied(
                    request.run_id,
                    request.capability_id,
                    "Tool not found",
                    self._policy.version,
                )
            return ToolResult.not_found(request.request_id, request.capability_id)

        # 3. Execute tool
        try:
            result_data = tool_func(request.arguments)
            duration_ms = int((time.monotonic() - start_time) * 1000)

            if self._audit_log:
                self._audit_log.log_tool_invoked(
                    request.run_id,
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

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            return ToolResult.failure(
                request.request_id,
                request.capability_id,
                error_code="TOOL_ERROR",
                error_message=f"Tool execution failed: {type(e).__name__}",
                duration_ms=duration_ms,
            )

    def is_tool_available(self, capability_id: str) -> bool:
        """Check if a tool is available."""
        return capability_id in self._tools

    @property
    def available_tools(self) -> list[str]:
        """List available tool capability IDs."""
        return list(self._tools.keys())
