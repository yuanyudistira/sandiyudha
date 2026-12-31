"""The existing personal host admits exactly one review, with no tools or child grants."""

from dataclasses import dataclass
from threading import Lock
from time import monotonic

from sandiyudha.contracts.agent import AgentManifest
from sandiyudha.personal.extract import Rejected

from .gateway import AGENT_ID
from .review import Advice, approve, project


@dataclass(frozen=True, slots=True)
class Result:
    advice: Advice
    input_tokens: int
    output_tokens: int
    duration_ms: int

    @property
    def estimate(self):
        return (self.input_tokens * 15 + self.output_tokens * 60) / 100_000_000


class Session:
    def __init__(self, token, *, active=None):
        self._active = active
        self._client_token = token
        self._lock = Lock()
        self._closed = False
        self._attempts = set()

    def close(self):
        self._closed = True
        self._client_token = None

    def check(self):
        if self._closed or self._active is None or not self._active():
            self.close()
            raise Rejected()

    def assess(self, source, stop):
        from sandiyudha.personal.host import Host

        approved = approve(source)
        if not self._lock.acquire(blocking=False):
            raise Rejected()
        try:
            self.check()
            if stop.is_set() or source in self._attempts:
                raise Rejected()
            self._attempts.add(source)
            host = Host(
                stop, protected=True, personal_token=self._client_token, personal_check=self.check
            )
            result = host.execute(AGENT_ID, approved)
            self.check()
            if stop.is_set():
                raise Rejected()
            return result
        finally:
            self._lock.release()


class ReviewAgent:
    def __init__(self, approved, facade):
        self.approved = approved
        self.facade = facade
        self.response = None

    @property
    def manifest(self):
        return AgentManifest(id=AGENT_ID, name="Synthetic personal review", version="1.0.0")

    def execute(self, context, input_data):
        self.guard.require(context)
        if input_data:
            raise Rejected()
        start = monotonic()
        self.response = self.facade.generate(self.approved.request(context.run_id), context.run_id)
        self.duration = round((monotonic() - start) * 1000)
        return self.guard.deliver(context, self.canonical())

    def canonical(self):
        response = self.response
        if response is None or response.is_mock:
            raise Rejected()
        return Result(
            project(self.approved.source, response.content),
            response.usage.prompt_tokens,
            response.usage.completion_tokens,
            self.duration,
        )

    def verify(self, output):
        canonical = self.canonical()
        if type(output) is not Result or output != canonical:
            raise Rejected()
        return canonical
