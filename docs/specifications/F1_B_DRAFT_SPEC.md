# F1-B privacy gateway draft specification

**Status** Draft for independent review. F1-B implementation requires architecture clearance.

## Scope and boundary

Use a separately packaged SandiRaksa headless library through a SandiYudha privacy adapter. Start with synthetic, bounded plain text and irreversible redaction. SandiYudha owns mission authorization, original classification and destination policy. The privacy adapter owns detector configuration and evidence. A protected payload is eligible to be considered for routing only after required detection, sanitization and residual verification succeed. Provider routing, organizational data, file processing, desktop integration, and production key storage are outside this draft.

## Proposed SDK interface

```python
class TextPrivacySession(Protocol):
    def protect(self, text: str, *, policy: TextPolicy) -> ProtectionResult: ...
    def close(self) -> None: ...
```

`TextPolicy` is host-issued and fixes the recognizer set, locale, thresholds, input/output byte limits, and deadline. Initialization requires the declared recognizers and local artifacts to load. The result is either approved protected text with safe evidence or a blocked result with a stable code and no text. Evidence records policy/version, detector completion, counts by approved category, and the residual verdict. Exact original text, detector exceptions, token mappings and raw matches remain private.

For a later reversible profile, require an explicit host-authorized `restore(protected_text, *, mapping_handle, authorization)` operation. The opaque mapping handle should be bound to project, session and purpose, with expiry and revocation. Store originals through an injected vault interface. Validate every token's provenance and scope, resolve the complete set atomically, and release plaintext only to an authorized local recipient. A missing, foreign, altered, expired or unresolvable token blocks the entire release. Irreversible mode creates no mapping.

## Required behavior

1. Reject oversized input and unsupported policy before running a detector.
2. Validate exact span boundaries, normalize overlap deterministically, and require successful completion of every configured detector.
3. Redact approved spans. Run residual detection and verify removal of known original values. Any residual match or incomplete rescan blocks routing.
4. Propagate deadline, cancellation, missing model and infrastructure failures as safe blocked outcomes. Deny before any outbound adapter call if no valid privacy evidence exists.
5. Return authorized result data on its separate channel. Project diagnostics and audit from trusted values and stable codes only.

## Acceptance criteria

- Build the independent SDK wheel and run an import and synthetic end-to-end test without PySide6 or the document extras on Python 3.12 and 3.13.
- Install the declared NLP model from a vetted artifact and verify detection without network access. Exercise the supported profiles and locales with synthetic fixtures.
- Exercise actual missing dependencies, recognizer failure, malformed spans, overlapping findings, residual leakage, cancellation and timeout. Each blocked case must produce zero model network calls.
- Verify short and long secret canaries across exceptions, stdout, stderr, logs and audit. Exercise authorized output separately.
- If reversible handling advances to review, verify binding, tampering, expiry, partial failure, key unavailability and restoration authorization with real synthetic mapping operations.
- Review the pinned dependency and model licenses, build artifacts, supported-platform matrix, and the SDK's release and vulnerability update process.

The [feasibility assessment](../research/SANDIRAKSA_SDK_FEASIBILITY.md) records what exists in the desktop source and what remains to be supplied by the SDK.
