"""Foreground, single-owner scheduling of fixed synthetic templates."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from threading import Lock
from uuid import uuid4

from sandiyudha.knowledge.durable import StorageError
from sandiyudha.knowledge.scheduling import Reservation
from sandiyudha.runtime.mission_service import MissionAdmissionError

ZONES = {"UTC": UTC, "Asia/Jakarta": timezone(timedelta(hours=7))}
GRACE = timedelta(seconds=30)
LOOKBACK = timedelta(days=1)
CAPACITY = 64
QUEUE = 16
BATCH = 8


def instant(value):
    if type(value) is not datetime or value.tzinfo is None or not 2000 <= value.year <= 2199:
        raise StorageError("INVALID_TIME")
    return value.astimezone(UTC).replace(microsecond=0)


@dataclass(frozen=True)
class Schedule:
    kind: str
    start: datetime
    seconds: int = 0
    days: tuple[int, ...] = ()
    zone: str = "UTC"
    missed: str = "SKIP"

    def __post_init__(self):
        if (
            type(self.kind) is not str
            or self.kind not in ("once", "daily", "interval", "weekly")
            or type(self.zone) is not str
            or self.zone not in ZONES
            or type(self.missed) is not str
            or self.missed not in ("SKIP", "COALESCE_ONE")
            or type(self.seconds) is not int
            or type(self.days) is not tuple
            or len(self.days) > 7
            or any(type(d) is not int or not 0 <= d <= 6 for d in self.days)
            or len(set(self.days)) != len(self.days)
            or bool(self.days) != (self.kind == "weekly")
            or (not 60 <= self.seconds <= 2592000 if self.kind == "interval" else self.seconds != 0)
        ):
            raise StorageError("INVALID_SCHEDULE")
        start = instant(self.start)
        if self.start.microsecond or self.start.tzinfo not in (UTC, ZONES[self.zone]):
            raise StorageError("INVALID_TIME")
        if self.days and start.astimezone(ZONES[self.zone]).weekday() not in self.days:
            raise StorageError("INVALID_WEEKDAY")


@dataclass(frozen=True)
class Summary:
    id: str
    revision: int
    enabled: bool
    zone: str
    missed: str
    next_due: str | None
    pending: int
    last: str | None
    delivery: str | None
    recovery: int
    skipped: int
    profile: str
    kind: str
    agent: str
    principal: str
    created: str
    modified: str
    last_mission: str | None


@dataclass(frozen=True)
class Occurrence:
    id: str
    due: str
    status: str
    mission: str | None
    delivery: str | None


def span(first, now, kind, seconds, mask, zone):
    """Last due and successor in constant space, even across years offline."""
    if kind == "once":
        return first, None
    if kind == "weekly":
        day = timedelta(days=1)
        latest = first + ((now - first) // day) * day

        def selected(t):
            return mask & (1 << t.astimezone(ZONES[zone]).weekday())

        last = next(latest - i * day for i in range(7) if selected(latest - i * day))
        return last, next(last + i * day for i in range(1, 8) if selected(last + i * day))
    step = timedelta(seconds=seconds or 86400)
    last = first + ((now - first) // step) * step
    return last, last + step


class Scheduler:
    def __init__(self, repository, service, profile, clock=None):
        self.repo = repository
        self.log = repository.journal
        self.service = service
        self.profile = profile
        self.clock = clock or (lambda: datetime.now(UTC))
        self.stop = self.log.stopping
        self.log.eligible_at_admission = self._eligible_at_admission
        self.guard = Lock()
        self.worker = Lock()
        self.active = 0
        self.started = False
        self.closed = False

    def check(self):
        if self.stop.is_set():
            raise StorageError("SHUTTING_DOWN")

    @contextmanager
    def operation(self):
        with self.guard:
            self.check()
            self.active += 1
        try:
            yield
        finally:
            with self.guard:
                self.active -= 1

    def shutdown(self):
        with self.guard:
            self.stop.set()
            busy = self.active
        self.service.begin_shutdown()
        if busy:
            raise StorageError("RUNTIME_BUSY")
        with self.guard:
            if self.started and not self.closed:
                with self.repo._transaction():
                    self.repo._append(None, "SCHEDULER_SHUTDOWN")
            self.closed = True

    @contextmanager
    def transaction(self):
        with self.operation(), self.repo._transaction(scheduling=True) as db:
            self.repo._verify()
            self.check()
            yield db
            self.check()

    def create(self, spec: Schedule, *, proposal=False) -> str:
        if type(spec) is not Schedule or self.profile not in ("mock", "sandiraksa", "reversible"):
            raise StorageError("INVALID_SCHEDULE")
        from sandiyudha.contracts.approval import AGENT

        if type(proposal) is not bool or (proposal and not self.repo.action_gate):
            raise StorageError("INVALID_SCHEDULE")
        agent = (
            AGENT if proposal else "demo.echo" if self.profile == "mock" else "demo.protected_proxy"
        )
        sid = uuid4().hex
        with self.transaction() as db:
            if db.execute("SELECT count(*) FROM definitions").fetchone()[0] >= CAPACITY:
                raise StorageError("SCHEDULE_CAPACITY")
            self.log.definition(
                "SCHEDULE_CREATED",
                (
                    sid,
                    1,
                    agent,
                    "local_cli_user",
                    self.profile,
                    spec.kind,
                    instant(spec.start).isoformat(),
                    spec.seconds,
                    sum(1 << d for d in spec.days),
                    spec.zone,
                    spec.missed,
                    1,
                ),
            )
        return sid

    def enable(self, sid, enabled: bool):
        if type(enabled) is not bool:
            raise StorageError("INVALID_SCHEDULE")
        with self.transaction() as db:
            row = db.execute("SELECT * FROM definitions WHERE id=?", (sid,)).fetchone()
            if not row:
                raise StorageError("UNKNOWN_SCHEDULE")
            if bool(row[-2]) == enabled:
                return
            for (oid,) in db.execute(
                """SELECT id FROM queue WHERE schedule=? AND
                state IN ('PENDING','DEFERRED','RESERVED')""",
                (sid,),
            ).fetchall():
                self.log.step(oid, "CANCELLED")
            if not enabled:
                for (oid,) in db.execute(
                    "SELECT id FROM queue WHERE schedule=? AND state='ADMITTED'", (sid,)
                ):
                    self.service.cancel_occurrence(oid)
            self.log.definition(
                "SCHEDULE_ENABLED" if enabled else "SCHEDULE_DISABLED",
                (sid, row[2] + 1, *row[3:-2], int(enabled)),
            )
            ledger = self.repo.approval_log
            for (pid,) in db.execute(
                "SELECT p.id FROM proposals p JOIN occurrences o ON o.id=p.occurrence "
                "WHERE o.schedule=?",
                (sid,),
            ).fetchall():
                v = ledger.view(pid)
                if v.state in ("PENDING", "APPROVED"):
                    ledger.record(v.proposal, "APPROVAL_REVOKED")
            self.repo._append(None, "SCHEDULE_MODIFIED")
            if enabled and row[-1]:
                # Disabled time cannot create catch-up authority.
                now = instant(self.clock())
                first = datetime.fromisoformat(row[-1])
                if first < now:
                    last, nxt = span(
                        first, now - timedelta(seconds=1), row[6], row[8], row[9], row[10]
                    )
                    self.log.occurrence(
                        sid, row[2] + 1, row[-1], last.isoformat(), nxt and nxt.isoformat(), True
                    )

    def list(self):
        with self.transaction() as db:
            return [
                Summary(row[0], row[1], bool(row[2]), *row[3:])
                for row in db.execute("""
              SELECT d.id,d.revision,d.enabled,d.zone,d.missed,d.next_due,
              (SELECT count(*) FROM queue WHERE schedule=d.id AND state IN ('PENDING','DEFERRED')),
              (SELECT CASE WHEN EXISTS(SELECT 1 FROM proposals p WHERE p.parent=q.mission)
                THEN 'PROPOSAL_CREATED' ELSE
                coalesce(m.status,q.state) END FROM queue q LEFT JOIN missions m ON q.mission=m.id
               WHERE q.schedule=d.id ORDER BY q.seq DESC LIMIT 1),
              (SELECT v.status FROM queue q JOIN attempts a ON a.mission=q.mission
               JOIN deliveries v ON v.run=a.run
               WHERE q.schedule=d.id ORDER BY q.seq DESC LIMIT 1),
              (SELECT count(*) FROM queue q LEFT JOIN attempts a ON a.mission=q.mission
               LEFT JOIN deliveries v ON v.run=a.run
               WHERE q.schedule=d.id AND (q.state IN ('RECOVERY_REQUIRED','INTERRUPTED')
               OR v.status='UNCERTAIN')),
              (SELECT count(*) FROM queue WHERE schedule=d.id AND state='SKIPPED'),d.profile,d.kind,
              d.agent,d.principal,
              (SELECT at FROM audit JOIN schedules USING(seq) WHERE id=d.id AND revision=1),
              (SELECT at FROM audit WHERE seq=d.seq),
              (SELECT CASE WHEN EXISTS(SELECT 1 FROM proposals p WHERE p.parent=q.mission)
                THEN 'PROPOSAL_CREATED' ELSE
                m.status END FROM queue q JOIN missions m ON q.mission=m.id
               WHERE q.schedule=d.id ORDER BY q.seq DESC LIMIT 1)
              FROM definitions d ORDER BY d.seq""")
            ]

    def show(self, sid):
        for row in self.list():
            if row.id == sid:
                return row
        raise StorageError("UNKNOWN_SCHEDULE")

    def history(self, sid):
        with self.transaction() as db:
            return [
                Occurrence(*row)
                for row in db.execute(
                    """SELECT q.id,q.due,
                CASE WHEN EXISTS(SELECT 1 FROM proposals p WHERE p.parent=q.mission)
                THEN 'PROPOSAL_CREATED' ELSE
                coalesce(a.status,q.state) END,q.mission,v.status
              FROM queue q LEFT JOIN attempts a ON a.mission=q.mission
               LEFT JOIN deliveries v ON v.run=a.run
              WHERE q.schedule=? ORDER BY q.seq""",
                    (sid,),
                )
            ]

    def materialize(self):
        now = instant(self.clock())
        with self.transaction() as db:
            # A pending occurrence may have aged across a restart. Only the newest
            # eligible instant can represent a missed range.
            for (oid,) in db.execute(
                """SELECT id FROM queue
                WHERE state IN ('PENDING','DEFERRED') AND following<=?""",
                (now.isoformat(),),
            ).fetchall():
                self.log.step(oid, "SKIPPED")
            free = (
                QUEUE
                - db.execute(
                    "SELECT count(*) FROM queue WHERE state IN ('PENDING','DEFERRED','RESERVED')"
                ).fetchone()[0]
            )
            rows = db.execute(
                """SELECT id,revision,next_due,kind,seconds,days,zone,missed
                FROM definitions WHERE enabled=1 AND next_due<=? AND NOT EXISTS
                (SELECT 1 FROM queue WHERE schedule=definitions.id
                 AND state IN ('PENDING','DEFERRED','RESERVED'))
                ORDER BY next_due,id LIMIT ?""",
                (now.isoformat(), max(0, min(BATCH, free))),
            ).fetchall()
            for sid, rev, due, kind, seconds, mask, zone, policy in rows:
                first = datetime.fromisoformat(due)
                args = kind, seconds, mask, zone
                boundary = now - (LOOKBACK if policy == "COALESCE_ONE" else GRACE)
                if first < boundary:
                    last, first_next = span(first, boundary - timedelta(seconds=1), *args)
                    self.log.occurrence(
                        sid, rev, due, last.isoformat(), first_next and first_next.isoformat(), True
                    )
                    if not first_next or first_next > now:
                        continue
                    first = first_next
                last, nxt = span(first, now, *args)
                self.log.occurrence(
                    sid, rev, first.isoformat(), last.isoformat(), nxt and nxt.isoformat(), False
                )

    @staticmethod
    def _eligible(now, due, following, missed):
        window = LOOKBACK if missed == "COALESCE_ONE" else GRACE
        return timedelta(0) <= now - datetime.fromisoformat(due) <= window and (
            following is None or now < datetime.fromisoformat(following)
        )

    def _eligible_at_admission(self, due, following, missed):
        return self._eligible(instant(self.clock()), due, following, missed)

    def reserve(self):
        now = instant(self.clock())
        with self.transaction() as db:
            row = db.execute(
                """SELECT q.id,q.key,d.agent,d.profile,d.missed,q.due,q.state,q.following
                FROM queue q JOIN definitions d ON q.schedule=d.id AND q.revision=d.revision
                WHERE d.enabled=1 AND q.state IN ('PENDING','DEFERRED') AND q.due<=?
                AND (q.until_time IS NULL OR q.until_time<=?) ORDER BY q.due,q.seq LIMIT 1""",
                (now.isoformat(), now.isoformat()),
            ).fetchone()
            if not row:
                if db.execute("SELECT 1 FROM queue WHERE state='RESERVED'").fetchone():
                    self.repo._append(None, "SCHEDULER_DUPLICATE_PREVENTED")
                return None
            oid, key, agent, profile, missed, due, state, following = row
            if not self._eligible(now, due, following, missed):
                self.log.step(oid, "SKIPPED")
                return None
            if self.service.executing:
                if state == "PENDING":
                    self.log.step(oid, "DEFERRED", until=(now + timedelta(seconds=5)).isoformat())
                else:
                    self.log.step(oid, "SKIPPED")
                return None
            self.log.step(oid, "RESERVED")
            if profile != self.profile:
                self.log.step(oid, "DENIED")
                return "DENIED"
            return Reservation(oid, self.log.owner, agent, key)

    def _cycle(self):
        self.materialize()
        claim = self.reserve()
        if claim == "DENIED":
            return "DENIED"
        if not claim:
            return "IDLE"
        fallback = "DENIED"
        try:
            self.check()
            self.service.execute(
                "synthetic", claim.agent, {}, idempotency_key=claim.key, claim=claim
            )
        except MissionAdmissionError as error:
            fallback = "DENIED" if error.reason_code == "SCHEDULE_DENIED" else "RECOVERY_REQUIRED"
        except Exception:
            # Never infer lack of effects from a thrown exception. Query committed evidence.
            fallback = "RECOVERY_REQUIRED"
        with self.repo._transaction() as db:
            self.repo._verify()
            state, status = db.execute(
                """SELECT q.state,m.status FROM queue q LEFT JOIN missions m ON q.mission=m.id
                WHERE q.id=?""",
                (claim.occurrence,),
            ).fetchone()
            if state == "RESERVED":
                self.log.step(claim.occurrence, fallback)
                return fallback
            if status == "RUNNING":
                raise StorageError("RECOVERY_REQUIRED")
            if claim.agent == "demo.access" and status == "SUCCEEDED":
                return "PROPOSAL_CREATED"
            return status or state

    def _work(self, continuous):
        with self.operation():
            if not self.worker.acquire(blocking=False):
                raise StorageError("WORKER_BUSY")
            try:
                if not self.started:
                    with self.transaction():
                        self.repo._append(None, "SCHEDULER_STARTED")
                    self.started = True
                while True:
                    try:
                        result = self._cycle()
                    except StorageError as exc:
                        if str(exc) == "SHUTTING_DOWN":
                            return "STOPPED"
                        raise
                    if not continuous or self.stop.wait(2):
                        return result
            finally:
                self.worker.release()

    def tick(self):
        return self._work(False)

    def run(self):
        return self._work(True)
