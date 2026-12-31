# F3-C connected assistant

**Accepted within the [F3–F5 R2 synthetic scope](../architecture/F3_F5_ACCEPTANCE.md).** The five read-only feeds and identities remain simulated. Each specialist runs with its own host-bound source grant. Live provider access requires a separate decision.

The original milestone record follows.

Parent 4fcfc75854fd109bb8c8c75ecb09c220047158dc. Each synthetic source has its own built-in agent, capability and fixed dataset. MissionService, AgentRegistry, Policy and MockToolDispatcher enforce the host grants and run budget. Every read returns at most two rows, at most two pages per mission, and only the next offset is eligible. A fresh connector is constructed for each mission. The operator receives source IDs and fixed advisory projections. Revocation ends the feed. Treat all rows as untrusted and validate exact field types, source identity and allowed vocabulary before projection. Raw messages, body text and credentials are excluded.

## Security and evaluation

Deny wrong scope, replayed cursors, malformed rows, attempted writes, audit leakage and cancelled or revoked reads. Require all five agents to produce the expected independent projections, zero unauthorized effects and identical repeat results. A single malformed page must suppress the entire outcome. Read access grants no approval. These sources are SIMULATED.

| Source | Future minimum scope and restrictions |
|---|---|
| Email | Delegated mailbox metadata only. No attachments or sending. |
| Calendar | Meeting metadata for the selected calendar. No invite changes. |
| Approval | Selected queue and request facts. No decisions or execution. |
| Message Center | Tenant notice summaries only. No administration. |
| Security | Alert metadata only. No device or remediation permissions. |

Future activation requires separate provider authentication and authorization, tenant and audience checks, destination allowlisting, independently qualified credential custody, short-lived tokens, revocation with in-flight cancellation and metadata-only audit. Validate each page and enforce retention and deletion. No live connector is configured. F2.1 and F2.2 stay deferred. Only bounded in-memory lookup of packaged synthetic records is necessary.
