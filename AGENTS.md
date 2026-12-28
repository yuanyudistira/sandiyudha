# SandiYudha Agent Development Guide

This document describes the agent trust model, capability system, and development guidelines for SandiYudha.

## Trust Model

### Trust Levels

SandiYudha assigns trust levels to agents:

| Level | Description | F0 Status |
|-------|-------------|-----------|
| `BUILTIN` | Trusted agents shipped with SandiYudha | ✅ Allowed |
| `TRUSTED` | Verified external agents | ⏳ Future |
| `UNTRUSTED` | Unknown or unverified agents | ❌ Blocked |

**Security Invariant:** Trust level is assigned by the host, not declared by the agent. An agent claiming `BUILTIN` trust does not receive it automatically.

### F0 Restrictions

During the F0 milestone:
- Only `BUILTIN` agents are allowed
- No automatic plugin loading
- No untrusted code execution
- All agents must be explicitly registered

## Capability System

### Capability Declaration

Agents declare capabilities they can use in their manifest:

```python
from sandiyudha.contracts.agent import AgentManifest, Capability, TrustLevel

MANIFEST = AgentManifest(
    id="my.agent",
    version="1.0.0",
    name="My Agent",
    capabilities=[
        Capability(
            id="tool:my_tool",
            name="My Tool",
            description="Does something useful",
            risk_level="LOW",
        ),
    ],
    trust_level=TrustLevel.BUILTIN,
    requested_permissions=[],
)
```

### Granted vs Requested

**Important:** Declared capabilities are requests, not grants.

- Agents declare what capabilities they can use
- The host (via policy) decides what to grant
- Granted capabilities appear in `RunContext.granted_capabilities`
- Agents must check `context.has_capability(id)` before using

```python
def execute(self, context: RunContext, input_data: dict) -> AgentResult:
    if context.has_capability("tool:my_tool"):
        # Safe to call the tool
        result = self._tool_dispatcher.invoke(request, context.granted_capabilities)
    else:
        # Capability not granted - handle gracefully
        pass
```

## Agent Protocol

All agents must implement the `AgentProtocol`:

```python
from typing import Any
from sandiyudha.contracts.agent import AgentManifest, AgentResult, AgentProtocol
from sandiyudha.contracts.mission import RunContext


class MyAgent:
    @property
    def manifest(self) -> AgentManifest:
        """Return the agent's manifest."""
        return MY_MANIFEST

    def execute(self, context: RunContext, input_data: dict[str, Any]) -> AgentResult:
        """Execute the agent."""
        # Implementation here
        return AgentResult.success(
            run_id=context.run_id,
            agent_id=self.manifest.id,
            output={"result": "done"},
        )
```

## Security Requirements

### MUST

- Use only granted capabilities
- Accept input validation from host
- Return structured results without secrets
- Respect execution limits (steps, timeout)
- Handle errors gracefully without exposing internals

### MUST NOT

- Grant themselves permissions
- Access capabilities not in `granted_capabilities`
- Make direct network calls
- Execute arbitrary shell commands
- Load untrusted plugins
- Log raw payloads or secrets
- Bypass the model gateway
- Bypass the tool dispatcher

## Execution Context

The `RunContext` provides everything an agent needs:

```python
context.run_id  # Unique run identifier
context.mission_id  # Parent mission
context.agent_id  # This agent's ID
context.principal  # Who initiated (host-assigned)
context.granted_capabilities  # Set of granted capability IDs
context.policy_version  # Policy version for audit
context.limits  # Execution limits
```

## Demo Agent Reference

See `src/sandiyudha/agents/demo/` for a working example:

- `manifest.py` — Agent manifest declaration
- `agent.py` — Agent implementation

The demo agent:
1. Takes synthetic input text
2. Calls the mock model
3. Optionally calls `char_count` tool
4. Returns structured result

## Testing Agents

Test your agent with:

```python
def test_my_agent_success():
    app = compose()
    
    mission = Mission(goal="Test my agent")
    context = app.runner.create_context(
        mission=mission,
        agent_id="my.agent",
    )
    
    agent = app.registry.get("my.agent")
    result = agent.execute(context, {"input": "test"})
    
    assert result.status == AgentStatus.SUCCEEDED
```

## Future Work

- F1: Model integration for real inference
- F2: Durable state and credential management
- F3+: Vertical slices with specific agent types
