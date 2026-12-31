# OA5–OA7 architecture acceptance and change control

Software Architecture accepted the restricted synthetic offline MVP under the consolidated directive of 31 December 2026. The scope covers bounded offline extraction, SDK inspection and preview, simulated one-use confirmation, session workspace, routing preflight and mock Kiro delegation. Real model quality, human productivity, live connectors, enterprise qualification and production remain open.

| Reference | Commit |
| --- | --- |
| Reviewed main | `8929521be581a4b6104541aaf4ff8f8b5b4e7e47` |
| OA5 and OA6 | `5c8aaf93451862136f0361ff62ec3a61bc53a40a` |
| OA7 | `a697b05de4d0d415cae2f7ad788a3b4b64c3587a` |
| Paused Track A | `c93ebd921986b7d0c3d2d739f2031fc4f03e14f6` |

## Governance deviation

[PR #12](https://github.com/yuanyudistira/sandiyudha/pull/12) merged into OA5 on 2026-12-31 at 09:39:02 UTC. The prior directive authorized only #10. The PR and timeline attribute the event to the repository owner account. Neither record establishes which person or automation controlled the account. No GitHub App attribution or auto-merge setting appeared in those records. Preserve the merge. The full tree matches OA6 at `f79a02512d4214f52f479b76d8e290a965d26c44`. Subsequent architecture acceptance covers that content.

At inspection main and OA5 had no required status checks or branch protection. Require pull requests, an independent approving reviewer, dismissal of stale approvals, exact revision checks for the four mandatory workflows, restricted bypass, protected integration branches and retained audit events. Enable matching workflow triggers on stacked bases before requiring checks there. Record Product Owner authorization against the actual target and candidate. No branch settings were changed.

## Evidence and next decision

[PR #11](https://github.com/yuanyudistira/sandiyudha/pull/11) passed all 16 checks at the combined head. Its temporary merge tree matches the full OA6 tree. [PR #13](https://github.com/yuanyudistira/sandiyudha/pull/13) passed all 16 checks at the reviewed OA7 revision. The delta from OA6 is limited to README, OA7 architecture and review, Kiro inventory, routing, delegation and tests. The inherited SDK manifest, dependency locks, existing knowledge layer and historical review oracle remain pinned.

The reconciled candidate requires fresh verification against main. Keep owner authorization, final merge IDs and exact post-merge run references in the respective PR timelines. The [operator guide](../reviews/OA7.md) describes the offline demo and remaining gates. OA8 starts with shared application services, a scoped synthetic credential broker and controlled connection management after local baseline verification.

## Product Owner authorization and integration

Yuan Yudistira explicitly authorized merge commits for #11 followed by #13 after each applicable verification, including acceptance documentation. The first merge preserved both parents and the accepted OA6 tree. #13 now targets the resulting main. The authorization excludes OA8 merges.

Verified 16/16 jobs at `d1ab02f8ea6cf37060e408f89b879b1c2829fd6f`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679437) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952704081) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679364) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679378)
