# ADR-0002: Model and Tool Gateways

## Status

Accepted

## Context

Agents need access to:
1. Language models for inference
2. Tools for actions (file operations, network calls, etc.)

This access must be:
- Policy-controlled (authorization checks)
- Privacy-aware (data classification)
- Auditable (logging without payloads)
- Bounded (limits on usage)

We considered:
- **Direct access:** Agents call models/tools directly
- **Central gateway:** All access through policy-aware facades
- **Capability tokens:** Pre-authorized tokens for access

## Decision

We will implement **policy-aware gateway facades** for all model and tool access:

### Model Gateway

```python
class ModelGatewayFacade:
    def generate(self, request: ModelRequest, run_id: str) -> ModelResponse:
        # 1. Check policy allows model alias
        self._policy.check_model(request.model_alias)
        
        # 2. Check privacy allows data flow
        self._privacy_gate.check(classification, purpose, destination)
        
        # 3. Route to appropriate adapter
        return self._adapter.generate(request)
```

### Tool Gateway

```python
class MockToolDispatcher:
    def invoke(self, request: ToolRequest, granted_capabilities: frozenset[str]) -> ToolResult:
        # 1. Check capability is granted
        if request.capability_id not in granted_capabilities:
            return ToolResult.denied(...)
        
        # 2. Execute tool
        return tool_func(request.arguments)
```

**Key design points:**

- Agents cannot bypass gateways
- Policy check before every operation
- Privacy check for model data flow
- Granted capabilities passed explicitly
- Audit events for all operations

## Consequences

### Positive

- **Single enforcement point:** All checks in one place
- **Consistent authorization:** Same rules everywhere
- **Auditability:** Complete log of all access
- **Testability:** Easy to mock gateways
- **Provider independence:** Adapters hide implementation

### Negative

- **Indirection overhead:** Extra layer for every call
- **Tight coupling to gateway:** Agents depend on gateway interface
- **Potential bottleneck:** All requests through one path

### Mitigations

- Gateway overhead is minimal (in-process)
- Clear interface enables adapter swapping
- F0 mock adapters prove the pattern

## Implementation Notes

### F0 (Mock Mode)

- `MockModelAdapter`: Deterministic fake responses, no network
- `MockPrivacyGate`: Allows mock, denies external
- `MockToolDispatcher`: Only char_count tool

### F1+ (Real Mode)

- `LiteLLMAdapter`: Routes to LiteLLM Proxy
- `SandiRaksaPrivacyGate`: Real detection/transformation
- `MCPToolDispatcher`: MCP server integration

## Related

- ADR-0001: Local-First Modular Monolith
- ADR-0003: Privacy Architecture and SandiRaksa
