# F2-D0 amendment 001 · Initial Windows servicing requirement

The Product Owner approved this amendment for the initial qualification run on the designated physical Windows 11 Enterprise 25H2 x64 laptop.

## Decision

For this run, use the installed Windows build. Installing all applicable updates is no longer a prerequisite. This decision supersedes the fully patched condition in [02-Windows.md](02-Windows.md) and [HANDOVER.md](HANDOVER.md) for this target only.

Record the edition, release, architecture, full build including update revision, and patch status at the time of testing. The last observed build was 26200.9448. Verify it again before the run. Qualification evidence applies only to the configuration tested. If servicing changes the build during testing, record the change and repeat affected cases on the new build.

## Qualification gates

Use fixed local NTFS and genuine, unsynchronized LocalAppData under the standard runtime owner's profile. Run outside redirected sandbox storage with a separate standard adversary account and a controlled setup administrator. Confine all fixtures and destructive tests to dedicated disposable synthetic resources. Verify actual second-account access from the first observable open, run both Python versions and retain POSIX regression coverage.

Implementation remains on HOLD until the lab readiness evidence is recorded and the Product Owner explicitly authorizes continuation. Independent review of qualification evidence remains required.

## Provenance

- Handover commit `729cbd71b59f44298026245708a6920fe6b10958`
- Reviewed architecture `117adbc53ccc2f20fcce51910504e5c7c27602b2`
- Original Windows specification SHA-256 `6e2939ac19c0d1e12e1cd60937ade1721d1d722a0dcf7f620b35f2871f81ccc0`
