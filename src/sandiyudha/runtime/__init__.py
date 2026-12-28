"""
SandiYudha Runtime Package.

Agent Runtime & Orchestration pillar implementing agent registration
and bounded execution.

F0-001: MissionService is the single execution entry point.
F0-002/F0-003: ActiveRunRegistry provides shared budget and authorization.
"""

from sandiyudha.runtime.mission_service import (
    MissionAdmissionError,
    MissionDenied,
    MissionOutcome,
    MissionService,
)
from sandiyudha.runtime.registry import AgentNotFound, AgentRegistry, RegistrationDenied
from sandiyudha.runtime.run_registry import (
    ActiveRun,
    ActiveRunRegistry,
    RunAuthorizationError,
    RunNotActive,
    RunNotFound,
    RunState,
)

__all__ = [
    "ActiveRun",
    "ActiveRunRegistry",
    "AgentNotFound",
    "AgentRegistry",
    "MissionAdmissionError",
    "MissionDenied",
    "MissionOutcome",
    "MissionService",
    "RegistrationDenied",
    "RunAuthorizationError",
    "RunNotActive",
    "RunNotFound",
    "RunState",
]
