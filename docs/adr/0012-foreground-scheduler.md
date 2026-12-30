# ADR 0012 — Foreground scheduling under the existing runtime owner

[Accepted for restricted synthetic execution](../architecture/F2_B_ACCEPTANCE.md).

A due instant must survive restart without turning stored intent into permission. Put a synchronous foreground scheduler in Agent Runtime and its append-only journal in Knowledge and State. Share Application, MissionService and the existing SQLite owner. There is one scheduler worker and no background daemon. The scheduler has no model, tool, agent execution or restoration interface.

Give each occurrence a durable key before reservation. Bind admission to that key and the current revision in the transaction creating the mission and attempt. Commit final scheduler evidence inside the mission terminal transaction. The schedule view reads the authoritative attempt outcome and delivery status. This removes the need for a separate success write after execution.

A reservation without committed linkage at restart requires review. Timeouts never transfer ownership. A process crash can lose a scheduled opportunity. This is preferable to repeating an ambiguous effect. The approach trades availability for exclusive access and simple recovery. Verification scans local history and is intended for small synthetic workloads. See [state and recovery](../specifications/F2_B_RECOVERY.md).
