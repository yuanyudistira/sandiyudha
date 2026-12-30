"""Approval ledger. All writes share the repository transaction and audit head."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sandiyudha.contracts.approval import ACTOR, Grant, Proposal, Review

DDL = (
    """CREATE TABLE proposals(seq INTEGER PRIMARY KEY REFERENCES audit,
 id TEXT UNIQUE NOT NULL,parent TEXT UNIQUE NOT NULL REFERENCES missions,
 origin TEXT UNIQUE NOT NULL REFERENCES attempts,occurrence TEXT UNIQUE REFERENCES occurrences,
 target TEXT NOT NULL,recipient TEXT NOT NULL,minutes INTEGER NOT NULL,
 created TEXT NOT NULL,expires TEXT NOT NULL,canonical TEXT NOT NULL)""",
    """CREATE TABLE approval_events(seq INTEGER PRIMARY KEY REFERENCES audit,
 proposal TEXT NOT NULL REFERENCES proposals(id),actor TEXT NOT NULL,binding TEXT NOT NULL,
 consumed_run TEXT UNIQUE REFERENCES attempts)""",
    "CREATE UNIQUE INDEX one_claim ON approval_events(proposal) WHERE consumed_run IS NOT NULL",
    "CREATE INDEX proposal_events ON approval_events(proposal,seq)",
)

LIFECYCLE = {
    "APPROVAL_REQUIRED": "PENDING",
    "APPROVAL_GRANTED": "APPROVED",
    "APPROVAL_REJECTED": "REJECTED",
    "APPROVAL_REVOKED": "REVOKED",
    "APPROVAL_EXPIRED": "EXPIRED",
    "APPROVAL_CONSUMED": "CONSUMED",
}
OUTCOMES = {
    "ACTION_STARTED": "STARTED",
    "ACTION_COMPLETED": "COMPLETED",
    "ACTION_FAILED": "FAILED_WITH_NO_EFFECT",
    "ACTION_UNCERTAIN": "UNCERTAIN",
}
OPEN = ("PENDING", "APPROVED")


class ApprovalLedger:
    def __init__(self, repo):
        self.repo = repo
        self.clock = lambda: datetime.now(UTC)

    @property
    def db(self):
        return self.repo._db

    def record(self, p, kind, run=None, at=None):
        values = (p.id, ACTOR, p.digest, run)
        seq = self.repo._append(None, kind, at, metadata=("approval", values))
        self.db.execute("INSERT INTO approval_events VALUES(?,?,?,?,?)", (seq, *values))

    def view(self, pid):
        from sandiyudha.knowledge.durable import StorageError

        row = self.db.execute("SELECT * FROM proposals WHERE id=?", (pid,)).fetchone()
        if not row:
            raise StorageError("UNKNOWN_PROPOSAL")
        _, pid, parent, origin, occ, target, recipient, minutes, created, expires, canonical = row
        p = Proposal(pid, parent, origin, occ, Grant(target, recipient, minutes), created, expires)
        if p.canonical() != canonical:
            raise StorageError("INVALID_BINDING")
        state, outcome, run = None, "NOT_ATTEMPTED", None
        for kind, digest, execution in self.db.execute(
            """SELECT kind,binding,consumed_run
            FROM approval_events JOIN audit USING(seq) WHERE proposal=? ORDER BY seq""",
            (pid,),
        ):
            if digest != p.digest:
                raise StorageError("INVALID_BINDING")
            state = LIFECYCLE.get(kind, state)
            outcome = OUTCOMES.get(kind, outcome)
            run = execution or run
        if not state:
            raise StorageError("INVALID_BINDING")
        return Review(p, state, outcome, run)

    def source_valid(self, p):
        if p.occurrence is None:
            return True
        return bool(
            self.db.execute(
                """SELECT 1 FROM queue q JOIN definitions d
          ON q.schedule=d.id AND q.revision=d.revision WHERE q.id=? AND q.mission=?
          AND d.enabled=1""",
                (p.occurrence, p.parent),
            ).fetchone()
        )

    def observe(self):
        """Persist the high-water mark. Rollback invalidates all outstanding authority."""
        try:
            value = self.clock()
            if (
                type(value) is not datetime
                or value.tzinfo is None
                or not 2000 <= value.year <= 2199
            ):
                raise ValueError
            now = value.astimezone(UTC)
        except Exception:
            self.repo._append(None, "APPROVAL_CLOCK_DENIED")
            return None
        previous = self.db.execute(
            "SELECT max(at) FROM audit WHERE kind='APPROVAL_CLOCK'"
        ).fetchone()[0]
        stamp = now.isoformat()
        rollback = previous and stamp < previous
        if rollback:
            self.repo._append(None, "APPROVAL_ROLLBACK")
        else:
            self.repo._append(None, "APPROVAL_CLOCK", stamp)
        for (pid,) in self.db.execute("SELECT id FROM proposals").fetchall():
            v = self.view(pid)
            if v.state in OPEN:
                if rollback or stamp >= v.proposal.expires:
                    self.record(v.proposal, "APPROVAL_EXPIRED", at=stamp)
                elif not self.source_valid(v.proposal):
                    self.record(v.proposal, "APPROVAL_REVOKED", at=stamp)
        return None if rollback else now

    def propose(self, run, action):
        now = self.observe()
        if (
            now is None
            or sum(
                self.view(pid).state in OPEN
                for (pid,) in self.db.execute("SELECT id FROM proposals")
            )
            >= 64
        ):
            return False
        parent, occ = self.db.execute(
            """SELECT a.mission,q.id FROM attempts a
          LEFT JOIN queue q ON a.mission=q.mission WHERE a.run=?""",
            (run,),
        ).fetchone()
        p = Proposal(
            uuid4().hex,
            parent,
            run,
            occ,
            action,
            now.isoformat(),
            (now + timedelta(minutes=15)).isoformat(),
        )
        if not self.source_valid(p):
            return False
        values = (
            p.id,
            parent,
            run,
            occ,
            action.target,
            action.recipient,
            action.minutes,
            p.created,
            p.expires,
            p.canonical(),
        )
        seq = self.repo._append(None, "ACTION_PROPOSED", p.created, metadata=("proposal", values))
        self.db.execute("INSERT INTO proposals VALUES(?,?,?,?,?,?,?,?,?,?,?)", (seq, *values))
        self.record(p, "APPROVAL_REQUIRED", at=p.created)
        return True

    def for_run(self, run):
        row = self.db.execute(
            "SELECT proposal FROM approval_events WHERE consumed_run=?", (run,)
        ).fetchone()
        return self.view(row[0]) if row else None

    def reconcile(self, run):
        view = self.for_run(run)
        if view and view.outcome == "STARTED":
            self.record(view.proposal, "ACTION_UNCERTAIN")
