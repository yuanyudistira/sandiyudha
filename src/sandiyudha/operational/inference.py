"""OA9 synthetic rehearsal. There is deliberately no enrolled live manifest."""

import hashlib
import json
import re
import secrets
from dataclasses import dataclass, field
from threading import Lock
from time import monotonic

from sandiyudha.personal.extract import Rejected

from .approval import encode
from .gateway import inspect_text, privacy
from .intake import intake
from .profiles import PERSONAL
from .review import unique

CORPUS = "013aa84c72fba768694ebf42b7f0f438d2897639f30bdc246aec4a426367901e"
POLICY = "oa9.synthetic.v1"
PROMPT = (
    "Advisory only. Cite the given evidence IDs. Never grant access, invent facts or use tools. "
    "Return one JSON object with schema oa9.result.v1, disposition, risks, missing, fact_ids "
    "and draft. Preserve the exact constraints and array order. Draft one polite question "
    "beginning Please confirm or Could you clarify about one or two missing fields, joined "
    "by and. Use the supplied field names. End with a question mark."
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def project(raw, case):
    raw = raw.replace(b"\r\n", b"\n")
    if digest(raw) != CORPUS or case not in ("A01", "A02", "A03", "A04", "A05"):
        raise Rejected()
    source = next(row[1] for row in json.loads(raw) if row[0] == case)
    assessment = intake(source)
    engine = privacy()
    inspect_text(engine, source)
    if not dict(assessment.facts).get("hours") or set(assessment.risks) - {"WINDOW"}:
        raise Rejected()
    evidence = [
        {"id": f"F{i:03}", "kind": s.field, "value": s.value}
        for i, s in enumerate((s for s in assessment.spans if s.field in ("intent", "hours")), 1)
    ]
    content = {
        "schema": "oa9.review.v1",
        "facts": evidence,
        "missing": assessment.missing,
        "risks": assessment.risks,
        "disposition": assessment.disposition,
    }
    request = {
        "model": PERSONAL.upstream_model,
        "max_tokens": 512,
        "store": False,
        "temperature": 0,
        "stream": False,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": encode(content)},
        ],
    }
    body = encode(request)
    if len(body.encode()) > 2000:
        raise Rejected()
    inspect_text(engine, body)
    return body


def validate(body, output):
    if type(output) is not str or len(output.encode()) > 4096:
        raise Rejected()
    data = json.loads(output, object_pairs_hook=unique)
    facts = json.loads(json.loads(body)["messages"][1]["content"])
    expected = {
        "schema": "oa9.result.v1",
        "risks": facts["risks"],
        "missing": facts["missing"],
        "disposition": facts["disposition"],
        "fact_ids": [item["id"] for item in facts["facts"]],
    }
    if type(data) is not dict:
        raise Rejected()
    draft = data.pop("draft", None)
    if data != expected or type(draft) is not str or len(draft) > 240:
        raise Rejected()
    question = re.fullmatch(
        r"(?:Please confirm|Could you clarify) ([a-zA-Z_.]+)(?: and ([a-zA-Z_.]+))?\?", draft
    )
    if not question or any(key not in facts["missing"] for key in question.groups() if key):
        raise Rejected()
    inspect_text(privacy(), output)
    return draft


@dataclass(frozen=True, slots=True)
class View:
    preview_id: str
    body: str = field(repr=False)
    expires: float
    destination: str = PERSONAL.destination
    model: str = PERSONAL.upstream_model
    reservation: int = 2000


class Rehearsal:
    """Trusted host binds one simulated confirmation to a desk and connection revision."""

    def __init__(self, desk, raw, *, observe, clock=monotonic):
        self._desk = desk
        self._raw = raw
        self._clock = clock
        self._observe = observe
        self._session = secrets.token_hex(16)
        self._lock = Lock()
        self._current = None
        self._busy = False
        self._used = set()
        self.audit = []

    def _binding(self, p, case):
        return digest(
            encode(
                [
                    self._session,
                    CORPUS,
                    case,
                    POLICY,
                    self._desk.revision,
                    self._desk.connections.revision,
                    p.preview_id,
                    p.body,
                    p.destination,
                    p.model,
                    p.reservation,
                    p.expires,
                ]
            ).encode()
        )

    def prepare(self, case):
        with self._lock:
            self._current = None
            if self._busy or case in self._used or not self._desk.active():
                raise Rejected()
            revision = self._desk.revision
            body = project(self._raw, case)
            if revision != self._desk.revision or not self._desk.active():
                raise Rejected()
            view = View(secrets.token_hex(16), body, self._clock() + 120)
            self._current = (view, case, self._binding(view, case))
            return view

    def simulate(self, preview_id, stop, *, fixture):
        return self._consume(preview_id, stop, fixture, "SIMULATED")

    def _consume(self, preview_id, stop, fixture, success):
        with self._lock:
            current, self._current = self._current, None
            if not current or self._busy:
                raise Rejected()
            p, case, binding = current

            def check():
                if (
                    p.preview_id != preview_id
                    or self._clock() >= p.expires
                    or self._clock() >= deadline
                    or not self._desk.active()
                    or stop.is_set()
                    or self._observe() is not True
                    or self._binding(p, case) != binding
                ):
                    raise Rejected()

            deadline = self._clock() + 25
            check()
            if (len(self._used) + 1) * p.reservation > 10000 or project(self._raw, case) != p.body:
                raise Rejected()
            check()
            self._used.add(case)
            self._busy = True
        outcome = "OUTCOME_UNKNOWN"
        try:
            check()
            raw = fixture(p.body, timeout=min(20, deadline - self._clock()))
            check()
            outcome = "REJECTED"
            draft = validate(p.body, raw)
            check()
            outcome = success
            return draft
        finally:
            with self._lock:
                self.audit.append((case, outcome, p.reservation))
                self._busy = False

    def dispatch(self, preview_id=None, stop=None, *, human=False):
        channel = getattr(self._desk, "pilot", None)
        if human is not True or channel is None or channel.host is not self or stop is None:
            raise Rejected()
        return self._consume(
            preview_id, stop, channel.exchange, "VALIDATED" if channel.online else "SIMULATED"
        )
