# ACT-D1 v1 · BLOCKED

Desk snapshot → inherited preflight → one fixture exchange → fresh preflight → simulated status. Reserved .invalid fixture only. No enrollment, live transport, credentials or fallback. 15 Windows Python 3.12.13 tests passed including status, revocation, TLS indicator, network transition, timeout, stale evidence, cancellation and replay. No packet-level assertions.

AI team must provide reviewed service identity, exact HTTPS route, trusted CA, scoped principal, model, network attestation, synthetic classification, limits, retention and authenticated health contract. Require independent egress and certificate negative controls before a read-only pilot. Recheck at dispatch and suppress uncertain delivery. A VPN connection alone cannot satisfy admission.

ACT-D1-ADMIN is a separate hold. No administrative client, roles or scopes enrolled. Require separate disposable app, tenant, identity, per-operation review of Graph consent and roles, bounded GETs and evidence redaction. Do not reuse Office or gateway grants.

## R1 implementation and remaining gates

Connections.enterprise → Enterprise.dispatch → exchange. Empty enrollment, absent credential lease and trusted network producer. No enabled endpoint or external calls. Proposed session attestation checks certificate fingerprint after chain/hostname validation, exact service/principal, model and capabilities before the POST. This is a fixture contract pending AI team confirmation. Existing preflight still reports BLOCKED. Approval must explicitly reconcile that policy before enabling an enrollment. No credentials can be provisioned from UI. Output stays quarantined.

Windows ops/oa/tls_check.py ran with the existing SDK environment. Real HTTPS loopback GET and POST passed. Untrusted CA, incorrect certificate pin and redirect were rejected. Initial POST fixture did not consume the request body and Windows aborted the socket. Fixed fixture framing and retested. No trust-store changes. 20 unit tests passed. Live VPN, expiry, DNS revocation and independent egress remain unqualified.

### ACT-D1-ADMIN | separate disabled admin identity

admin_request accepts only exact delegated permission and admin profile. GET on https://graph.microsoft.com only. No app-only credentials or mutations. No consent granted. Tenant role checks, actual authorization, paging and live transport remain blocked.

| Operation | Path | Delegated minimum |
|---|---|---|
| [Service Health](https://learn.microsoft.com/en-us/graph/api/serviceannouncement-list-healthoverviews?view=graph-rest-1.0) | /v1.0/admin/serviceAnnouncement/healthOverviews | ServiceHealth.Read.All |
| [Message Center](https://learn.microsoft.com/en-us/graph/api/serviceannouncement-list-messages?view=graph-rest-1.0) | /v1.0/admin/serviceAnnouncement/messages | ServiceMessage.Read.All |
| [Conditional Access](https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies?view=graph-rest-1.0) | /v1.0/identity/conditionalAccess/policies | Policy.Read.All |
