# F2-A implementation verification

Development baseline was SandiYudha f31e4ed7985df76f1acf5de51922258b4607c505. SandiRaksa main was f10aee6603b29a872f095dad5259c6aa8de9d824. The [SDK pin](../../DEPENDENCY_MANIFEST.md) remains 1.1.0.dev6 at fb141e1c8e06ad3f216135ec763acc8e86fb743a. The installed wheel matched SHA-256 fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b.

## Before correction

The original runtime accepted the same offline operation twice, invoked its adapter twice, produced no SQLite file and exposed no prior events in a fresh application. The initial persistence and real HTTP tests failed at the absent repository or composition interface. Those interface failures alone could not demonstrate each later fault. During development, targeted probes found that reopening v1 left version 1, a changed mission status passed verification, policy refusal left no durable event, losing audit identity still allowed one dispatch, an empty key was accepted and protection denial lacked a privacy event. Deleting the admission transition also escaped the initial verifier.

## After correction

Local Python 3.12 runs passed the [matrix](../milestones/F2_A_ACCEPTANCE.md). The installed SDK run covered the full suite. The lightweight run omitted optional SDK coverage, which is mandatory in SDK Integration. Lint and formatting passed.

The successful worker sent one protected request and delivered the exact synthetic fixture once. A fresh process read SUCCEEDED and COMPLETED with ordered restoration and cleanup evidence. Reusing the key produced no additional effect. SQL aborts at admission and request audit prevented HTTP. A forced exit inside tokenization left an interrupted attempt. Exit after the sink observed the result left INTERRUPTED and UNCERTAIN. A failed terminal write withheld success while preserving the completed receipt. The owner lock blocked a competing interpreter. A concurrent duplicate reached the adapter once.

Live SQLite, WAL and SHM scans checked fixture markers and captured SDK key, mapping ciphertext and token identifier bytes. Exported event data and child diagnostics were checked for private markers. These checks cover the observed encodings and scenarios. They cannot establish absence from memory, OS swap or arbitrary future logs.

Reproduce with the locked development environment using pytest on tests/integration/test_durable.py and the pinned SDK Integration workflow for tests/integration/test_durable_sdk.py. Verify the exact branch head in [CI](https://github.com/yuanyudistira/sandiyudha/actions/workflows/ci.yml?query=branch%3Afeat%2Ff2a-durable-runtime) and [SDK Integration](https://github.com/yuanyudistira/sandiyudha/actions/workflows/sdk-integration.yml?query=branch%3Afeat%2Ff2a-durable-runtime). [Independent review accepted F2-A-R1 for restricted synthetic execution](../architecture/F2_A_ACCEPTANCE.md).

## R1 behavioral baseline

On a4988d2 a competing CLI exited successfully while registration was blocked. During blocked generation it recovered the live attempt as INTERRUPTED. Exceptions before and after an observed effect and a False return after an effect all persisted FAILED. Independent SQLite edits to ADMITTED time, delivery time and terminal time passed verification. Changing the already bound start time was rejected. The [R1 matrix](../milestones/F2_A_ACCEPTANCE.md#r1-regressions) specifies the corrected outcomes.
