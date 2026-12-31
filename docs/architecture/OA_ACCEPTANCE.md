# Architecture acceptance · PR #10

Software Architecture accepted the gateway-first restricted synthetic prototype on 31 December 2026 under the master development directive. The Product Owner's [authorization](OA_AUTHORIZATION.md) applies to this exact implementation.

| Verified object | Git ID |
| --- | --- |
| Main baseline | `e878c081489419af8fa1f05a090e3491c6c5580d` |
| Accepted HEAD | `96dffd04109e54cf597419123bfcd892c4d9dd60` |
| Temporary merge | `3ae7922b8cad912b7fde054db44ba8fa8a667d7f` |
| Full tree | `82c362624ab3659285223994d754419828195595` |
| Application | `f75ba37b48f46c1074de416bc3fe8da903fbf891` |
| Gateway operations | `32e630a7b29430b309e568290652c348738a1498` |

The temporary merge has the baseline and accepted HEAD as its two parents. Its tree matches the accepted HEAD. The inherited dependency lock, SDK pin, historical oracle and R1 fixtures match main. The two isolated Windows locks match the reviewed gateway revision. SQLite remains v5.

The [OA-R1 remediation](../reviews/OA_R1.md) covers observation, session limits, draft provenance and failure handling. The accepted pull-request runs passed 16/16 jobs including both native Windows Tk checks.

- [CI](https://github.com/yuanyudistira/sandiyudha/actions/runs/52932754231) · 8
- [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/runs/52932754304) · 6
- [F3-A observation](https://github.com/yuanyudistira/sandiyudha/actions/runs/52932754218) · 1
- [Personal assistant regression](https://github.com/yuanyudistira/sandiyudha/actions/runs/52932754303) · 1

The acceptance covers the fixed synthetic admission set, local processing and advisory drafts. TCP snapshots can miss transient connections. Native internals, DNS and provider processing remain incompletely observed. Cancellation cannot retract transmitted data. Session estimates differ from provider invoices. Human productivity remains unmeasured. See the [milestone record](../milestones/OA1_OA4.md) for remaining gates.
