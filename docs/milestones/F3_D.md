# F3-D Proactive assistant

Parent 4546741440c9c8c1bd931f38df2e052b2e9fede1. One foreground owner holds one in-memory daily schedule. Reuse Schedule validation, instant normalization, span selection and Scheduler eligibility. Each tick reserves a unique schedule and due-time pair before delegating to the existing mission service. Advance the cursor even on fault or cancellation. Coalesce eligible missed days within the inherited window. No background worker, durable restart guarantee or external notification. Pause suppresses admission and cancels active work. Resume permits a later eligible tick.

## Acceptance and risks

Require one result per eligible occurrence, zero replays after failure, no partial output on cancellation and no admission while paused or running. Check clock rollback, missed windows and invalid schedules. Daily output must include pending requests, meeting actions, alert priority, notices and proposed follow-up. Results remain advisory. Restart discards state. Durable scheduling would require the accepted storage and recovery prerequisites for its target platform.
