# F2-B — Durable execution scheduler and mission coordination

[Independent review accepted all 18 gates for restricted synthetic execution](../architecture/F2_B_ACCEPTANCE.md). Scheduling is opt-in and foreground only. The laptop must be running, awake and owned by the active host process. No OS startup task or service is installed.

- [ADR 0012](../adr/0012-foreground-scheduler.md)
- [Developer specification and CLI](../specifications/F2_B_DEVELOPER_SPEC.md)
- [Clock model and missed policies](../specifications/F2_B_TIME.md)
- [State diagram and recovery](../specifications/F2_B_RECOVERY.md)
- [Threat model](../architecture/F2_B_THREAT_MODEL.md)
- [Acceptance matrix](F2_B_ACCEPTANCE.md)
- [Verification report](../reviews/F2_B_VERIFICATION.md)

The F2-A ownership and F1-B2 privacy restrictions remain mandatory. No generic retry, new execution engine, external inference, credential broker, organizational workload or later package is authorized.
