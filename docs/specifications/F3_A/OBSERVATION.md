# F3-A independent observation

[Hosted Linux run 52737964468](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737964468) at [50eb374260bd19456e43a952033fbcc41fe72381](https://github.com/yuanyudistira/sandiyudha/commit/50eb374260bd19456e43a952033fbcc41fe72381) succeeded. [Runner definition](../../../.github/workflows/f3a-observation.yml) and [observer](../../../tests/observe_review.py) are separate from the installed application. The inherited CI and SDK environments are separate from the observation interval.

## Process boundary

An external strace process launched each installed Python command with isolated import mode, bytecode writes disabled, synthetic HOME, minimal environment, PTY stdout, captured stderr and no input. The observer followed children from exec through exit_group, used per-PID streams, required completion and rejected unresolved records. Calls covered file, process and network groups plus write, writev, pwrite64 and ftruncate. The observer's own disposable trace files were removed after classification. Only summaries were retained. This is independent of the agent process, not an independent reviewer attestation.

| Observed control or workload | Result |
|---|---|
| Positive controls outside review | Successful socket creation, synthetic marker write and child exec detected. No network connection requested by the control. |
| List, C36 through C01 as fresh processes, invalid C37 | 38 traces, 54,924 records. Zero unexpected calls attempted and zero unexpected effects observed. |
| Injected KeyboardInterrupt and RuntimeError in C35 | Two additional traces completed with expected nonzero exits and no unexpected calls. |
| Application tripwires | No attempted invocation of patched model construction, tool invocation, approval dispatch, SQLite connection, socket creation, name lookup or child launch during the 36-case service loop. |

## Negative observation history

- [Initial collector](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737267530) rejected interleaved unfinished calls during its positive control. Inconclusive. Switched to per-process streams.
- [Missing HOME](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737452819) observed two socket creations and two failed connects. The observer rejected the run. A later diagnostic with no HOME and only an import of the CLI, without any request, reproduced two successful socket creations and two failed AF_UNIX connects to the local name-service cache. The first run did not record destination labels, so attribution of that earlier pair is inferential.
- [Disposable HOME](https://github.com/yuanyudistira/sandiyudha/actions/runs/52737592356) passed without relaxing syscall checks. The candidate repeated that configuration and added the startup diagnostic and two failure traces. Results are conditional on this environment.

## Limits

These observations cover the listed synthetic cases and traced syscall classes. They exclude uv setup, shell and terminal retention, paging, privileged observers, other platforms and unrelated processes. Not all possible kernel interfaces or adversarial interpreter replacements are covered. No Windows privileged observation was performed. A missing observer, unexpected access, loss or new execution environment requires renewed evidence. No universal no-egress or no-persistence guarantee follows.
