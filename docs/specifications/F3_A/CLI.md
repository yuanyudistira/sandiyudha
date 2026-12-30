# Proposed CLI workflow

Design examples only. No command is implemented. Use a local, single-user interactive terminal. No frontend or clipboard integration.

1. `sandiyudha review list` prints reviewed IDs and short category labels only. Hide expected findings and outcomes. The operator sees the synthetic request card and example policy in the controlled evaluation materials.
2. `sandiyudha review run C03` selects and submits one case. No free text, stdin payload, files, JSON import, model selection, storage flags, defaults to another mode or batch execution.
3. Read the projected facts and gaps. Compare them with the original card. Copy only the suggested response manually if useful. No decision is sent or saved.

## Representative input card

```text
C03  Vendor VPN access   SUBJECT_1  UNIQUE
Purpose REPAIR    Scope VPN_APP    Requested hours 4    Expiry 4
Justification INCIDENT
Affirmed role SPONSOR
Matching evidence CONTRACT, TICKET
```

## Representative output

```text
SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION
C03  VPN  LAB-1  SUBJECT_1  UNIQUE
REPAIR  VPN_APP  4 hours  expiry +4 hours  INCIDENT
Required roles  SPONSOR, SECURITY
Supported roles  SPONSOR
Required evidence  TICKET, CONTRACT
Supported evidence  TICKET, CONTRACT
Missing authorization  AUTH(SECURITY)  [VPN / role.SECURITY]
Recommendation  REQUEST_CLARIFICATION
Suggested response
Please clarify the following before human review. AUTH(SECURITY).
END OF ADVICE
```

For C01 the same request includes matching SECURITY evidence. The result is READY_FOR_HUMAN_REVIEW and the draft asks for independent review. For C05 show SCOPE, RECOMMEND_DENIAL and the fixed denial draft. All statuses are advice.

## Delivery and errors

Dispatch the exact review grammar before generic argparse diagnostics can reflect tokens. Detect misplaced review commands with global options and reject them safely. Disable abbreviations for the review path. Never echo arguments on error. No prompt, logging of argv, verbose tracing or JSON dump. Require interactive output for assessments. Refuse redirected output before admission. Use fixed strings and closed labels only. Build a single bounded ASCII frame of at most 4096 bytes with the warning first and end marker last. Incomplete frames are unusable. Print absent facts as UNKNOWN. List each finding, its class and source. Display NONE for empty lists.

| Exit | Operator meaning |
|---|---|
| 0 | List delivered or complete advice displayed, including denial recommendations and OUT_OF_SCOPE. |
| 2 | INVALID_REVIEW_ARGUMENTS. Check syntax and case ID. |
| 1 | REVIEW_UNAVAILABLE. No usable assessment. Includes integrity, policy, timeout, output, noninteractive or internal failure. |
| 130 | REVIEW_INTERRUPTED. Discard any incomplete output. |

Write only the fixed error code to stderr when available. Never retry an interrupted display. The operator controls terminal history and manual copying. Neither is an authenticated approval channel.
