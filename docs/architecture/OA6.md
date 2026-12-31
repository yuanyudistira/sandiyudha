# OA6 · Foreground session

## Decision, threat model and gates

Build on the existing Tk workspace and cooperative Worker. Use the same local intake, pinned privacy adapter and bounded preview. Keep the approved fixed-case online path isolated from new free-form text. Offline mode must work without a provider key, proxy, VPN or inference engine. The proposed request is always a rehearsal. Human confirmation is single use and can only exhaust the offline authorization. The operator can edit advisory drafts but cannot execute an approval.

Protect against stale delivery, context leaks, repeated submissions, arbitrary content in a draft, malicious output, timeout and shutdown races. One session holds at most eight turns, expires after 30 minutes idle or eight hours total and clears its history on close. Bound retention by count and time. Store no raw records on disk. Inspect all retained source context before each preview. Never carry an editable draft into a request.

Before review require six supported workflows, visible source evidence, explicit unknowns, no late delivery, no cross-session history, no automatic retry or fallback, supported cancellation and zero external calls from the new mode. Exercise failure and restart paths and rerun inherited gates. Provider and VPN failure tests use isolated substitutes. No live enterprise qualification is implied.

Measure operator performance using matched, randomized manual and assisted tasks. The proposed target is a median reduction of at least 30% without quality loss. Human timing and productivity remain unmeasured until trial data are available.
