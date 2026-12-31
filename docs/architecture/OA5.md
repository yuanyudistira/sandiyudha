# OA5 · Local intake and reviewed projection

## Decision and gates before development

Use a bounded local recognizer and existing LAB-1 policy. Keep the approved OA-R1 exact-text adapter and host admission intact. The new path ends at an offline authorization check. The preview is a proposed request for review. It confers no network or execution capability. No API keys, automatic retries or tool selection.

Freeze at least 150 independent synthetic cases before scoring. Measure all cases, including refusals, failures and unattempted cases. Require at least 95% recall over critical labels and 90% exact task acceptance across the complete suite. A correct rejection counts only for a labelled rejection. Report separate coverage for valid tasks. Require zero prohibited disclosures, fabricated approvals, unauthorized network requests and unauthorized tool invocations. A separate paid evaluation requires approval of policy, corpus, destination and budget. Offline measurements cannot establish model quality.

## Trust boundaries

```mermaid
flowchart LR
  A[Untrusted local text] --> B[Grounded facts and LAB-1]
  B --> C[SDK original check]
  C --> D[Closed projection and classification]
  D --> E[SDK payload check]
  E --> F[Preview and explicit approval]
  F --> G[Single attempt offline validation]
  G --> H[Disabled external admission]
  I[Synthetic model response fixture] --> J[Schema and grounding checks]
  J --> K[Advisory output only]
```

The recognizer preserves source spans locally, flags ambiguous or conflicting facts and rejects unsupported intents. Original prose, spans, identifiers and unknown fragments stay out of the projection. A clean SDK verdict is necessary but insufficient. Only host-derived bounded fields and policy findings enter the preview. The projection can still disclose meaning and requires independent review. A user assertion alone cannot establish provenance.

The session owns a single current preview. Bind the entire serialized request, metadata, source revision, model, endpoint, policy, estimate, expiration and random session identity. Recheck the source and context on use. Invalidate on edit, cancellation, replacement, failed verification or session close. Consume before any future effect. Reject stale, copied, replayed and foreign authorizations. Keep inputs, drafts and authorization state in memory. Evidence contains counts and codes only.

An untrusted response may include invented facts, instructions or false consent. Require grounded references, unchanged local risk and disposition, supported clarification fields and a constrained advisory draft. Reject malformed records and unexpected fields. A model can propose phrasing but has no approval authority. A future transport must reuse MissionService, the approved gateway, observer, SDK protection, budget and output validation under a separately reviewed policy.
