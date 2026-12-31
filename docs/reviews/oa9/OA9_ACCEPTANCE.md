# Acceptance ledger

SY-TD-OA9-001 v1.0 §1.1 and the OA9 Technical Implementation Directive §2 support restricted #14 acceptance and history-preserving merge. Head 0319ecb1b66cc0b1c6dd067b662e3a8bcbcd0126, merge eb31bf20f8f62b7f6e40473f3b048a70ce980c43. [Recorded evidence](https://github.com/yuanyudistira/sandiyudha/pull/14#issuecomment-8253663751). Track A remains paused at c93ebd921986b7d0c3d2d739f2031fc4f03e14f6.

No standing authorization to self-approve. #15 added mandatory offline Textual/MSAL smoke and lock verification. #16 previously scored 16/20 and now 20/20 supplemental cases with 8/8 critical. A separate compound negation probe reproduced FALSE_AUTH. Eight targeted tests passed after correction. #17 corrected the release manifest. Their bases still require alignment after acceptance. No automatic stack integration. Recommend required architecture review and protected main.

## Exact checks

#14 post-merge. #16 and #17 use push plus manual SDK and observer runs. Other candidates use pull_request. Each entry covers 8 + 6 + 1 + 1 jobs on its own SHA. This is not verification of a future combined tree.

### PR #14 · OA8 application services

Verified 16/16 jobs at `eb31bf20f8f62b7f6e40473f3b048a70ce980c43`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962116823) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962147738) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962116816) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962116779)

### PR #15 · OA8 terminal and identity

Verified 16/16 jobs at `f248dcc2c63d381f8641717baad1e5d5374fdd6e`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962339475) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962339469) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962339442) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52962339466)

### PR #16 · OA8 intake

Verified 16/16 jobs at `2e2112fa4b7b62de0f0e6913258b9638c0ad9ac8`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964589605) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964592139) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964598604) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964589530)

### PR #17 · OA8 distribution

Verified 16/16 jobs at `caee6f5e09d4ec05811793f8da79f4ead3dde7ee`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963762969) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963817816) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963822937) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963762954)

### PR #18 · OA9-A inference

Verified 16/16 jobs at `e99bcaf90fed81f81945ced576c55a4e48a44f41`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963414845) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963414893) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963414838) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963414974)

### PR #19 · OA9-B vault

Verified 16/16 jobs at `2c4c5ec5c3ededa82d4fc0adcb06f6138d5ffb93`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963725809) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963725704) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963725856) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52963725677)

### PR #20 · OA9-C Office

Verified 16/16 jobs at `8219a9c4f99f7a84aa74d9da10149bf0991564a3`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964109993) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964109985) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964110046) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964109965)

### PR #21 · OA9-D1 enterprise

Verified 16/16 jobs at `80a2006b8968f04e522323496a58b17fb72a9ecf`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964290033) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964289928) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964289936) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964289915)

### PR #22 · OA9-D2 Kiro

Verified 16/16 jobs at `c6456d8df9db188a1634930ad79edf971ea012e2`. [CI (8)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964443557) · [SDK Integration (6)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964443539) · [F3-A observation (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964443535) · [Personal regression (1)](https://github.com/yuanyudistira/sandiyudha/actions/runs/52964443516)

Live qualification and independent acceptance of new changes remain outstanding. No enterprise access, tenant, external model admission, real secrets, schema migration or change to Track A.
