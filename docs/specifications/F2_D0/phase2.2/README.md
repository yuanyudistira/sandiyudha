# F2-D0 Phase 2.2 — isolated qualification supervisor

**Test infrastructure only. Native qualification and application enforcement remain on HOLD.**
Parent cd0a0272fc538102bc0dc934e126fcb7d695cf19.
F2-C 32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9.
Architecture 117adbc53ccc2f20fcce51910504e5c7c27602b2.

- [Deployment and qualification runbook](Runbook.md)
- [Provider coverage and correlation](Observation.md)
- [Executable supervisor](../../../../tests/f2d0_lab/phase22/supervisor.py)
- [Guest coordination](../../../../tests/f2d0_lab/phase22/guest.py)
- [Windows cases](../../../../tests/f2d0_lab/phase22/vm_cases.py)
- [Linux UID controls](../../../../tests/f2d0_lab/phase22/posix_pair.py)
- [Simulated transcript](simulation.txt) and [release inventory](SHA256SUMS)

## Reproduction from repository root

```powershell
& $python -I -B -S tests/f2d0_lab/phase22/supervisor.py
& $python -I -B -S -c "import sys,pathlib; sys.path.insert(0,str(pathlib.Path('tests/f2d0_lab/phase22').resolve())); import adapters; adapters.selftest()"
```

Use each verified Python executable. No disk SQLite workload, account switch or privileged
provider in these tests. CLI launches only its fixed simulation children. A simulated
owner process exits abruptly with 73. The observer and peer remain separate processes.
PID aliases, accounts, object samples, handles and provider records are synthetic.
Reuse cases inject stale generations. The observer receives simulated stimuli.
These tests measure protocol rejection and repeatability, never actual provider coverage.

| Check | CPython 3.12.13 | CPython 3.13.14 |
|---|---|---|
| Instrumented simulation vs observer-free control | 19 ordered steps equal | 19 ordered steps equal |
| Fault injections | 18/18 inconclusive as expected | 18/18 inconclusive as expected |
| Synthetic XML / decoded ETW adapter checks | 6/6 | 6/6 |
| Compile all five modules and import Windows cases | OK | OK |

Both simulations emitted the same transcript. See the linked file for individual
fault codes and workload hash. Ruff passed. The manifest hashes Git blob bytes,
excluding itself, for the complete lab test tree and this documentation package.
Verify against the immutable commit before trusting it.

## Remaining execution dependencies

No live trusted launch service or privileged collection service ships here.
A separately reviewed isolated guest broker must implement the process transport,
manifest attestation, descriptor policy, raw event joins, export and snapshot
interfaces. Provider adapters are scoped consumers. The broker must supply continuous
source capture, trusted handle identity and independent seals. A synthetic endpoint
cannot substitute. Do not start disk trials with incomplete evidence.

LR-01 awaits guest rollback proof. LR-02 awaits both guest profile and no-sync
attestations. LR-03 awaits independent pre-create through final-drain coverage.
LR-04 requires matched guest controls including sidecar access and replacement
rights. LR-05 includes the reproducible simulation package only. Guest evidence,
separate-UID results and independent verification remain outstanding.
No native trial, administrative action, production change or qualification claimed.
Separate authorization is required before native execution and before enforcement.
