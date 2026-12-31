# Sections 5–8 · technical compliance and evidence

Source names below are relative to src/sandiyudha/operational unless explicitly prefixed. Each PR is evaluated at its head in [the status ledger](../OA9_STATUS.md). IMPLEMENTED_GATED means a limited implementation exists. It does not mean operational completion. Every unverified or missing control below blocks activation.

## §5 · personal pilot · #18

| Obligation | Implementation and evidence | Remaining gate |
|---|---|---|
| 5.1 single synthetic scope and local authority | inference.project verifies the frozen corpus and selects A01–05 only. Historical modes retain their entry points. The model can propose one constrained question. | Independent labels. No general free-form evaluation. |
| 5.2 host integration, single use | ops/oa/launch.py attaches Pilot to Desk. panel.panel → pilot_panel.show → Pilot.prepare/run → Rehearsal.dispatch/_consume. Desk and connection revision, session, exact preview, user confirmation, expiry and lock. | Session principal and credential-generation enrollment, authenticated one-run authorization across restarts. No independent activation switch in Settings. |
| 5.2 gateway and observation | ops/oa/pilot.py uses probe.spawn/start, observation.start_observer and release, one proxy child per attempt, stdin envelope, limited ASGI ingress, observer lease, cancellation and cleanup. Loopback 127.0.0.1:4000. | No cloud enrollment. Independent egress, child integrity, complete startup-to-exit observation and observer-loss during actual dispatch not qualified. Sampling can miss connections. Key prompt currently per online attempt. Cancel cannot retract bytes. |
| 5.3 privacy, evidence and wire | inference.project inspects source and full canonical body with pinned SDK. Local intake spans, outbound IDs, missing facts and deterministic constraints. ops/oa/transport.Transport.install validates model and normalized content then rebuilds exact JSON bytes. Pilot.exchange validates loopback alias and usage. inference.validate checks grounded output and SDK. | No independent upstream TLS capture, full uncertainty representation or independent provider response evaluation. Fixed clarification grammar limits usefulness. |
| 5.4 budgets | Five unique rows, 2,000 micro-USD reservation each, 512 output, 20s transport, 25s consume deadline, 120s preview. No automatic retry. Unknown outcomes retained. | No provider billing evidence, durable reconciliation, absolute socket cancellation or restart-safe external supervision. |
| 5.5 operator | Offline checkout with installed proxy and client, Start-Assistant.ps1 -Mode Offline, Pilot sintetis, A01, Pratinjau, Izinkan sekali. ops/oa/pilot_check.py used real Tk and LiteLLM on Windows. Disabled cloud attempt, simulated draft, stale clearing and stop passed. | Local status only. 900/180 token values are fixtures. No live offer in accepted main. |
| 5.6 evaluation | 25 targeted tests including intake and three operator denials. Frozen 12 rows, five SDK projection/output pairs, seven manifest exclusions, one local end-to-end A01 case. | No external attempts or quality score. Require blinded review of all labels, privacy, unauthorized network and false approvals before considering ACT-A. |

## §6 · vault · #19

| Obligation | Implementation and evidence | Remaining gate |
|---|---|---|
| 6.1 minimum dependency | [Native ADR](https://github.com/yuanyudistira/sandiyudha/blob/c10195f6dcf6b4984c5d11eb0f3be1f89133444a/docs/reviews/oa9/OA9_B_VAULT.md). Request permission to rely solely on current-user generic Credential Manager records containing user-DPAPI protected binding, metadata and small secret. | Scope excludes any filesystem vault, database, OAuth cache, profile ACL, Track A changes or real key. No permission implied. |
| 6.2 contract | Settings → Connections.native_action → windows_store.Vault.current/rotate/lease/check/delete → vault_lab.Native. Synthetic personal profile only, DPAPI user binding, one-time 30s lease, generation and random tag, no fallback. | Synthetic check consumes bytes internally. No authorized real connector lease delivery. Same-user code, memory, rollback and crash dumps remain risks. |
| 6.3 recovery | Single authenticated record eliminates a distinct metadata commit. Pre-write error retains old record. Post-write exception requires reopening the authenticated generation. Never retry automatically. Native test exercised both outcomes. | Process-wide lock only within one Vault instance. No cross-process serialization or power-loss guarantee. No automatic deletion of unauthenticated data. |
| 6.4 qualification | ops/oa/windows_store_check.py passed Windows fresh process, rotation, fault injection, tamper and deletion. Native step passed both Windows CI interpreters, Linux excluded by platform. | Wrong-account native test and whole-application failure recovery unresolved. No real keys. |

## §7 · Office · #20

| Obligation | Implementation and evidence | Remaining gate |
|---|---|---|
| 7.1 identity | Connections.mailbox → office_lab.Office.perform → office_transport.public_client. Reviewed enrollment checked before client creation. Tenant-specific authority, no secret, MSAL interactive system browser, silent exact account, issuer/audience and /me checks. | Empty enrollment. PKCE negative smoke on MSAL 1.40.0. No successful real browser flow, independent redirect or identity-network proof. In-memory cache only. Encrypted persistence awaits cache scope. Logout does not revoke browser SSO. |
| 7.2 operations | office_transport.read uses HTTPS GET /v1.0/me (User.Read), inbox list and selected message (Mail.Read), two pages of 20, text only, 32 KiB body, 128 KiB response, no attachments, external links or redirects. | Fixture pagination subset only. No live mailbox, broader searches, calendars or admin permissions. Mail has no model egress grant. |
| 7.3 workspace | Settings synthetic inbox and local message selection, disconnect, reauth handling, fixed profile, cancellation checks. | No usable live profile or independently qualified concurrent refresh, revocation or browser cancellation. |
| 7.4 qualification | 21 targeted tests with previous Graph tests. Injected constructor clients rejected, malformed scope, tenant, stale handles, oversize, 401/403/429 and unsafe content cases. | Seed disposable tenant only after consent, containment and cache review. No ACT-C request. |

## §8 · enterprise and Kiro

| Obligation | Implementation and evidence | Remaining gate |
|---|---|---|
| 8.1 endpoint and principal | #21 Connections.enterprise → enterprise_transport.Enterprise.dispatch → exchange. Empty registry. TLS verification and cert pin before credential release, network recheck and synthetic session attestation contract. No fallback. | Real host-network evidence and credential producers absent. Need office-approved endpoint, attestation, processing terms and policy resolution. Existing enterprise preflight stays blocked. Response is quarantined. |
| 8.1 qualification | 20 tests and ops/oa/tls_check.py on Windows. Loopback TLS GET/POST success, untrusted CA, wrong pin and redirect denied. Temporary fixture cert only. | No real DNS changes, expiry, VPN revocation, server or independent egress test. |
| 8.1 separate admin profile | [Graph operation matrix](https://github.com/yuanyudistira/sandiyudha/blob/7440088e51be28a36d644b91d4cccb73958f4b3a/docs/reviews/oa9/OA9_D_ENTERPRISE.md). admin_request constructs three exact GET contracts only. | Admin credential, roles, consent and actual transport NOT_STARTED. No writes. |
| 8.2 governed adapter | #22 delegation.Delegation.approve/simulate and kiro.contract/simulate, fixed task, no tools, ticket, fresh root, filtered environment, output cap, stop and metadata. tests/unit/test_oa9_kiro_process.py runs Python children only. | BLOCKED. Prior inventory 3.14.0 does not verify executable hash, isolated identity, MCP state or descendants. No Kiro invocation. |

### D2 remediation proposal

Use a disposable VM with no shared host folders, clipboard or inherited accounts. Preinstall and hash-pin the reviewed CLI offline. Use a fresh standard profile, empty MCP configuration and no tools. Require an independent guest broker to bind a single F2-C ticket to one fixture digest, executable, working directory, time limit and approved network policy. Launch the child suspended, assign a non-breakaway Windows Job Object with kill-on-close before resuming, monitor descendants and independently enforce network and filesystem boundaries. Verify inherited-secret canaries, disallowed egress and writes, nested child shutdown, reparse traversal, output limits, timeout and lost observer using benign test programs. Require independent evidence before a separate one-fixture ACT-D2 request. No such VM or containment was provisioned on the laptop.
