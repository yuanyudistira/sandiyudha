# F2-A — Durable Runtime and Recovery

Implemented for independent review on feat/f2a-durable-runtime. The seven pillars and F1-B2 synthetic boundary remain in force. The host can persist mission status, security events and delivery receipts, interrupt abandoned attempts on restart and reject repeated operations. Existing lightweight execution remains available.

- [Developer specification](../specifications/F2_A_DEVELOPER_SPEC.md)
- [Architecture decision](../adr/0011-durable-state-and-recovery.md)
- [Acceptance matrix](F2_A_ACCEPTANCE.md)
- [Implementation verification](../reviews/F2_A_VERIFICATION.md)

No scheduler, retry, approvals, persistent privacy scope, credential broker, external inference or production data. Architecture acceptance and merge are separate decisions.
