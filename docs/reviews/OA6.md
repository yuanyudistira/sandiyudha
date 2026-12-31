# OA6 · Foreground workspace review

[Scope and threat model](../architecture/OA6.md) · [OA5 evidence](OA5.md)

Run `./ops/oa/Start-Assistant.ps1 -Mode Offline` in PowerShell with the pinned client. Select a task, replace the example with synthetic text, choose **Tinjau**, inspect the spans and edit the draft. Select another task for the next turn. The history selector opens a read-only prior turn. **Pratinjau** inspects retained requests and the proposed payload. **Konfirmasi simulasi** tests a single authorization without sending anything. Editing the input or draft invalidates it. **Batal** requests cooperative cancellation. **Emergency stop** revokes the session and clears the visible state. Close the window to finish.

The six task choices use local evidence and deterministic advice. They support a limited vocabulary for tasks, dates and subjects. They do not generate open-ended model responses. A local draft remains advisory. There is no mailbox, ticket or decision execution. Context is bounded to session history and re-inspected before preview. A draft edit is local and never becomes a model instruction.

The existing approved **Workspace** launcher remains isolated from Offline. Its fixed-case provider, observation and budget rules still apply. A cloud failure never selects another provider. The new UI displays offline processing, session capacity and zero spend. Its per-preview estimate is a hypothetical limit, not an invoice.

## Evidence

Windows Python 3.12.13 passed 16 new tests and the two native Tk smoke scripts. The OA6 event loop completed six tasks, draft editing, SDK preview, simulated confirmation, stale input, cancellation and emergency shutdown. The OA-R1 smoke test covered completion, cache, failure, stale result, cancellation and observer loss. Run `python -B ops/oa/desk_check.py` and `python -B ops/oa/workspace_check.py` from the repository root with the pinned client and source on PYTHONPATH.

Local tests cover expiry, retention, restart, duplicate submission, unapproved input, SDK failure and injected provider exceptions. Existing ingress tests cover budget exhaustion. Network interruption, authentication, provider outage and rate limiting are represented by exceptions. Live VPN, provider-specific error responses, native observation and upstream billing are unqualified. Cooperative cancellation cannot retract transmitted requests. The session does not guarantee erasure of memory copies outside the application.

## Human trial · NOT MEASURED

Use disjoint matched synthetic requests for each workflow. Balance order across operators. Exclude demonstrations from timed cases to reduce learning bias. Begin when the operator sees the prompt. Stop when a draft is usable or mark a timeout. Use an independent reviewer blinded to method. Count all assigned tasks, including abandoned and failed attempts. Count omissions and incorrect decisions independently of fluency. Keep only aggregate timings and scores.

| Pair | Task | Method | Completed | Seconds to usable draft | Total seconds | Corrections | Critical omissions | Decision correct | Actual USD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | | |

Compare completion, critical omissions and recommendation accuracy first. Report median paired time reduction as the median of (manual seconds − assisted seconds) / manual seconds across matched completed pairs, with failures reported separately. Calculate actual provider cost per completed task from reconciled charges including failed attempts. Target at least 30% median savings with no quality loss. No operator data has been collected.
