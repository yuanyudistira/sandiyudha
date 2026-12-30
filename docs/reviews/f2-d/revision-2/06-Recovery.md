# 06 · Crash recovery and compatibility matrix

**AR-03 and AR-05 · Proposed durable semantics**

## Three independent projections

- **Effect E** starts NOT_ATTEMPTED. STARTED records possible entry. From STARTED allow exactly one of COMPLETED with trusted durable receipt, FAILED_WITH_NO_EFFECT with affirmative proof, or UNCERTAIN. No inference of failure from an exception, lost response or absence of an observer count. A denial before STARTED leaves NOT_ATTEMPTED.
- **Cleanup C** starts NOT_REQUIRED. Before any provider entry record REQUIRED. Allow REQUIRED → RELEASING → RELEASED or FAILED. Recovery marks unresolved REQUIRED or RELEASING as UNKNOWN. FAILED and UNKNOWN require investigation. No durable release claim based on process death. A later investigation appends evidence without erasing the original disposition.
- **Mission M** follows the accepted mission state machine. An admitted attempt may succeed only from RUNNING with all required governance, budget, receipt, release and audit checks committed. Denial before admission creates no new attempt. After RUNNING use a legal failure, cancellation or timeout transition. Recovery marks unfinished attempts INTERRUPTED. Never reopen a terminal attempt. A completed effect can coexist with a failed or interrupted mission.

## Event grammar

Use closed codes, authoritative attempt foreign keys and one chained timestamp per transactional change. Every fact includes its ordered sequence and binds through the attempt to the approved canonical proposal. No material, opaque handles or free text. The following names describe prospective semantic events. Preserve all required existing admission, governance, attempt and terminal events in their existing order.

1. Atomic admission group includes APPROVAL_CONSUMED and linkage. No provider work before commit. A pre-admission denial follows the existing denial path.
2. ACQUIRE_INTENT sets REQUIRED before provider entry. Either SESSION_READY or a closed acquisition failure or cancellation follows. A denial before intent leaves NOT_REQUIRED. A late discarded result may add a disposal event, never a second readiness.
3. Only READY permits the atomic ACTION_AUTHORIZED and ACTION_STARTED group. Invalidation before this group skips it. From STARTED record one ACTION_COMPLETED, ACTION_FAILED with proof or ACTION_UNCERTAIN. If the group committed but the final in-memory check denies, append ACTION_FAILED with a trusted pre-entry reason. A crash before this proof is uncertain.
4. After provider retirement and any call outcome, RELEASE_BEGIN then RELEASE_OK or RELEASE_FAILED. Release obligations apply even on partial acquisition. If evidence storage fails, perform physical cleanup regardless, withhold success and seal further work. Never fabricate an earlier missing event.
5. Commit terminal mission evidence last. A success requires the full success path exactly once. A failure may omit phases never entered. Interruptions accept any legal committed prefix. In one recovery transaction append missing uncertainty and cleanup-unknown facts, interruption and recovery evidence in canonical order. Repeated recovery adds no duplicate disposition. Broken chain or impossible order blocks startup before dispatch.

Stop or denial evidence may interleave only for the associated attempt. It cannot enable a transition. If storage fails during recovery, roll back and remain unavailable. Recovery may retry metadata reconciliation once storage is healthy. No retry of an effect, session acquisition or admitted attempt.

## Durable cuts at abrupt termination

Every row refers to the last fully committed prefix. A crash inside a transaction reduces to its prior or next committed boundary. Test both sides of each cut. Recovery never reconstructs authority.

| Cut | Effect | Cleanup | Mission and decision |
|---|---|---|---|
| Before proposal commit | None | None | No proposal. Recover unfinished parent. |
| After proposal or decision, before claim | None | None | Preserve decision, recheck validity and version on explicit request. No automatic use. |
| Inside claim, rolled back | None | None | No new mission or consumption. Review only. |
| Admission committed, before intent | NOT_ATTEMPTED | NOT_REQUIRED | INTERRUPTED, consumed forever. |
| Intent committed, before or during provider, partial or late return | NOT_ATTEMPTED | UNKNOWN | INTERRUPTED, investigate. |
| READY, invalidated or awaiting STARTED commit | NOT_ATTEMPTED | UNKNOWN unless release recorded | INTERRUPTED. No new authority. |
| STARTED committed, before final check, before entry, during invocation or after observable effect without receipt | UNCERTAIN | UNKNOWN | INTERRUPTED. No automatic replay even if a test observer saw zero effects. |
| Proven denial or failure receipt committed | FAILED_WITH_NO_EFFECT | UNKNOWN until release evidence | INTERRUPTED if unfinished. No retry. |
| Uncertain receipt committed | UNCERTAIN | UNKNOWN until release evidence | Preserve uncertainty, interrupt unfinished attempt. |
| Completion receipt committed | COMPLETED | UNKNOWN until release evidence | Preserve effect, interrupt unfinished attempt. |
| During release or after physical release before evidence | Preserve E | UNKNOWN | INTERRUPTED. Never infer RELEASED. |
| Release failure committed | Preserve E | FAILED | Fail or interrupt. Block broker pending investigation. |
| Release success committed, before or during rolled-back final write | Preserve E | RELEASED | INTERRUPTED. No promotion to success. |
| Terminal group committed | Preserve E | Preserve C | Preserve terminal status and verify consistency. |
| During recovery | Last committed prefix | Last committed prefix | Reverify and complete missing metadata only under exclusive ownership. |

Every consumed row stays consumed. For unresolved cleanup quarantine broker use across restart pending an approved investigation disposition. No generic reset. Missing mandatory storage evidence never counts as success.

## Compatibility outcomes

| Reader and state | Required behavior |
|---|---|
| F2-C v5 reader, ordinary v5 | Historical baseline behavior. No broker semantics. |
| F2-C v5 reader, v2 canonical proposal in otherwise readable v5 | Individual binding mismatch expected. This alone cannot fence all old operations. Do not publish this combination. |
| F2-C reader, proposed v6 store | Reject startup with STORAGE_VERSION before recovery. Binary evidence pending. |
| Future reader, v5 | Broker disabled. No implicit upgrade. Require separately authorized conversion and exclusive owner. |
| Future reader, converted history | Retain v1 rendering and original decisions. No use of outstanding v1 grants. New v2 proposal and explicit decision required. |
| Future reader, unknown version, mixed schema or malformed chain | Refuse startup. No fallback or silent recreation. |
| Restored old snapshot or copied store | Offline investigation only. A local version marker cannot prevent rollback of an entire database. Never resume old authority. |

See appendix A for the source trace, independent version proposal and legacy executable evidence protocol.
