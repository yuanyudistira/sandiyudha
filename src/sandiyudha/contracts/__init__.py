"""
SandiYudha Contracts Package.

Typed Pydantic contracts and Python Protocols defining system boundaries.
All contracts are immutable where appropriate with explicit validation.
"""

from sandiyudha.contracts.agent import (
    AgentManifest,
    AgentProtocol,
    AgentResult,
    AgentStatus,
    Capability,
    TrustLevel,
)
from sandiyudha.contracts.events import AuditEvent, EventType
from sandiyudha.contracts.mission import (
    ExecutionLimits,
    InteractionChannel,
    Mission,
    MissionStatus,
    Principal,
    RunContext,
    Task,
    TaskType,
)
from sandiyudha.contracts.model import (
    Message,
    MessageRole,
    ModelGateway,
    ModelRequest,
    ModelResponse,
    ModelUsage,
)
from sandiyudha.contracts.privacy import (
    Classification,
    PrivacyDecision,
    PrivacyGate,
)
from sandiyudha.contracts.tool import (
    ToolGateway,
    ToolRequest,
    ToolResult,
    ToolStatus,
)

__all__ = [
    "AgentManifest",
    "AgentProtocol",
    "AgentResult",
    "AgentStatus",
    "AuditEvent",
    "Capability",
    # Privacy
    "Classification",
    # Events
    "EventType",
    "ExecutionLimits",
    "InteractionChannel",
    "Message",
    # Model
    "MessageRole",
    "Mission",
    # Mission
    "MissionStatus",
    "ModelGateway",
    "ModelRequest",
    "ModelResponse",
    "ModelUsage",
    "Principal",
    "PrivacyDecision",
    "PrivacyGate",
    "RunContext",
    "Task",
    "TaskType",
    "ToolGateway",
    # Tool
    "ToolRequest",
    "ToolResult",
    "ToolStatus",
    # Agent
    "TrustLevel",
]
