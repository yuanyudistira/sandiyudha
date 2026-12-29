# F1-B2 governed reversible profile

This synthetic preview implements one local workload under the F1-B2 specification.
The F1-B1 profile remains irreversible. The base mock installation has no SDK dependency.
Install the [verified wheel and offline model](../../DEPENDENCY_MANIFEST.md).
The [public SDK reference](https://github.com/yuanyudistira/SandiRaksa/blob/fb141e1c8e06ad3f216135ec763acc8e86fb743a/docs/sdk/API_REFERENCE.md)
defines tokenization, parsing, store limits and restoration.

## Host contract

Configure ModelConfig with mode litellm and default_alias local-fast. Use a literal
loopback HTTP origin and the synthetic backend. Choose PrivacyConfig(mode="reversible",
sandiraksa=SandiRaksaPrivacyConfig(required_detectors=frozenset({"regex"}))).
The host calls compose(config, local_sink=trusted_callback) and
app.mission_service.execute("synthetic", PROTECTED_PROXY_AGENT_ID, {}).
Only a trusted local callback accepting one string is supported. An absent callback
denies delivery. Do not provide a logging callback or a remote transport.

MissionService establishes the local CLI principal, registers the run and grants
privacy:restore through host policy. The model gateway admits only the built-in
protected agent's exact INTERNAL three-message fixture, purpose and model.
No user-supplied prompt, external inference, tool or general restoration interface is supported.

## Scope lifecycle and evidence

After admission the gateway creates one scope for the run, bounded by the remaining
mission and model budget. It attaches the scope to the active run. All three messages
use the same SDK engine. HMAC-SHA256 identifiers use 128 bits and exact typed values.
AES-256-GCM uses an independent key, fresh nonce and authenticated scope, ID and type.
On failure the SDK rolls back the current operation. MissionService releases the entire
store in finally, including on denial, cancellation, timeout and exceptions.
Close, revoke and expiry are terminal for retained references. Expiry is checked on access.

Before dispatch the gateway verifies the SDK result type, reversible mode, scope identity,
policy and version, expected recognizers and both completion sets, residual success, text
format, UTF-8 SHA-256 and issued token syntax. It checks destination and budget again.
The receiver must return exactly the single issued email marker from the system message.
The gateway keeps that marker pending on the run and substitutes a fixed confirmation
in agent output. Other output fails validation.

## Restoration authorization and threats

After successful host evaluation the gate resolves the active run and compares its
principal, mission, agent, run, grant, current policy, scope object and pending output.
The only purpose is local-synthetic-result and the recipient must be the identical
host callback. The gate checks limits, cancellation and scope usability before decryption
and again immediately before delivery. Caller claims alone cannot authorize delivery.

An untrusted endpoint may replay or modify markers. Only the approved marker can pass.
A compromised host, hostile Python code, memory inspection, or a misconfigured trusted
sink is outside the boundary. Evidence digests bind bytes, without authenticating an
untrusted SDK. Keep callbacks, results and stores out of generic serializers. Python
does not guarantee key zeroization. Deadlines are cooperative. The [architecture decision](../architecture/F1_B2_ACCEPTANCE.md) covers only this synthetic preview.
