# OA8 · Operational readiness and distribution review

## Decisions

Keep Tk as the accepted Windows offline client. Evaluate the optional terminal on the same local workload. The application service uses the session Desk and exposes no raw secret to either client. Review the [P0 service and security record](OA8_P0.md), [P1 terminal and Entra guide](OA8_P1.md), [Kiro restrictions and routing](OA7.md), [human protocol](OA6.md) and [architecture acceptance](../architecture/OA5_OA7_ACCEPTANCE.md).

[PR #11](https://github.com/yuanyudistira/sandiyudha/pull/11) integrated the accepted OA5 and OA6 tree with intact #12 history. [PR #13](https://github.com/yuanyudistira/sandiyudha/pull/13) preserved the reviewed OA7 implementation. Both post-merge runs passed 16 jobs. The local main environment uses the verified client wheel and pinned SDK. The existing PowerShell launcher starts a responsive offline window. The five-second SDK preview check can time out. Full online readiness remains blocked.

| Increment | Candidate | Verification |
| --- | --- | --- |
| Application services | 0319ecb1b66cc0b1c6dd067b662e3a8bcbcd0126 | 16 jobs passed, [PR #14](https://github.com/yuanyudistira/sandiyudha/pull/14) |
| Terminal and delegated fixtures | 34e004932d5f71c9bc591c8eff171eeeb1ffc603 | 16 jobs passed, [PR #15](https://github.com/yuanyudistira/sandiyudha/pull/15) |
| Intake regression | 3ff770f41287a8cc7374dd8da40db8832e321f10 | 16 jobs passed, 145 local OA tests |

## Additional intake evidence

The original 150 labels were protected by their digest. A separate set of 20 scenarios at edcbb08 initially matched 16, with 12/13 supported cases and 7/8 critical labels. Two negations were mistaken for claims, a VPN paraphrase was rejected and a fractional duration was partially parsed. After targeted correction 20/20 matched with 13/13 supported and 8/8 critical. These are development regressions. Independent human labelling, unseen model acceptance and the proposed paid trial remain pending. Human time savings remain unmeasured.

## Windows x64 comparison

Five new processes per interface on the same Windows laptop and isolated Python environment, with 20 local access reviews per process. Run `python -B ops/oa/benchmark_offline.py` and repeat with argument `terminal`. Units are seconds except RAM. The Tk measurement maps a native window. Textual uses its headless pilot. Neither method captures human perception or keyboard-to-screen time. The initial terminal harness attempt failed and a subsequent complete five-run batch succeeded. Cold filesystem caches were uncontrolled.

| Measure | Tk p50 / p95 / max | Textual p50 / p95 / max |
| --- | --- | --- |
| Interpreter and harness | .2213 / .2453 / .2453 | .2272 / .2359 / .2359 |
| Application imports | .8639 / .8741 / .8741 | 1.8428 / 1.9274 / 1.9274 |
| Mapped or pilot ready | 1.4569 / 1.5013 / 1.5013 | 2.3637 / 2.9577 / 2.9577 |
| First local result | 1.4628 / 1.5058 / 1.5058 | 2.3686 / 2.9618 / 2.9618 |
| SDK ready | 7.1904 / 7.4415 / 7.4415 | 7.2232 / 8.5441 / 8.5441 |
| CPU seconds | 6.7344 / 7.2031 / 7.2031 | 6.7812 / 8.2344 / 8.2344 |
| Peak MiB | 260.2617 / 260.7695 / 260.7695 | 265.0156 / 266.5625 / 266.5625 |
| Local step | .0039 / .0072 / .0211 | .0020 / .1019 / .1984 |

Textual missed the proposed visibility and p95 interaction targets. Warm and cold separation needs an independent run. Additional online measurements including observer, proxy, gateway and validated model response require separate authorization.

## Installation and release controls

1. For the accepted Windows source checkout, follow the [client installation and demo](OA7.md). Run `./ops/oa/Start-Assistant.ps1 -Mode Offline`. Install once outside startup. On the candidate, the bare interactive command opens the local chat shell. Pipes can use `sandiyudha chat`. Run `sandiyudha doctor` and `sandiyudha connections list` for diagnostics.
2. For CI wheel evaluation, obtain the exact build artifact from the verified workflow. Check its source revision, dependency lock and checksum manifest against a trusted release record. The archive contains a Python wheel, source distribution, installed-package CycloneDX inventory, provenance and SHA-256 file list. It excludes optional SDK and terminal packages. A checksum shipped beside the files cannot establish publisher identity.
3. Install the wheel into a new isolated Python 3.12 environment. Use the pinned dependencies and the SDK artifact verified by the existing installer for privacy functions. Verify version, doctor and offline smoke results. For upgrades retain the previous environment, switch launchers only after the new environment passes, and restore the previous launcher if verification fails. Reinstalling a wheel checks repeatability only. A prior-version upgrade and migration remain unqualified.
4. To uninstall close active sessions, verify the dedicated environment path and remove only that environment and its launcher. Leave repositories and user data intact. There is no automatic update service. Require platform signing, protected release provenance, verified update metadata, rollback policy and an independent release decision before distribution.

| Target | Evidence and limitations |
| --- | --- |
| Windows x64 | Local Tk, client install, SDK, DPAPI synthetic check and pilot measured. Durable credentials and signed installer blocked. |
| Linux x64 | Inherited CI and wheel tests. Secret Service, packaged desktop and enterprise operation unqualified. |
| macOS Apple Silicon | No native qualification or Keychain evidence. |
| Windows ARM64, macOS Intel, Linux ARM64 | Deferred. |

## Residual risks

New cloud inference, authenticated enterprise probes, live Graph and Kiro, platform vault persistence and distribution signing remain disabled or unqualified. Settings currently cover generated lab credentials with fixed bindings. No claim of tenant SSO, arbitrary secure input, durable reuse, native process isolation or production suitability. Each increment requires independent acceptance and owner authorization. Track A remains paused.

## Verification references

Verified 16/16 jobs at `d1ab02f8ea6cf37060e408f89b879b1c2829fd6f`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679437) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952704081) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679364) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52952679378)

Verified 16/16 jobs at `a2db703ba5d93a6494bf9b697ac54454f35ecae3`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52953548064) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52953581606) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52953548100) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52953548135)

Verified 16/16 jobs at `0319ecb1b66cc0b1c6dd067b662e3a8bcbcd0126`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52954730791) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52954730837) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52954730859) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52954730816)

Verified 16/16 jobs at `34e004932d5f71c9bc591c8eff171eeeb1ffc603`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955332966) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955333730) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955338821) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955333018)

Verified 16/16 jobs at `3ff770f41287a8cc7374dd8da40db8832e321f10`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955719905) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955720541) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955725938) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52955719929)

Windows installed and reinstalled the CI wheel from the intake revision in a new temporary virtual environment. The offline connection inventory reported local readiness, restricted personal use and blocked enterprise and tool routes. The local release script produced provenance, a dependency inventory and checksums. The tested wheel SHA-256 was `937592dc50b67af3ed6e574c0450cb7399c8cd2a64161a6d3aa1e2781a568b14`. The distribution increment at `758f3ade8d80ea92a90738665ebb370b4050f434` passed 153 local OA and CLI checks and repository formatting. This wheel test used the preceding implementation. It does not verify a signed release or an upgrade across versions.
