# Milestone dependency matrix

An independent review and explicit Product Owner decision are required at every expansion. A proposal may proceed only inside its approved boundary. [Current authorization](../DEVELOPMENT_STATUS.md) takes precedence over planning.

| Scope | Minimum evidence or prerequisite | Stop boundary |
|---|---|---|
| F3-A | Fixed synthetic fixtures and example policy, bounded deterministic local CLI, in-memory state, no grants, negative controls and human evaluation. | No real input, storage dependency, inference, credentials, connector or action. No F1-B2 scope transfer. |
| F3-B preparation | Restricted synthetic evaluation design can use the same boundary as F3-A. | No model execution under this decision. Actual inference requires approved local model provenance, resource limits, gateway, privacy and isolation tests, offline confinement and zero fallback. |
| F3-C | Separate authorization per read-only connector, scoped identity, revocation, credential custody where needed, destination confinement, data minimization, retention and qualified storage where used. | No implicit write authority. F2-D1 remains blocked. |
| F3-D | Approved source path, scheduling eligibility, occurrence identity, cancellation, recovery, qualified persistence if used and authorized notification destinations. | Scheduling never supplies approval or delegation. |
| F2.1 / F2.2 | Source authorization, provenance, tenant and retrieval boundaries, deletion and storage controls before indexing. Research additionally requires citation verification, injection resistance and bounded egress. | Retrieved content cannot grant capabilities. |
| F3.5 | Threat model, opt-in private ingress, valid HTTPS, session authentication, rate limits, payload-free audit, device/session revocation and kill switch. Verify unauthorized access denial, lost-device response, offline recovery and no public endpoint. | Remote approvals require separate authorization and binding. |
| F4 | Trusted package and update provenance, version isolation, local security review, clean-device pilot, install, uninstall and rollback proof. | Packaging does not qualify another platform. |
| Delegation and F5+ | Separately approved bounded actions, credential protection, explicit human authority, fresh policy checks and effect reconciliation. Collaboration requires authenticated peers, least privilege, traceable handoffs and operational acceptance. | No unattended privileged effects or automatic production release. |

F3-A and restricted F3-B preparation have no dependency on unrelated unfinished platform work while they remain independent of unqualified storage, credential custody, external connections and real organizational data. Introducing any such dependency reopens review.

Windows enforcement requires the [security evidence](../security/F2_D0_RISK_REGISTER.md) and [resume decisions](../security/F2_D0_RESUME_CHECKLIST.md). Any production scope additionally requires explicit data authorization, operational and security acceptance, rollback and a separate activation decision.
