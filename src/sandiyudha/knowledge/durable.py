"""Single-owner metadata journal. Only the trusted host writes this repository."""

from __future__ import annotations

import json
import os
import sqlite3
import stat
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from threading import RLock
from typing import Protocol
from uuid import UUID

from sandiyudha.contracts.approval import AGENT
from sandiyudha.contracts.events import EventType
from sandiyudha.knowledge.approvals import DDL as APPROVAL_DDL
from sandiyudha.knowledge.approvals import ApprovalLedger
from sandiyudha.knowledge.scheduling import DDL, Reservation, ScheduleJournal, evidence


class StorageError(Exception):
    """Exceptions contain a fixed host code only."""


@dataclass(frozen=True)
class MissionRecord:
    mission_id: str
    run_id: str
    status: str
    delivery: str
    agent_id: str
    started: str
    ended: str | None


class MissionRepository(Protocol):
    def admit(
        self,
        mission_id: str,
        run_id: str,
        agent: str,
        principal: str,
        policy: str,
        profile: str,
        key: str,
        claim: Reservation | None = None,
        execution=None,
    ) -> None: ...
    def denied(self) -> None: ...
    def record(self, run_id: str, kind: EventType) -> None: ...
    def finish(self, run_id: str, status: str, *, proposal=None) -> bool | None: ...
    def list_missions(self) -> list[MissionRecord]: ...
    def show(self, mission_id: str) -> MissionRecord: ...
    def verify(self) -> bool: ...
    def close(self) -> None: ...


def default_directory() -> Path:
    if os.name == "nt":
        root = os.environ.get("LOCALAPPDATA")
        if not root:
            raise StorageError("STORAGE_PATH")
        return Path(root) / "SandiYudha"
    return Path.home() / ".local" / "state" / "sandiyudha"


def _now():
    return datetime.now(UTC).isoformat()


def _identifier(value):
    try:
        return type(value) is str and UUID(value).version == 4 and UUID(value).hex == value
    except ValueError:
        return False


def _directory(path):
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts or str(path).startswith(("//", "\\\\")):
        raise StorageError("STORAGE_PATH")
    for part in (*reversed(path.parents), path):
        if part.name.lower().startswith(("onedrive", "dropbox", "icloud", "google drive")):
            raise StorageError("STORAGE_PATH")
        if part.is_symlink() or (os.name == "nt" and part.is_junction()):
            raise StorageError("STORAGE_PATH")
        if (part / ".git").is_file() or (part / ".git" / "HEAD").is_file():
            raise StorageError("STORAGE_PATH")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    for p in (
        path,
        *(
            path / name
            for name in (
                "owner.lock",
                "runtime.sqlite3",
                "runtime.sqlite3-wal",
                "runtime.sqlite3-shm",
                "runtime.sqlite3-journal",
            )
        ),
    ):
        try:
            info = p.lstat()
        except FileNotFoundError:
            continue
        if (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (p != path and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1))
            or (os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077))
        ):
            raise StorageError("STORAGE_PATH")
    return path


def _claim(path):
    fd = os.open(path / "owner.lock", os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise StorageError("OWNER_BUSY") from None
    return fd


_SCHEMA = (
    "CREATE TABLE migrations(version INTEGER PRIMARY KEY, applied TEXT NOT NULL)",
    """CREATE TABLE missions(id TEXT PRIMARY KEY NOT NULL,agent TEXT NOT NULL,
       principal TEXT NOT NULL,policy TEXT NOT NULL,profile TEXT NOT NULL,status TEXT NOT NULL)""",
    """CREATE TABLE attempts(run TEXT PRIMARY KEY NOT NULL,mission TEXT NOT NULL
       REFERENCES missions,
       started TEXT NOT NULL,ended TEXT,status TEXT NOT NULL)""",
    "CREATE INDEX attempts_parent ON attempts(mission)",
    """CREATE TABLE transitions(seq INTEGER PRIMARY KEY,run TEXT NOT NULL REFERENCES attempts,
       previous TEXT,current TEXT NOT NULL,at TEXT NOT NULL,UNIQUE(run,current))""",
    """CREATE TABLE idempotency(key TEXT PRIMARY KEY NOT NULL,mission TEXT UNIQUE
       NOT NULL REFERENCES missions)""",
    """CREATE TABLE deliveries(run TEXT PRIMARY KEY NOT NULL REFERENCES attempts,
       status TEXT NOT NULL,at TEXT NOT NULL)""",
    """CREATE TABLE audit(seq INTEGER PRIMARY KEY,run TEXT REFERENCES attempts,kind TEXT NOT NULL,
       at TEXT NOT NULL,previous TEXT NOT NULL,digest TEXT NOT NULL)""",
    "CREATE INDEX audit_run ON audit(run,seq)",
    "CREATE TABLE head(singleton INTEGER PRIMARY KEY CHECK(singleton=1),seq INTEGER,digest TEXT)",
)
_V2 = "CREATE INDEX unfinished ON attempts(ended)"
_BINDING = """SELECT m.id,m.agent,m.principal,m.policy,m.profile,i.key,a.started
 FROM attempts a JOIN missions m ON a.mission=m.id JOIN idempotency i ON i.mission=m.id
 WHERE a.run=?"""
_ZERO = "0" * 64
_AGENTS = {AGENT, "demo.echo", "demo.local_proxy", "demo.protected_proxy"}
_PROFILES = {"mock", "sandiraksa", "reversible"}
_FINAL = {"SUCCEEDED", "FAILED", "TIMED_OUT", "CANCELLED", "DENIED"}
_LEGAL = {
    "CREATED": {"ADMITTED", "DENIED"},
    "ADMITTED": {"RUNNING", "INTERRUPTED"},
    "RUNNING": _FINAL | {"INTERRUPTED"},
}
_DELIVERIES = {
    "LOCAL_DELIVERY_STARTED": "STARTED",
    "LOCAL_DELIVERY_COMPLETED": "COMPLETED",
    "LOCAL_DELIVERY_FAILED": "FAILED",
    "DELIVERY_UNCERTAIN": "UNCERTAIN",
}
_QUERY = """SELECT m.id,a.run,m.status,d.status,m.agent,a.started,a.ended
 FROM missions m JOIN attempts a ON a.mission=m.id JOIN deliveries d ON d.run=a.run"""


def _digest(seq, run, kind, at, previous, binding):
    data = json.dumps(
        [1, seq, run, kind, at, previous, binding], separators=(",", ":"), ensure_ascii=True
    )
    return sha256(data.encode("ascii")).hexdigest()


class SQLiteRepository:
    """One connection serialized across host calls, with a lifetime OS file lock."""

    def __init__(self, path: Path):
        if path is None:
            raise StorageError("STORAGE_PATH")
        self._open(path)

    def _open(self, path):
        self._lock = RLock()
        self._ready = False
        self.journal = ScheduleJournal(self)
        self.approval_log = ApprovalLedger(self)
        self.action_gate = None
        self._pid = os.getpid()
        self._owner = None
        self._db = None
        code = "STORAGE_PATH"
        try:
            database = ":memory:"
            if path is not None:
                directory = _directory(path)
                self._owner = _claim(directory)
                database = directory / "runtime.sqlite3"
                if not database.exists():
                    os.close(os.open(database, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600))
                elif database.stat().st_size == 0:
                    raise StorageError("STORAGE_SCHEMA")
            code = "STORAGE_OPEN"
            self._db = db = sqlite3.connect(
                database, isolation_level=None, timeout=0.4, check_same_thread=False
            )
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            db.execute("PRAGMA synchronous=FULL")
            if path is not None and db.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise StorageError("STORAGE_WAL")
            with self._transaction():
                self._migrate()
                self._verify()
                for (run,) in db.execute("SELECT run FROM attempts WHERE ended IS NULL").fetchall():
                    self._uncertain(run)
                    at = self._move(run, "INTERRUPTED")
                    self._append(run, "RECOVERY", at)
                self.journal.recover()
            self._ready = True
        except StorageError:
            self.close()
            raise
        except (OSError, sqlite3.Error, ValueError, TypeError):
            self.close()
            raise StorageError(code) from None

    def close(self):
        with self._lock:
            try:
                if self._db is not None:
                    self._db.close()
            finally:
                self._db = None
                if self._owner is not None:
                    os.close(self._owner)
                    self._owner = None

    @contextmanager
    def _transaction(self, *, scheduling=False):
        with self._lock:
            if self._db is None or os.getpid() != self._pid:
                raise StorageError("STORAGE_CLOSED")
            db = self._db
            try:
                db.execute("BEGIN IMMEDIATE")
                yield db
                db.execute("COMMIT")
            except sqlite3.Error:
                with suppress(sqlite3.Error):
                    if db.in_transaction:
                        db.execute("ROLLBACK")
                    if self._ready:
                        db.execute("BEGIN IMMEDIATE")
                        self._append(None, "STORAGE_FAILURE")
                        if scheduling:
                            self._append(None, "SCHEDULER_STORAGE_FAILURE")
                        db.execute("COMMIT")
                raise StorageError("STORAGE_WRITE") from None
            finally:
                if db.in_transaction:
                    db.execute("ROLLBACK")

    def _migrate(self):
        db = self._db
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1, 2, 3, 4, 5):
            raise StorageError("STORAGE_VERSION")
        if version == 0:
            if db.execute("SELECT 1 FROM sqlite_master").fetchone():
                raise StorageError("STORAGE_SCHEMA")
            for statement in _SCHEMA:
                db.execute(statement)
            db.execute("INSERT INTO migrations VALUES(1,?)", (_now(),))
            db.execute("INSERT INTO head VALUES(1,0,?)", (_ZERO,))
            db.execute("PRAGMA user_version=1")
            version = 1
        actual = {r[0] for r in db.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL")}
        expected = set(_SCHEMA)
        if version >= 2:
            expected.add(_V2)
        if version >= 4:
            expected.update(DDL)
        if version >= 5:
            expected.update(APPROVAL_DDL)
        history = db.execute("SELECT version FROM migrations ORDER BY version").fetchall()
        if actual != expected or history != [(v,) for v in range(1, version + 1)]:
            raise StorageError("STORAGE_SCHEMA")
        if version == 1:
            db.execute(_V2)
            db.execute("INSERT INTO migrations VALUES(2,?)", (_now(),))
            db.execute("PRAGMA user_version=2")
        if (
            db.execute("PRAGMA quick_check").fetchall() != [("ok",)]
            or db.execute("PRAGMA foreign_key_check").fetchone()
        ):
            raise StorageError("STORAGE_CORRUPT")

        if version < 3:
            # Validate the legacy chain before projecting its authoritative times.
            self._verify(upgrading=True)
            for (run,) in db.execute("SELECT run FROM deliveries WHERE status='FAILED'").fetchall():
                at = _now()
                db.execute("UPDATE deliveries SET status='UNCERTAIN',at=? WHERE run=?", (at, run))
                self._append(run, "DELIVERY_UNCERTAIN", at)
            db.execute("INSERT INTO migrations VALUES(3,?)", (_now(),))
            db.execute("PRAGMA user_version=3")

        if version < 4:
            for statement in DDL:
                db.execute(statement)
            db.execute("INSERT INTO migrations VALUES(4,?)", (_now(),))
            db.execute("PRAGMA user_version=4")

        if version < 5:
            for statement in APPROVAL_DDL:
                db.execute(statement)
            db.execute("INSERT INTO migrations VALUES(5,?)", (_now(),))
            db.execute("PRAGMA user_version=5")

    def _append(self, run, kind, at=None, *, metadata=None):
        db = self._db
        head = db.execute("SELECT seq,digest FROM head").fetchone()
        if not head:
            raise StorageError("STORAGE_INTEGRITY")
        seq, prev = head
        seq += 1
        at = at or _now()
        binding = db.execute(_BINDING, (run,)).fetchone() if run else metadata
        digest = _digest(seq, run, kind, at, prev, binding)
        db.execute("INSERT INTO audit VALUES(?,?,?,?,?,?)", (seq, run, kind, at, prev, digest))
        db.execute("UPDATE head SET seq=?,digest=?", (seq, digest))
        return seq

    def _verify(self, *, upgrading=False):
        db = self._db
        seq, prev = 0, _ZERO
        transitions = iter(
            db.execute("SELECT run,previous,current,at FROM transitions ORDER BY seq")
        )
        states = {}
        state_times = {}
        delivery_times = {}
        deliveries = {}
        bindings = {}
        schedule_rows = {} if upgrading else evidence(db)
        for n, run, kind, at, link, digest in db.execute("SELECT * FROM audit ORDER BY seq"):
            if run and run not in bindings:
                bindings[run] = db.execute(_BINDING, (run,)).fetchone()
                if not bindings[run]:
                    raise StorageError("STORAGE_INTEGRITY")
            if (
                n != seq + 1
                or link != prev
                or digest
                != _digest(
                    n, run, kind, at, prev, bindings.get(run) if run else schedule_rows.pop(n, None)
                )
            ):
                raise StorageError("STORAGE_INTEGRITY")
            seq, prev = n, digest
            if kind in _LEGAL or kind in _FINAL or kind == "INTERRUPTED":
                transition = next(transitions, None)
                if not transition or transition[:3] != (run, states.get(run), kind):
                    raise StorageError("STORAGE_INTEGRITY")
                if upgrading:
                    db.execute(
                        "UPDATE transitions SET at=? WHERE run=? AND current=?", (at, run, kind)
                    )
                elif transition[3] != at:
                    raise StorageError("STORAGE_INTEGRITY")
                states[run] = kind
                state_times[run] = at
                if kind == "CREATED":
                    delivery_times[run] = at
            if kind in _DELIVERIES:
                deliveries[run] = _DELIVERIES[kind]
                delivery_times[run] = at
        if (
            schedule_rows
            or next(transitions, None) is not None
            or db.execute("SELECT seq,digest FROM head").fetchone() != (seq, prev)
        ):
            raise StorageError("STORAGE_INTEGRITY")
        for run, status, mission, delivery, ended, delivered_at in db.execute("""
             SELECT a.run,a.status,m.status,d.status,a.ended,d.at FROM attempts a
             JOIN missions m ON a.mission=m.id LEFT JOIN deliveries d ON d.run=a.run"""):
            if (
                states.get(run) != status
                or mission != status
                or deliveries.get(run, "NOT_ATTEMPTED") != delivery
                or (ended is None) != (status == "RUNNING")
            ):
                raise StorageError("STORAGE_INTEGRITY")
            terminal = None if status == "RUNNING" else state_times[run]
            if upgrading:
                db.execute("UPDATE attempts SET ended=? WHERE run=?", (terminal, run))
                db.execute("UPDATE deliveries SET at=? WHERE run=?", (delivery_times[run], run))
            elif ended != terminal or delivered_at != delivery_times[run]:
                raise StorageError("STORAGE_INTEGRITY")
        return True

    def denied(self):
        with self._transaction():
            self._append(None, "POLICY_DENIED")

    def verify(self):
        with self._transaction():
            return self._verify()

    def events(self):
        with self._transaction() as db:
            self._verify()
            return [r[0] for r in db.execute("SELECT kind FROM audit ORDER BY seq")]

    def _move(self, run, status):
        db = self._db
        old, mission = db.execute(
            "SELECT status,mission FROM attempts WHERE run=?", (run,)
        ).fetchone()
        if status not in _LEGAL.get(old, set()):
            raise StorageError("INVALID_TRANSITION")
        at = _now()
        db.execute(
            "UPDATE attempts SET status=?,ended=? WHERE run=?",
            (status, None if status in _LEGAL else at, run),
        )
        db.execute("UPDATE missions SET status=? WHERE id=?", (status, mission))
        db.execute(
            "INSERT INTO transitions(run,previous,current,at) VALUES(?,?,?,?)",
            (run, old, status, at),
        )
        self._append(run, status, at)
        if status not in _LEGAL:
            self.approval_log.reconcile(run)
            self.journal.terminal(mission, status, at)
        return at

    def admit(
        self, mission_id, run_id, agent, principal, policy, profile, key, claim=None, execution=None
    ):
        if (
            not all(map(_identifier, (mission_id, run_id, key)))
            or agent not in _AGENTS
            or principal != "local_cli_user"
            or policy != "F0-2024-001"
            or profile not in _PROFILES
        ):
            raise StorageError("INVALID_ADMISSION")
        with self._transaction(scheduling=claim is not None) as db:
            if claim is not None or execution is not None:
                self._verify()
            eligible = self.journal.validate(claim, key, agent, principal, profile)
            previous = db.execute(
                """SELECT agent,principal,policy,profile FROM missions m
                JOIN idempotency i ON i.mission=m.id WHERE i.key=?""",
                (key,),
            ).fetchone()
            reason = None
            binding = (agent, principal, policy, profile)
            if execution is not None and not (
                agent == AGENT
                and profile == "mock"
                and claim is None
                and self.action_gate
                and self.action_gate.allowed(execution, run_id)
                and execution.proposal.id == key
            ):
                reason = "APPROVAL_DENIED"
            elif (
                execution is None
                and db.execute("SELECT 1 FROM proposals WHERE id=?", (key,)).fetchone()
            ):
                raise StorageError("RESERVED_KEY")
            elif not eligible:
                # Commit the terminal denial before reporting it to MissionService.
                reason = "SCHEDULE_DENIED"
            elif previous:
                reason = "DUPLICATE" if previous == binding else "CONFLICT"
                self._append(None, reason)
            else:
                db.execute(
                    "INSERT INTO missions VALUES(?,?,?,?,?,'CREATED')", (mission_id, *binding)
                )
                at = _now()
                db.execute("INSERT INTO idempotency VALUES(?,?)", (key, mission_id))
                db.execute(
                    "INSERT INTO attempts VALUES(?,?,?,NULL,'CREATED')",
                    (run_id, mission_id, at),
                )
                db.execute("INSERT INTO deliveries VALUES(?,'NOT_ATTEMPTED',?)", (run_id, at))
                db.execute(
                    "INSERT INTO transitions(run,current,at) VALUES(?,'CREATED',?)",
                    (run_id, at),
                )
                self._append(run_id, "CREATED", at)
                self._move(run_id, "ADMITTED")
                if claim is not None:
                    self.journal.step(claim.occurrence, "ADMITTED", mission=mission_id)
                if execution is not None:
                    self.approval_log.record(execution.proposal, "APPROVAL_CONSUMED", run_id)
                self._move(run_id, "RUNNING")
                if claim is not None and self.journal.stopping.is_set():
                    raise StorageError("SHUTTING_DOWN")
        if reason:
            raise StorageError(reason)

    def record(self, run_id, kind):
        if type(kind) is not EventType:
            raise StorageError("INVALID_EVENT")
        with self._transaction() as db:
            if not db.execute(
                "SELECT 1 FROM attempts WHERE run=? AND status='RUNNING'", (run_id,)
            ).fetchone():
                raise StorageError("INVALID_TRANSITION")
            at = _now()
            if kind.value in _DELIVERIES:
                target = _DELIVERIES[kind.value]
                old = "NOT_ATTEMPTED" if target == "STARTED" else "STARTED"
                changed = db.execute(
                    "UPDATE deliveries SET status=?,at=? WHERE run=? AND status=?",
                    (target, at, run_id, old),
                )
                if changed.rowcount != 1:
                    raise StorageError("INVALID_DELIVERY")
            self._append(run_id, kind.value, at)

    def _uncertain(self, run):
        at = _now()
        if self._db.execute(
            "UPDATE deliveries SET status='UNCERTAIN',at=? WHERE run=? AND status='STARTED'",
            (at, run),
        ).rowcount:
            self._append(run, "DELIVERY_UNCERTAIN", at)

    def finish(self, run_id, status, *, proposal=None):
        with self._transaction() as db:
            row = db.execute(
                """SELECT a.status,m.profile,d.status,m.agent FROM attempts a
                JOIN missions m ON m.id=a.mission JOIN deliveries d ON d.run=a.run WHERE a.run=?""",
                (run_id,),
            ).fetchone()
            invalid = not row or row[0] != "RUNNING" or status not in _FINAL
            if invalid:
                self._append(run_id if row else None, "TRANSITION_DENIED")
            else:
                if status == "SUCCEEDED":
                    events = [
                        r[0]
                        for r in db.execute(
                            "SELECT kind FROM audit WHERE run=? ORDER BY seq", (run_id,)
                        )
                    ]
                    required = ["PRIVACY_CHECKED", "MODEL_REQUEST", "MODEL_RESPONSE"]
                    if row[3] == AGENT:
                        self._verify()
                        if (
                            row[1] != "mock"
                            or not self.action_gate
                            or not self.action_gate.valid_run(run_id)
                        ):
                            raise StorageError("APPROVAL_DENIED")
                        consumed = self.approval_log.for_run(run_id)
                        if proposal is not None and not consumed:
                            if not self.approval_log.propose(run_id, proposal):
                                # Commit observed expiry even when proposal creation fails.
                                self._append(run_id, "PROPOSAL_UNAVAILABLE")
                                return False
                        elif (
                            not consumed or consumed.outcome != "COMPLETED" or proposal is not None
                        ):
                            raise StorageError("MISSING_ACTION_RECEIPT")
                        required = []
                    if row[1] == "reversible":
                        if row[2] != "COMPLETED":
                            raise StorageError("DELIVERY_INCOMPLETE")
                        required += [
                            "RESTORATION_AUTHORIZED",
                            "RESTORATION_COMPLETED",
                            "LOCAL_DELIVERY_STARTED",
                            "LOCAL_DELIVERY_COMPLETED",
                            "PRIVACY_CLEANED",
                        ]
                    if [e for e in events if e in required] != required or any(
                        e.endswith(("_FAILED", "_DENIED")) for e in events
                    ):
                        raise StorageError("EVIDENCE_INCOMPLETE")
                self._uncertain(run_id)
                self._move(run_id, status)
        if invalid:
            raise StorageError("INVALID_TRANSITION")

    def list_missions(self):
        with self._transaction() as db:
            return [
                self._project(row)
                for row in db.execute(_QUERY + " ORDER BY a.rowid DESC LIMIT 100")
            ]

    def _project(self, row):
        if not row:
            raise StorageError("STORAGE_NOT_FOUND")
        record = MissionRecord(*row)
        if (
            not _identifier(record.mission_id)
            or not _identifier(record.run_id)
            or record.agent_id not in _AGENTS
            or record.status not in (_FINAL | {"RUNNING", "INTERRUPTED"})
            or record.delivery
            not in {"NOT_ATTEMPTED", "STARTED", "FAILED", "COMPLETED", "UNCERTAIN"}
        ):
            raise StorageError("STORAGE_CORRUPT")
        return record

    def show(self, mission_id):
        with self._transaction() as db:
            return self._project(db.execute(_QUERY + " WHERE m.id=?", (mission_id,)).fetchone())


class MemoryRepository(SQLiteRepository):
    """Ephemeral metadata with the same constraints. No file or ownership lock."""

    def __init__(self):
        self._open(None)
