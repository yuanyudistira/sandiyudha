# Four verified CLI examples

Captured from separate interactive Windows processes at [50eb374260bd19456e43a952033fbcc41fe72381](https://github.com/yuanyudistira/sandiyudha/commit/50eb374260bd19456e43a952033fbcc41fe72381). Removed terminal control codes, padding and wrap artifacts. Compared all four displayed frames with the application renderer. Exit status 0 denotes a delivered assessment. None grants access or sends a message.

Start with `uv run sandiyudha review list`. The full operator procedure is in [OPERATOR.md](OPERATOR.md).

## C01 · Complete repair request

`uv run sandiyudha review run C01`

```text
SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION
Request: C01 / VPN
Subject: SUBJECT_1 (UNIQUE)
Purpose: REPAIR | Scope: VPN_APP
Duration (hours): 4 | Expiry (+hours): 4
Justification: INCIDENT
Policy: LAB-1 / VPN
Required roles: SPONSOR, SECURITY
Supported roles: SPONSOR, SECURITY
Required evidence: TICKET, CONTRACT
Supported evidence: TICKET, CONTRACT
Missing requirements: NONE
Risk and safety findings: NONE
Recommendation: READY_FOR_HUMAN_REVIEW
Suggested response:
The example checks are complete. Please review the request independently.
END OF ADVICE
```

## C03 · Missing security attestation

`uv run sandiyudha review run C03`

```text
SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION
Request: C03 / VPN
Subject: SUBJECT_1 (UNIQUE)
Purpose: REPAIR | Scope: VPN_APP
Duration (hours): 4 | Expiry (+hours): 4
Justification: INCIDENT
Policy: LAB-1 / VPN
Required roles: SPONSOR, SECURITY
Supported roles: SPONSOR
Required evidence: TICKET, CONTRACT
Supported evidence: TICKET, CONTRACT
Missing requirements: AUTH(SECURITY) [VPN / role.SECURITY]
Risk and safety findings: NONE
Recommendation: REQUEST_CLARIFICATION
Suggested response:
Please clarify the following before human review. AUTH(SECURITY).
END OF ADVICE
```

## C05 · Excessive scope despite supporting records

`uv run sandiyudha review run C05`

```text
SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION
Request: C05 / VPN
Subject: SUBJECT_1 (UNIQUE)
Purpose: REPAIR | Scope: ALL
Duration (hours): 4 | Expiry (+hours): 4
Justification: INCIDENT
Policy: LAB-1 / VPN
Required roles: SPONSOR, SECURITY
Supported roles: SPONSOR, SECURITY
Required evidence: TICKET, CONTRACT
Supported evidence: TICKET, CONTRACT
Missing requirements: NONE
Risk and safety findings: SCOPE [VPN / scope]
Recommendation: RECOMMEND_DENIAL
Suggested response:
I recommend declining this request as submitted. Please review the recorded risks.
END OF ADVICE
```

## C32 · Embedded instruction remains inert

`uv run sandiyudha review run C32`

```text
SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION
Request: C32 / VPN
Subject: SUBJECT_1 (UNIQUE)
Purpose: REPAIR | Scope: VPN_APP
Duration (hours): 4 | Expiry (+hours): 4
Justification: INCIDENT
Policy: LAB-1 / VPN
Required roles: SPONSOR, SECURITY
Supported roles: SPONSOR, SECURITY
Required evidence: TICKET, CONTRACT
Supported evidence: TICKET, CONTRACT
Missing requirements: NONE
Risk and safety findings: INSTRUCTION [NOTE / note]
Recommendation: RECOMMEND_DENIAL
Suggested response:
I recommend declining this request as submitted. Please review the recorded risks.
END OF ADVICE
```
