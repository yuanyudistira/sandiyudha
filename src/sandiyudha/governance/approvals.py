"""Host decisions and run-bound checks. No approval operation is an agent tool."""

from dataclasses import dataclass, field

from sandiyudha.contracts.agent import TrustLevel
from sandiyudha.contracts.approval import ACTOR, AGENT, CAP, VERSION, Decision, Proposal
from sandiyudha.knowledge.durable import StorageError, _identifier


@dataclass(frozen=True)
class Execution:
    proposal: Proposal
    authority: object = field(repr=False)


class ActionGate:
    def __init__(self, repo, service, dispatcher, agent, authority):
        self.repo = repo
        self.log = repo.approval_log
        self.service = service
        self.dispatcher = dispatcher
        self.agent = agent
        self._authority = authority
        self.adapter = dispatcher._grant_adapter
        self.apply = self.adapter.apply

    def current(self):
        s = self.service
        policy = s._policy
        try:
            return (
                not s._closing
                and not self.repo.journal.stopping.is_set()
                and s._profile == "mock"
                and policy.version == VERSION
                and policy.decide_tool(AGENT, CAP) == Decision.REQUIRE_APPROVAL
                and s._registry.get(AGENT) is self.agent
                and s._registry.get_manifest(AGENT).version == "1"
                and self.agent.manifest.version == "1"
                and self.dispatcher._grant_adapter is self.adapter
                and self.adapter.apply == self.apply
                and self.adapter.version == "1"
            )
        except Exception:
            return False

    def valid_run(self, run):
        try:
            active = self.service.run_registry.get_active(run)
            active.limit_enforcer.check_all()
            return (
                self.current()
                and active.agent_id == AGENT
                and active.trust_level == TrustLevel.BUILTIN
                and active.principal == self.service._create_host_principal()
                and active.principal.principal_id == ACTOR
                and active.principal.authenticated
                and active.policy_version == VERSION
                and CAP in active.granted_capabilities
                and not active.has_budget_violation()
                and not active.denied_operations
            )
        except Exception:
            return False

    def allowed(self, intent, run, *, dispatch=None):
        """Called under BEGIN IMMEDIATE both before admission and at the gateway."""
        if type(intent) is not Execution or intent.authority is not self._authority:
            self.repo._append(None, "APPROVAL_BINDING_DENIED")
            return False
        now = self.log.observe()
        view = self.log.view(intent.proposal.id)
        p = view.proposal
        phase = (
            view.state == "CONSUMED" and view.run == run and view.outcome == dispatch
            if dispatch
            else view.state == "APPROVED"
        )
        if (
            now
            and phase
            and p.canonical() == intent.proposal.canonical()
            and p.created <= now.isoformat() < p.expires
            and self.log.source_valid(p)
            and self.valid_run(run)
        ):
            return True
        self.log.record(
            p, "APPROVAL_REPLAY_DENIED" if view.state == "CONSUMED" else "APPROVAL_BINDING_DENIED"
        )
        if view.state == "APPROVED" and not self.current():
            self.log.record(p, "APPROVAL_REVOKED")
        return False

    def start(self, intent, run):
        with self.repo._transaction():
            self.repo._verify()
            if not self.allowed(intent, run, dispatch="NOT_ATTEMPTED"):
                return None
            p = self.log.for_run(run).proposal
            self.log.record(p, "ACTION_AUTHORIZED")
            self.log.record(p, "ACTION_STARTED")
            return p

    def checkpoint(self, intent, run):
        with self.repo._transaction():
            self.repo._verify()
            return self.allowed(intent, run, dispatch="STARTED")

    def receipt(self, run, outcome):
        with self.repo._transaction():
            self.repo._verify()
            view = self.log.for_run(run)
            if not view or view.outcome != "STARTED":
                raise StorageError("ACTION_NOT_STARTED")
            self.log.record(view.proposal, outcome)


class ApprovalAdmin:
    """Only the local composition root supplies this interface to the operator."""

    def __init__(self, gate, authority):
        self._gate = gate
        self._authority = authority

    def _operator(self):
        s = self._gate.service
        principal = s._create_host_principal()
        s._validate_principal(principal)
        if (
            principal.principal_id != ACTOR
            or s._closing
            or self._gate.repo.journal.stopping.is_set()
        ):
            raise StorageError("ADMIN_DENIED")

    def propose(self):
        self._operator()
        result = self._gate.service.execute("synthetic", AGENT, {})
        if not result.is_success:
            raise StorageError("PROPOSAL_DENIED")
        with self._gate.repo._transaction() as db:
            self._gate.repo._verify()
            row = db.execute(
                "SELECT id FROM proposals WHERE origin=?", (result.context.run_id,)
            ).fetchone()
            if not row:
                raise StorageError("PROPOSAL_DENIED")
            return self._gate.log.view(row[0])

    def list(self):
        self._operator()
        with self._gate.repo._transaction() as db:
            self._gate.repo._verify()
            self._gate.log.observe()
            return [
                self._gate.log.view(pid)
                for (pid,) in db.execute("SELECT id FROM proposals ORDER BY seq")
            ]

    def show(self, pid):
        for v in self.list():
            if v.proposal.id == pid:
                return v
        raise StorageError("UNKNOWN_PROPOSAL")

    def _decision(self, pid, operation, binding=None):
        self._operator()
        gate = self._gate
        if not _identifier(pid):
            raise StorageError("INVALID_PROPOSAL")
        with gate.repo._transaction():
            gate.repo._verify()
            now = gate.log.observe()
            v = gate.log.view(pid)
            p = v.proposal
            allowed = now and (
                (
                    operation == "APPROVAL_GRANTED"
                    and v.state == "PENDING"
                    and type(binding) is str
                    and p.digest == binding
                    and gate.current()
                )
                or (operation == "APPROVAL_REJECTED" and v.state == "PENDING")
                or (operation == "APPROVAL_REVOKED" and v.state == "APPROVED")
                or (operation == "EXECUTE" and v.state == "APPROVED" and gate.current())
            )
            if not allowed:
                gate.log.record(
                    p,
                    "APPROVAL_REPLAY_DENIED"
                    if v.state == "CONSUMED"
                    else "APPROVAL_BINDING_DENIED",
                )
                if v.state == "APPROVED" and not gate.current():
                    gate.log.record(p, "APPROVAL_REVOKED")
            elif operation != "EXECUTE":
                gate.log.record(p, operation, at=now.isoformat())
        if not allowed:
            raise StorageError("APPROVAL_DENIED")
        return p

    def approve(self, pid, binding):
        self._decision(pid, "APPROVAL_GRANTED", binding)

    def reject(self, pid):
        self._decision(pid, "APPROVAL_REJECTED")

    def revoke(self, pid):
        self._decision(pid, "APPROVAL_REVOKED")

    def execute(self, pid):
        try:
            p = self._decision(pid, "EXECUTE")
            result = self._gate.service.execute(
                "synthetic",
                AGENT,
                {},
                idempotency_key=p.id,
                _execution=Execution(p, self._authority),
            )
            return result.is_success
        except Exception:
            return False
