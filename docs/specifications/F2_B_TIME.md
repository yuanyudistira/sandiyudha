# Calendar, clocks and missed schedules

A schedule begins at a whole second in years 2000–2199. The CLI accepts local ISO calendar time without an offset and an explicit zone, default UTC. The API takes an aware UTC instant or the matching fixed offset. UTC and Asia/Jakarta use standard library UTC and UTC+07:00 respectively on both platforms. The Jakarta rule is a fixed-offset assumption for this synthetic horizon. No timezone database dependency, DST ambiguity handling or prediction of rule changes is provided.

Store canonical UTC instants with +00:00. A one-time definition has no successor. Fixed intervals are integer 60–2592000 seconds. Daily means the same local time each day. Weekly uses distinct weekdays 0 Monday through 6 Sunday and requires the starting local weekday to be selected. Compute from the previous intended instant, never the completion time. Arithmetic skips whole intervals or days. Weekly selection scans at most seven candidates in each direction. A backward jump cannot rewind the persisted cursor or make future queued work immediately eligible.

## Missed policy

- SKIP is the default. A due instant remains on time for 30 seconds. Older missed instants become one skipped range with first and last UTC instants.
- COALESCE_ONE is an explicit host choice. Summarize instants older than 24 hours in a skipped range. Represent the remaining eligible range by one occurrence at its latest due instant. A queued, unreserved occurrence superseded during downtime is skipped before the next range is considered. Reserved or admitted work never returns to the pending queue.
- Re-enabling skips disabled time strictly before the enable instant. Repeated enabling never resets the cursor. No catch-up-all or automatic post-admission retries.

The host permits 64 logical definitions including disabled and exhausted ones. At most 16 pending, deferred or reserved items and eight definitions per cycle are selected. A definition produces at most two new range rows per cycle. Outstanding earlier work limits queue growth. The worker selects by due instant and insertion sequence. When MissionService is already executing, an untouched occurrence may be deferred once for five wall-clock seconds with its existing key. If still busy at eligibility, skip it. Deferral never follows reservation, failed admission, inference or delivery. Only new intended instants generate new execution identities.

## Admission-time eligibility

Selection and admission apply the same predicate at whole-second UTC precision. The second sample occurs within the admission transaction after integrity and reservation checks. Require due <= now, age <= 30 seconds for SKIP or <= 24 hours for COALESCE_ONE, and now strictly before the stored successor when one exists. Thus a coalesced occurrence becomes obsolete as soon as its successor is due, even inside the lookback. An unavailable or invalid clock fails closed. A clock rollback cannot turn a reservation into permission to run early. A later genuinely due instant uses a new occurrence. Monotonic execution limits remain independent.
