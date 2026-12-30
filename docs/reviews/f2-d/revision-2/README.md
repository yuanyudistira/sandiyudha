# F2-D architecture review · Revision 2

**Conditional acceptance of the direction only. All specifications, ADR 0007, versioning and roadmap amendments below are drafts pending independent review. Implementation is NO-GO.** Formal acceptance and explicit Product Owner authorization are outstanding. The proposed stage names have no effect on the authoritative roadmap.

## Baselines and provenance

- SandiYudha parent [32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9](https://github.com/yuanyudistira/sandiyudha/commit/32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9), SQLite v5. The 14 passing jobs cited in the package cover that baseline only.
- SandiRaksa review baseline `f10aee6603b29a872f095dad5259c6aa8de9d824`. At publication its remote main had already [advanced two commits](https://github.com/yuanyudistira/SandiRaksa/compare/f10aee6603b29a872f095dad5259c6aa8de9d824...549c1d554436799d15f30501ee20284118c890b1) to `549c1d554436799d15f30501ee20284118c890b1`. The archived review and SDK pin remain unchanged.
- Original ZIP SHA-256 `cf278eddc8fd842edf2516f738b66cb06f9c2904750f091fb923ad3fbeb6a2b4`.

## Document inventory

| File | Review scope |
|---|---|
| [01 Architecture proposal](01-Proposal.md) | Revision 2 overview and dependencies |
| [02 Windows storage master specification](02-Windows.md) | Draft F2-D0 prerequisite |
| [03 Ephemeral broker master specification](03-Broker.md) | Draft F2-D1 synthetic operation |
| [04 ADR 0007](04-ADR-0007.md) | Draft architectural decision |
| [05 Session matrix](05-Session-matrix.md) | Concurrency, invalidation and drain |
| [06 Recovery and compatibility](06-Recovery.md) | Durable projections and crash cuts |
| [07 Threats and invariants](07-Threats.md) | Control traceability |
| [08 Verification](08-Verification.md) | Prospective gates and provisional benchmarks |
| [09 Owner register](09-Decisions.md) | Open choices and residual risks |
| [10 Roadmap amendment](10-Roadmap.md) | Draft sequencing and deferred custody |
| [Appendix A](A-Version-proposal.md) | Separate draft SQLite v6 proposal |
| [Consolidated HTML](F2_D_R2.html) | Download for offline reading |
| [Stylesheet](review.css) | Presentation source |

## Remediation mapping

| Finding | Draft response | Evidence still required |
|---|---|---|
| AR-01 | [Windows storage](02-Windows.md) | Native NTFS qualification and POSIX parity |
| AR-02 | [Session transitions](05-Session-matrix.md) | Race traces and ownership retention |
| AR-03 | [Compatibility](06-Recovery.md) and [version fence](A-Version-proposal.md) | Actual F2-C binary refusal and history preservation |
| AR-04 | [Operation-only interface](03-Broker.md) | Negative export and leakage tests |
| AR-05 | [Recovery matrix](06-Recovery.md) | Crash tests covering effect, cleanup and terminal outcome |
| AR-06 | [Benchmark protocol](08-Verification.md) | Measurements at 1,000, 10,000 and 100,000 events |

## Owner decision register

All decisions remain open. See the [complete register](09-Decisions.md) for consequences.

| ID | Proposed disposition awaiting owner decision |
|---|---|
| D1 | Separate storage qualification, synthetic brokerage and deferred persistent custody. |
| D2 | Require actual Windows platform qualification before brokerage. |
| D3 | Review contract v2, the proposed v6 barrier and legacy authority retirement separately. |
| D4 | Evaluate operating bounds, quarantine procedures and provisional performance limits. |
| D5 | Resolve or explicitly carry the independent SDK artifact verification gap after HTTP 403. |

## Document SHA-256 manifest

[SHA256SUMS](SHA256SUMS) covers the 13 original files. From this directory run `sha256sum -c SHA256SUMS` against raw Git bytes. This index and the manifest are publication metadata outside the ZIP.

```text
ac95da2dc589f1b9b2f2acc6410f8f6bff62ad3e70d87ccf90c281320ffef6da  01-Proposal.md
6e2939ac19c0d1e12e1cd60937ade1721d1d722a0dcf7f620b35f2871f81ccc0  02-Windows.md
2cc725d6ac4d2249da11a01c148b8bb6104147d99375376d1f56dfc44fcdee24  03-Broker.md
249bfb360124f5c45aed19927c1323a0355ec97192918b04c215d1962b625b85  04-ADR-0007.md
dc3568cb11e5fe6c0d663ecbce545bc1c7a85ea274824ca4c6ff9580e4d090b8  05-Session-matrix.md
17719c6adb7cd29f2c6a590a25fddff480a2fae352297fc0b0a83acbe5cc2ed8  06-Recovery.md
8d18504007ff9b9caafc052b2262e8ee64633fc8f6f6b51f00c9e8e5654d9a47  07-Threats.md
bfe33b5ba9c5635ba092be848301b972caaf510caaa5f928d01b07bfd6d76f78  08-Verification.md
501a7904bdf6bee4141446a4fd52cd8942337b9291ab21f86f77ae52e30e2bb8  09-Decisions.md
70b4b06e5d8b8831e70bd2cc7522212dc27dae9005a92e9397188db3115834bb  10-Roadmap.md
ee4f58b3b3a7a6570b84865a177fa8a5fc3becd72ad57a3138af73174686200e  A-Version-proposal.md
f503ff77f6ea90db986be1921c2f14b11305d3a4cdac1aa2252bcceb1292538e  F2_D_R2.html
42d4ee3f5ce48c524318a70dc3626eb149e9cc9849bd5838d4b8e3453ae4cf34  review.css
```
