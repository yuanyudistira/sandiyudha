# ADR 0011 — Durable state and recovery

[Accepted for restricted synthetic execution](../architecture/F2_A_ACCEPTANCE.md).

The host needs restart evidence without reviving execution authority. Keep coordination in MissionService and place a metadata repository in Knowledge and State. Use standard library SQLite locally with explicit transactions and an exclusive owner.lock held until connection close. POSIX uses nonblocking flock. Windows uses a nonblocking byte-range lock. A process ID guard rejects inherited connection use. Do not fork a runtime or move the files during use.

Only the owner can recover. Competing instances including CLI inspection fail fast. The OS releases locks after process death. This deliberately limits availability to one cooperating host runtime and requires a filesystem with reliable locks. SQLite transactions serialize writes within the owner. A second process cannot take over a live attempt through an expired timer. Distributed leases and scheduling remain deferred. See the [developer contract](../specifications/F2_A_DEVELOPER_SPEC.md).
