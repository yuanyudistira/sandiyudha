"""Foreground, ephemeral scheduling for the synthetic daily briefing."""

from dataclasses import dataclass
from datetime import datetime
from threading import Event, Lock
from uuid import uuid4

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.feeds import Finding
from sandiyudha.runtime.scheduler import Schedule, Scheduler, instant, span

SOURCES = ("email", "approval", "calendar", "security", "message")


@dataclass(frozen=True)
class Briefing:
    key: str
    due: datetime
    rows: tuple[Finding, ...]
    follow_up: tuple[str, ...]


def collect(cancel, protected=False):
    from sandiyudha.personal.supervisor import briefing

    return (briefing(cancel, protected=True) if protected else briefing(cancel)).rows


class Daily:
    def __init__(self, start):
        try:
            self.spec = Schedule("daily", start, missed="COALESCE_ONE")
            self.next_due = instant(start)
        except Exception:
            raise Rejected() from None
        self.schedule_id = uuid4().hex
        self.lock = Lock()
        self.active = None
        self.paused = False
        self.status = "IDLE"

    def pause(self):
        with self.lock:
            self.paused = True
            if self.active:
                self.active.set()

    def resume(self):
        with self.lock:
            self.paused = False

    def cancel(self):
        with self.lock:
            if self.active:
                self.active.set()

    def tick(self, now, *, cancel=None, protected=False):
        try:
            now = instant(now)
        except Exception:
            raise Rejected() from None
        with self.lock:
            if cancel is not None and cancel.is_set():
                raise Rejected()
            if self.active or self.paused or now < self.next_due:
                return None
            due, following = span(self.next_due, now, self.spec.kind, 0, 0, self.spec.zone)
            if not Scheduler._eligible(
                now, due.isoformat(), following.isoformat(), self.spec.missed
            ):
                raise Rejected()
            self.next_due = following
            self.active = cancel if cancel is not None else Event()
            self.status = "RUNNING"
        completed = False
        try:
            rows = collect(self.active, protected)
            proposals = tuple(x.record for x in rows if x.label in ("high", "pending", "follow_up"))
            summary = Briefing(self.schedule_id + "/" + due.isoformat(), due, rows, proposals)
            with self.lock:
                if self.active.is_set():
                    raise Rejected()
                completed = True
                self.status = "COMPLETED"
                self.active = None
            return summary
        except Exception:
            raise Rejected() from None
        finally:
            if not completed:
                with self.lock:
                    self.status = "CANCELLED" if self.active.is_set() else "FAILED"
                    self.active = None
