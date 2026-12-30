# Developer workflow

The Product Owner has one coding agent. Only one authorized work package runs at a time.

| Track | Responsibility |
|---|---|
| A · Security and Platform Engineering | Windows storage security, credential and session broker, secure custody, connector authorization, network confinement and security assurance. |
| B · Product and MVP Engineering | Functional agents, user workflows, local inference, user experience, approved connector use and productivity measurement. |

Track B consumes only explicitly accepted capabilities. When a missing guarantee blocks the proposed workflow, narrow the proposal or request a track change. Never start parallel engineering.

1. Read [status](DEVELOPMENT_STATUS.md), the Product Owner scope and the [dependency matrix](architecture/MILESTONE_DEPENDENCIES.md). Verify remote branch tips, local worktree, clean index and immutable parent. Stop on unexplained differences.
2. Preserve all other worktrees, branches, local environments and accepted evidence. For this package continue on the reviewed documentation branch. Keep the strategy and architecture in sequential Markdown-only commits. Do not import unmerged security artifacts.
3. Review the diff against the authorized files. Verify links, evidence references, milestone dependencies and the unchanged historical records. Publish only the named branch. Report parent and published SHAs, limitations, open decisions and independent review request.
4. Stop after publication. Require independent review and explicit Product Owner scope before coding. An authorization to implement does not authorize merge, activation or release.
5. Before switching, record current branch, worktree, exact clean checkpoint, unfinished work, risks, checks and required decisions. Preserve the paused worktree. Obtain explicit authorization and verify the destination checkpoint before resuming. Track A uses its [specific checklist](security/F2_D0_RESUME_CHECKLIST.md).

## Document ownership

Use the [charter](PRODUCT_CHARTER.md) for principles, [product roadmap](PRODUCT_ROADMAP.md) for outcomes, [MVP strategy](MVP_STRATEGY.md) for measurements, [engineering roadmap](DEVELOPMENT_ROADMAP.md) for implementation sequence and [milestone](milestones/F3_A.md) for design entry. Record future changes in superseding decisions, preserving historical acceptances.
