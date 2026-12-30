"""Append-only scheduling metadata. Every row is bound into the host audit chain."""

from dataclasses import dataclass
from threading import Event
from uuid import uuid4

DDL = (
    """CREATE TABLE schedules(
 seq INTEGER UNIQUE NOT NULL REFERENCES audit, id TEXT NOT NULL, revision INTEGER NOT NULL,
 agent TEXT NOT NULL,principal TEXT NOT NULL,profile TEXT NOT NULL,kind TEXT NOT NULL,
 anchor TEXT NOT NULL,seconds INTEGER NOT NULL,days INTEGER NOT NULL,zone TEXT NOT NULL,
 missed TEXT NOT NULL,enabled INTEGER NOT NULL, PRIMARY KEY(id,revision))""",
    """CREATE TABLE occurrences(
 seq INTEGER UNIQUE NOT NULL REFERENCES audit,id TEXT PRIMARY KEY NOT NULL,
 schedule TEXT NOT NULL,revision INTEGER NOT NULL,first_due TEXT NOT NULL,due TEXT NOT NULL,
 following TEXT,key TEXT NOT NULL UNIQUE,initial TEXT NOT NULL,
 FOREIGN KEY(schedule,revision) REFERENCES schedules(id,revision),
 UNIQUE(schedule,revision,due))""",
    """CREATE TABLE steps(
 seq INTEGER PRIMARY KEY REFERENCES audit, occurrence TEXT NOT NULL REFERENCES occurrences,
 state TEXT NOT NULL,owner TEXT,mission TEXT UNIQUE REFERENCES missions,until_time TEXT,
 UNIQUE(occurrence,state))""",
    "CREATE INDEX occurrence_order ON occurrences(schedule,seq)",
    """CREATE VIEW queue AS SELECT o.*,COALESCE(t.state,o.initial) AS state,t.owner,t.until_time,
 l.mission FROM occurrences o LEFT JOIN steps t ON t.seq=(
 SELECT max(seq) FROM steps WHERE occurrence=o.id)
 LEFT JOIN steps l ON l.occurrence=o.id AND l.state='ADMITTED'""",
    """CREATE VIEW definitions AS SELECT s.*,
 CASE WHEN o.id IS NULL THEN s.anchor ELSE o.following END AS next_due
 FROM schedules s LEFT JOIN occurrences o ON o.seq=(
 SELECT max(seq) FROM occurrences WHERE schedule=s.id)
 WHERE s.revision=(SELECT max(revision) FROM schedules WHERE id=s.id)""",
)


@dataclass(frozen=True)
class Reservation:
    occurrence: str
    owner: str
    agent: str
    key: str


def evidence(db):
    """Return typed row bindings indexed by the event that created each row."""
    from sandiyudha.knowledge.durable import StorageError

    result = {}
    for name, query in (
        ("proposal", "SELECT * FROM proposals"),
        ("approval", "SELECT * FROM approval_events"),
        ("definition", "SELECT * FROM schedules"),
        ("occurrence", "SELECT * FROM occurrences"),
        ("step", "SELECT * FROM steps"),
    ):
        for seq, *values in db.execute(query):
            if seq in result or any(type(v) not in (int, str, type(None)) for v in values):
                raise StorageError("STORAGE_INTEGRITY")
            result[seq] = (name, values)
    return result


class StopNotice(Event):
    """The signal handler writes only an irreversible flag, never the Event lock."""

    interrupted = False

    def notify(self, *_):
        self.interrupted = True

    def is_set(self):
        return self.interrupted or super().is_set()

    def wait(self, timeout=None):
        return self.is_set() or super().wait(timeout) or self.is_set()


class ScheduleJournal:
    def __init__(self, repo):
        self.repo = repo
        self.owner = uuid4().hex
        self.stopping = StopNotice()
        self.eligible_at_admission = None

    def definition(self, kind, values):
        seq = self.repo._append(None, kind, metadata=("definition", values))
        self.repo._db.execute(
            "INSERT INTO schedules VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (seq, *values)
        )

    def occurrence(self, sid, revision, first, due, following, skipped):
        values = (
            uuid4().hex,
            sid,
            revision,
            first,
            due,
            following,
            uuid4().hex,
            "SKIPPED" if skipped else "PENDING",
        )
        seq = self.repo._append(
            None,
            "OCCURRENCE_SKIPPED" if skipped else "OCCURRENCE_DUE",
            metadata=("occurrence", values),
        )
        self.repo._db.execute("INSERT INTO occurrences VALUES(?,?,?,?,?,?,?,?,?)", (seq, *values))

    def step(self, oid, state, *, mission=None, until=None, at=None):
        from sandiyudha.knowledge.durable import StorageError

        db = self.repo._db
        row = db.execute("SELECT state FROM queue WHERE id=?", (oid,)).fetchone()
        legal = {
            "PENDING": {"RESERVED", "CANCELLED", "DEFERRED", "SKIPPED"},
            "DEFERRED": {"RESERVED", "CANCELLED", "SKIPPED"},
            "RESERVED": {"ADMITTED", "DENIED", "RECOVERY_REQUIRED", "CANCELLED"},
            "ADMITTED": {"INTERRUPTED", "COMPLETED"},
        }
        if not row or state not in legal.get(row[0], ()):
            raise StorageError("INVALID_OCCURRENCE_TRANSITION")
        values = (oid, state, self.owner, mission, until)
        seq = self.repo._append(None, "OCCURRENCE_" + state, at, metadata=("step", values))
        db.execute("INSERT INTO steps VALUES(?,?,?,?,?,?)", (seq, *values))

    def validate(self, claim, key, agent, principal, profile):
        from sandiyudha.knowledge.durable import StorageError

        if claim is None:
            if self.repo._db.execute("SELECT 1 FROM occurrences WHERE key=?", (key,)).fetchone():
                raise StorageError("RESERVED_KEY")
            return True
        row = self.repo._db.execute(
            """SELECT q.id,q.owner,d.agent,d.principal,d.profile,q.state,q.due,q.following,d.missed
          FROM queue q JOIN definitions d ON d.id=q.schedule AND d.revision=q.revision
          WHERE q.key=? AND d.enabled=1""",
            (key,),
        ).fetchone()
        if (
            self.stopping.is_set()
            or claim.owner != self.owner
            or claim.key != key
            or not row
            or row[:6] != (claim.occurrence, self.owner, agent, principal, profile, "RESERVED")
        ):
            raise StorageError("STALE_RESERVATION")
        try:
            eligible = self.eligible_at_admission(*row[6:]) if self.eligible_at_admission else False
        except Exception:
            # A broken trusted clock supplies no authority. Never export its error.
            eligible = False
        if not eligible:
            self.step(claim.occurrence, "DENIED")
        return eligible

    def terminal(self, mission, status, at):
        row = self.repo._db.execute(
            "SELECT occurrence FROM steps WHERE mission=?", (mission,)
        ).fetchone()
        if row:
            self.step(row[0], "INTERRUPTED" if status == "INTERRUPTED" else "COMPLETED", at=at)

    def recover(self):
        db = self.repo._db
        # Committed links always share a transaction with mission admission.
        for (oid,) in db.execute("SELECT id FROM queue WHERE state='RESERVED'").fetchall():
            self.step(oid, "RECOVERY_REQUIRED")
            self.repo._append(None, "SCHEDULER_RECONCILED")
