"""
Tool gateway contracts for SandiYudha.

Defines tool request/result structures and the ToolGateway protocol.
All tool invocations must be authorized by policy.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, Field


class ToolStatus(StrEnum):
    """
    Tool invocation status.

    Tracks the outcome of a tool invocation.
    """

    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    DENIED = "DENIED"
    TIMEOUT = "TIMEOUT"
    NOT_FOUND = "NOT_FOUND"


class ToolRequest(BaseModel, frozen=True):
    """
    Request to invoke a tool.

    Contains the capability ID, arguments, and request metadata.
    Permission is checked separately by policy.

    Attributes:
        capability_id: ID of the capability/tool to invoke (e.g., "tool:char_count").
        arguments: Validated arguments for the tool.
        request_id: Unique request identifier.
        run_id: Run context identifier.
    """

    capability_id: str = Field(..., min_length=1, description="Capability/tool ID")
    arguments: dict[str, Any] = Field(default_factory=dict, description="Tool arguments")
    request_id: str = Field(default_factory=lambda: uuid4().hex[:12], description="Request ID")
    run_id: str = Field(default="", description="Run context ID")


class ToolResult(BaseModel, frozen=True):
    """
    Result of a tool invocation.

    Contains the outcome, result data, and any error information.
    Results never contain raw secrets.

    Attributes:
        request_id: Original request identifier.
        capability_id: Tool that was invoked.
        status: Invocation status.
        result: Result data (tool-specific, no secrets).
        error_code: Machine-readable error code if failed.
        error_message: Human-readable error message (no secrets).
        duration_ms: Execution duration in milliseconds.
    """

    request_id: str = Field(..., description="Request identifier")
    capability_id: str = Field(..., description="Capability/tool ID")
    status: ToolStatus = Field(..., description="Invocation status")
    result: dict[str, Any] = Field(default_factory=dict, description="Result data")
    error_code: str | None = Field(default=None, description="Error code if failed")
    error_message: str | None = Field(default=None, description="Error message")
    duration_ms: int = Field(default=0, ge=0, description="Duration in milliseconds")

    @classmethod
    def success(
        cls,
        request_id: str,
        capability_id: str,
        result: dict[str, Any],
        duration_ms: int = 0,
    ) -> ToolResult:
        """Create a successful result."""
        return cls(
            request_id=request_id,
            capability_id=capability_id,
            status=ToolStatus.SUCCESS,
            result=result,
            duration_ms=duration_ms,
        )

    @classmethod
    def denied(cls, request_id: str, capability_id: str, reason: str) -> ToolResult:
        """Create a denied result."""
        return cls(
            request_id=request_id,
            capability_id=capability_id,
            status=ToolStatus.DENIED,
            error_code=reason,  # Use reason as error_code for consistency
            error_message=reason,
        )

    @classmethod
    def not_found(cls, request_id: str, capability_id: str) -> ToolResult:
        """Create a not found result."""
        return cls(
            request_id=request_id,
            capability_id=capability_id,
            status=ToolStatus.NOT_FOUND,
            error_code="NOT_FOUND",
            error_message=f"Tool not found: {capability_id}",
        )

    @classmethod
    def failure(
        cls,
        request_id: str,
        capability_id: str,
        error_code: str,
        error_message: str,
        duration_ms: int = 0,
    ) -> ToolResult:
        """Create a failed result."""
        return cls(
            request_id=request_id,
            capability_id=capability_id,
            status=ToolStatus.FAILED,
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
        )


class ToolGateway(Protocol):
    """
    Protocol for tool gateway implementations.

    The gateway enforces policy authorization for all tool invocations.
    No tool execution should bypass authorization.
    """

    def invoke(self, request: ToolRequest, granted_capabilities: frozenset[str]) -> ToolResult:
        """
        Invoke a tool with authorization check.

        Args:
            request: The tool request.
            granted_capabilities: Set of capabilities granted to the caller.

        Returns:
            ToolResult with invocation outcome.
        """
        ...

    def is_tool_available(self, capability_id: str) -> bool:
        """Check if a tool is available."""
        ...

    @property
    def available_tools(self) -> list[str]:
        """List available tool capability IDs."""
        ...
