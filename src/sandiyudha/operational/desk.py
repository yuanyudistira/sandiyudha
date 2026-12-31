"""Ephemeral foreground task state. The event thread owns all edits and commits."""

from dataclasses import dataclass, field, replace
from threading import Event
from time import monotonic

from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.manual import draft_for

from .approval import ReviewSession
from .intake import ACCESS, Assessment, intake
from .services import Connections, PrivacyStartup

TASKS = {
    "Email": "Tolong tinjau surel ini. Tim uji perlu konfirmasi besok.",
    "Akses": "Mohon akses VPN untuk subjek 1 selama 8 jam.",
    "Conditional Access": "Conditional Access untuk 2 pengguna selama 8 jam.",
    "Insiden": "Tinjau insiden keamanan dengan prioritas tinggi.",
    "Notulen": "Notulen rapat. Tim uji perlu konfirmasi besok.",
    "Tindak lanjut": "Siapkan tindak lanjut untuk subjek 2 hari ini.",
}
KINDS = {
    "Email": {"EMAIL"},
    "Akses": ACCESS,
    "Conditional Access": {"CA"},
    "Insiden": {"INCIDENT"},
    "Notulen": {"MEETING"},
    "Tindak lanjut": {"FOLLOWUP"},
}


@dataclass(frozen=True, slots=True)
class Turn:
    task: str
    source: str = field(repr=False)
    assessment: Assessment
    draft: str = field(repr=False)
    created: float
    edited: bool = False


def advice(result):
    if result.intent in ACCESS:
        return draft_for(result.disposition, result.missing)
    missing = ", ".join(result.missing)
    if result.intent == "INCIDENT":
        return f"Mohon verifikasi dampak dan bukti insiden. Perlu konfirmasi: {missing}."
    if result.intent == "CA":
        return (
            f"Mohon validasi cakupan dan hasil uji sebelum aktivasi. Perlu konfirmasi: {missing}."
        )
    if missing:
        return f"Mohon lengkapi informasi berikut sebelum tindak lanjut: {missing}."
    return "Mohon konfirmasi penanggung jawab, langkah berikutnya dan tenggat yang tercatat."


def review(task, source, stop: Event, *, clock=monotonic):
    if stop.is_set() or task not in KINDS:
        raise Rejected()
    result = intake(source)
    if result.intent not in KINDS[task] or stop.is_set():
        raise Rejected()
    return Turn(task, source, result, advice(result), clock())


class Desk:
    def __init__(self, *, retain=8, idle=1800, maximum=28800, clock=monotonic):
        if (
            any(type(n) is not int for n in (retain, idle, maximum))
            or not 1 <= retain <= 8
            or not 1 <= idle <= maximum <= 86400
        ):
            raise Rejected()
        self.clock = clock
        self.retain = retain
        self.idle = idle
        self.start = self.last = clock()
        self.deadline = self.start + maximum
        self.closed = False
        self.history = []
        self.preview = None
        self.authorization = None
        self.revision = 0
        self.connections = Connections(clock)
        self.startup = PrivacyStartup()

    def configure(self, binding, *, disconnect=False):
        if not self.active(touch=True):
            raise Rejected()
        self.change()
        if disconnect:
            self.connections.disconnect(binding)
        else:
            self.connections.configure(binding)

    def active(self, *, touch=False):
        now = self.clock()
        if self.closed or now >= self.deadline or now >= self.last + self.idle:
            self.close()
            return False
        if touch:
            self.last = now
        return True

    def change(self):
        self.revision += 1
        self.preview = None
        if self.authorization is not None:
            self.authorization.close()
            self.authorization = None

    def close(self):
        self.closed = True
        self.connections.close()
        self.startup.stop()
        self.change()
        self.history.clear()

    def commit(self, turn, revision):
        if not self.active() or revision != self.revision or type(turn) is not Turn:
            raise Rejected()
        if any(previous.source == turn.source for previous in self.history):
            raise Rejected()
        self.change()
        self.history.append(turn)
        del self.history[: -self.retain]

    def edit(self, draft):
        if not self.active(touch=True) or not self.history or len(draft) > 4096:
            raise Rejected()
        self.change()
        self.history[-1] = replace(self.history[-1], draft=draft, edited=True)

    def context(self):
        return tuple(turn.source for turn in self.history[:-1])

    def preview_work(self):
        if not self.active(touch=True) or not self.history:
            raise Rejected()
        self.change()
        source, context = self.history[-1].source, self.context()
        clock = self.clock

        def work(signal):
            if signal.is_set():
                raise Rejected()
            session = ReviewSession(clock=clock)
            return session, session.prepare(source, context=context)

        return work

    def confirmation_work(self, *, human):
        if not self.active(touch=True) or self.preview is None:
            raise Rejected()
        source, context = self.history[-1].source, self.context()
        session, preview = self.authorization, self.preview
        self.authorization = self.preview = None

        def work(signal):
            if signal.is_set():
                raise Rejected()
            session.confirm(preview, source, context=context, human=human)
            if signal.is_set():
                session.close()
                raise Rejected()
            return session.consume_offline(preview, source, context=context)

        return work
