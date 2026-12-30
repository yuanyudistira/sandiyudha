# F2-D0 Windows Storage Security Hardening — Engineering handover

**HOLD.** This branch publishes preparation documents only. Implementation requires both confirmed qualification environment readiness and explicit Product Owner authorization to continue. No native qualification results are claimed.

## Starting point

- Branch `feat/f2d0-windows-storage-security` starts from accepted F2-C main `32a48ee0b7f4a12a3a1ede7de63b5a562e426fc9`. Preserve SQLite v5, SDK pins and F0–F2-C controls.
- Use the [exact Revision 2 specification](02-Windows.md) and [checksum provenance](README.md). AR-01 passed design review. Implementation and qualification evidence remain outstanding.
- The workstation readiness assessment is complete. Python 3.12 and 3.13 are available through uv. No additional Python installation is required.

## Proposed initial qualification scope

Start with fully patched Windows 11 Enterprise 25H2 x64, local fixed NTFS and both existing Python versions. This sequencing proposal awaits owner confirmation. It neither waives Windows 11 Enterprise 24H2 or Windows Server 2025 Desktop Experience coverage nor establishes support for those targets.

## Conditions for continuation

1. Confirm the approved initial scope and availability of an isolated native target with a dedicated, unsynchronized local profile and disposable synthetic state.
2. Confirm access to separate standard runtime-owner and adversary accounts plus a controlled setup administrator. The runtime must run without elevation. Keep credentials out of handover records.
3. Confirm the ability to observe real second-account access from the first observable open through SQLite sidecar creation, rollover, checkpoint, crash and restart. Hosted CI and mocked ACL checks cannot qualify the platform.
4. Record the readiness evidence and obtain explicit continuation authorization before engineering resumes. These are outstanding handover gates. No new workstation assessment was performed for this publication.

## Work remaining after authorization

Review native API and SQLite creation feasibility before choosing an implementation. Stop for separate review if a new dependency, native bridge, VFS change or schema change becomes necessary, if effective access or namespace integrity cannot be demonstrated, or if an inherited guarantee would be weakened.

Write negative tests first. Capture sanitized platform and account-role evidence, descriptor inheritance, parent replacement rights, link and path substitution checks, and independent access attempts on the directory, lock, database, journal, WAL and SHM. Require zero unauthorized access or mutation. Demonstrate fail-closed behavior, exclusive ownership and POSIX preservation. Submit real native results, regressions and mandatory CI for independent review. Skipped qualification cases remain blockers.

F2-D1, persistent custody, SQLite v6 migration, production activation and merge remain outside this handover.
