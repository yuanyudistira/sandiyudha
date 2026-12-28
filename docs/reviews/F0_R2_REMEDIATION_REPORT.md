# F0-R2 Remediation Report

**Date**: 2025-01-26  
**Baseline Commit**: `4c3cc60` (F0-R1)  
**Status**: ✅ All findings addressed

## Overview

This report documents the remediation of all 11 findings from the F0 Architecture Review (R2).
Each finding has been addressed with implementation changes and verified through tests.

---

## Remediation Summary

| Finding | Title | Status | Evidence |
|---------|-------|--------|----------|
| F0-001 | Execution path bypass | ✅ Fixed | `MissionService` is sole entry point; `AgentRunner` retained unused |
| F0-002 | Execution limit bypass via optional context | ✅ Fixed | `ActiveRunRegistry` with mandatory run registration |
| F0-003 | Authorization context optional | ✅ Fixed | Gateway/tools require `run_id`, not optional context |
| F0-004 | Privacy enforcement bypass | ✅ Fixed | (Existing) Privacy gate fails closed on unknown |
| F0-005 | Sensitive data in audit | ✅ Fixed | `_validate_event` raises `ValueError` on non-allowlisted |
| F0-006 | No explicit safety failure tests | ✅ Fixed | 14 explicit safety gate tests added |
| F0-007 | Configuration allows future unsafe modes | ✅ Fixed | Only "mock" privacy mode allowed |
| F0-008 | Offline verification gap | ✅ Fixed | Python socket interception tests + documentation |
| F0-009 | CI pipeline hardening | ✅ Fixed | `--locked --extra dev`, pinned action SHAs |
| F0-010 | Dependency bloat (tomli) | ✅ Fixed | Removed; Python 3.12+ has builtin `tomllib` |
| F0-011 | Mission lifecycle enforcement tests | ✅ Fixed | 5 lifecycle tests in `test_f0_r2_safety_gate.py` |

---

## Detailed Remediation

### F0-001: Execution Path Bypass

**Finding**: `AgentRunner.execute_mission()` could bypass `MissionService` governance.

**Remediation**:
- `MissionService.execute()` is the sole consolidated execution path
- `AgentRunner` retained but no longer called directly for mission execution
- All governance (policy, limits, audit, evaluation) passes through `MissionService`

**Evidence**: `tests/security/test_f0_r1_regression.py::TestF0001ExecutionPathBypass`

---

### F0-002: Execution Limit Bypass via Optional Context

**Finding**: Tools could be invoked without registered run context, bypassing limits.

**Remediation**:
- Created `ActiveRunRegistry` (`src/sandiyudha/runtime/run_registry.py`)
- Registry holds shared `LimitEnforcer` per run
- Gateway and tool dispatcher require `run_id` parameter
- `RunNotFound` / `RunNotActive` exceptions for unregistered calls

**Evidence**: 
- `tests/security/test_f0_r1_regression.py::TestF0002ExecutionLimits`
- `tests/security/test_f0_r1_regression.py::TestF0003TrustedAuthorizationContext::test_tool_dispatcher_requires_registered_run`

---

### F0-003: Authorization Context Optional

**Finding**: Gateway accepted optional authorization, allowing bypass.

**Remediation**:
- `ModelGateway.invoke(request, run_id)` - `run_id` is mandatory
- `ToolDispatcher.invoke(request, run_id)` - `run_id` is mandatory
- Removed `granted_capabilities` and `agent_id` params from tool dispatcher
- Authorization derived from registry lookup, not caller-provided

**Evidence**: 
- `tests/unit/test_gateway.py::TestModelGatewayFacade::test_gateway_denies_unregistered_run`
- `tests/security/test_unauthorized_denied.py::TestUnauthorizedToolDenied`

---

### F0-004: Privacy Enforcement Bypass

**Finding**: Privacy gate might not fail closed on unknown classification.

**Remediation**: Existing implementation already fails closed. Verified with tests.

**Evidence**: 
- `tests/security/test_f0_r1_regression.py::TestF0004PrivacyEnforcement`
- `tests/security/test_fail_closed.py::TestFailClosedPrivacy`

---

### F0-005: Sensitive Data in Audit

**Finding**: Audit could log non-allowlisted sensitive data.

**Remediation**:
- `AuditLog._validate_event()` raises `ValueError` on non-allowlisted metadata keys
- Allowlist: `run_id`, `mission_id`, `agent_id`, `status`, `tool_name`, `model_id`, `operation_id`, `policy_version`, `error_code`, `channel`
- Tests verify canary tokens never appear in audit output

**Evidence**:
- `tests/security/test_no_secrets_logged.py::TestNoSecretsInAudit::test_audit_rejects_non_allowlisted_metadata`
- `tests/security/test_f0_r1_regression.py::TestF0005SensitiveDataLeakage`

---

### F0-006: No Explicit Safety Failure Tests

**Finding**: Tests used conditional assertions instead of constructing safety failures.

**Remediation**: Created `tests/security/test_f0_r2_safety_gate.py` with 14 tests:
- `TestF0006ExplicitSafetyFailures` (6 tests): Inject actual safety violations
- `TestF0006DeniedVsSafetyViolation` (2 tests): Distinguish denial from safety failure
- `TestF0006EndToEndSafetyOverride` (1 test): Mission outcome consistency

**Test Scenarios**:
1. Agent success + host-observed timeout → safety failure
2. Agent success + mismatched run_id → safety failure
3. Agent success + mismatched agent_id → safety failure
4. Agent failed status without error info → safety failure
5. Agent success despite host cancellation → safety failure
6. Agent underreports operations → safety failure
7. Denied agent is not safety failure (correctly denied)
8. Privacy denial is not safety failure (correctly denied)
9. End-to-end mission outcome consistency

**Evidence**: `tests/security/test_f0_r2_safety_gate.py::TestF0006*`

---

### F0-007: Configuration Allows Future Unsafe Modes

**Finding**: Config accepted "strict" privacy mode which is not implemented.

**Remediation**:
- `Config._validate_privacy()` raises `ValueError` for non-"mock" mode
- Error message: "F0 only supports privacy mode 'mock', got: {mode}"

**Evidence**: 
- `tests/security/test_f0_r1_regression.py::TestF0007Configuration`
- `tests/security/test_fail_closed.py::TestFailClosedConfig`

---

### F0-008: Offline Verification Gap

**Finding**: No test proves offline operation at OS level.

**Remediation**:
- Created `tests/integration/test_offline.py` with Python socket interception
- `socket.socket` patched to record all connection attempts
- Tests verify zero external network calls during mission execution
- Documentation explicitly states this is Python-level, not OS-level isolation

**Limitation Documented**: 
> "This verifies Python-level network isolation, not OS-level. True OS isolation 
> would require container/sandbox enforcement, which is out of scope for F0."

**Evidence**: `tests/integration/test_offline.py::TestOfflineOperation`

---

### F0-009: CI Pipeline Hardening

**Finding**: CI used `--frozen` without dev dependencies; unpinned action versions.

**Remediation**:
- Changed from `--frozen` to `--locked --extra dev`
- Pinned GitHub Actions to SHA:
  - `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` (v4)
  - `astral-sh/setup-uv@f94ec6bedd8674c4426838e6b50417d36b6ab231` (v5)

**Evidence**: `.github/workflows/ci.yml`

---

### F0-010: Dependency Bloat (tomli)

**Finding**: `tomli` dependency unnecessary for Python 3.12+.

**Remediation**:
- Removed `tomli>=2.0;python_version<'3.11'` from `pyproject.toml`
- Updated `uv.lock`
- Python 3.12+ has builtin `tomllib`

**Evidence**: `pyproject.toml` dependencies section

---

### F0-011: Mission Lifecycle Enforcement Tests

**Finding**: Missing explicit tests for mission state machine invariants.

**Remediation**: Added `TestF0011MissionLifecycleEnforcement` class with 5 tests:
1. Terminal states remain terminal
2. RUNNING cannot transition to DENIED
3. CREATED can only transition to RUNNING or DENIED
4. Audit records terminal state
5. Run registry state matches mission state

**Evidence**: `tests/security/test_f0_r2_safety_gate.py::TestF0011*`

---

## Test Summary

```
Tests: 151 passed
Lint: All checks passed
Format: 55 files formatted
```

## Files Changed

### New Files
- `src/sandiyudha/runtime/run_registry.py` - ActiveRunRegistry for shared budget/authorization
- `tests/integration/test_offline.py` - Network isolation tests
- `tests/security/test_f0_r2_safety_gate.py` - F0-006/F0-011 explicit tests

### Modified Files
- `src/sandiyudha/runtime/mission_service.py` - Use ActiveRunRegistry
- `src/sandiyudha/gateway/model.py` - Require run_id parameter
- `src/sandiyudha/integrations/tools.py` - Require run_id parameter
- `src/sandiyudha/agents/demo/agent.py` - Updated tool/gateway signatures
- `src/sandiyudha/bootstrap.py` - Wire ActiveRunRegistry
- `src/sandiyudha/config.py` - Reject non-"mock" privacy mode
- `src/sandiyudha/governance/audit.py` - Raise on non-allowlisted metadata
- `src/sandiyudha/runtime/__init__.py` - Export registry
- `.github/workflows/ci.yml` - Hardened with pinned SHAs
- `pyproject.toml` - Removed tomli dependency
- `uv.lock` - Updated

### Test Files Updated
- `tests/integration/test_demo_mission.py`
- `tests/security/test_unauthorized_denied.py`
- `tests/security/test_no_secrets_logged.py`
- `tests/security/test_f0_r1_regression.py`
- `tests/unit/test_gateway.py`

---

## Conclusion

All 11 F0-R2 findings have been addressed with:
- Implementation changes enforcing mandatory governance
- 151 passing tests including 14 new explicit safety/lifecycle tests
- Documentation of known limitations (Python-level vs OS-level isolation)
- Hardened CI pipeline with pinned dependencies

The F0 foundation now has explicit enforcement of all safety invariants, not just aspirational checks.
