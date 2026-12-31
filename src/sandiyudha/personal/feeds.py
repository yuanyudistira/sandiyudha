"""Run-scoped synthetic sources. Dispatch remains behind the inherited tool gateway."""

from dataclasses import dataclass

from sandiyudha.contracts.agent import AgentManifest, Capability
from sandiyudha.contracts.approval import Decision
from sandiyudha.contracts.tool import ToolRequest, ToolStatus
from sandiyudha.governance.policy import Policy
from sandiyudha.integrations.tools import MockToolDispatcher
from sandiyudha.personal.extract import Rejected
from sandiyudha.personal.manual import Advice, assess_text, parse

from .extract import Facts, evaluate

FEEDS = {
    "email": (("E1", "pending"), ("E2", "meeting"), ("E3", "notice")),
    "calendar": (("M1", "follow_up"), ("M2", "review")),
    "approval": (("A1", "vpn"), ("A2", "priv")),
    "message": (("N1", "change"), ("N2", "retirement")),
    "security": (("S1", "high"), ("S2", "low")),
}
NAMES = {
    "email": "Email Review",
    "calendar": "Meeting and Action Tracker",
    "approval": "Approval Review",
    "message": "Message Center Review",
    "security": "Security Alert Triage",
}
ACTIONS = {
    "email": {
        "pending": "Review pending request",
        "meeting": "Check meeting agenda",
        "notice": "Read notice",
    },
    "calendar": {"follow_up": "Confirm action owner", "review": "Check meeting notes"},
    "message": {"change": "Assess change impact", "retirement": "Review retirement deadline"},
    "security": {"high": "Prioritize human triage", "low": "Review after high priority alerts"},
}
REQUESTS = {"vpn": "minta vpn selama 4 jam", "priv": "request priv for 3 hours"}


class Feed:
    def __init__(self, key):
        if type(key) is not str or key not in FEEDS:
            raise Rejected()
        self.key = key
        self.offset = 0
        self.closed = False

    def revoke(self):
        self.closed = True

    def page(self, arguments):
        if (
            self.closed
            or type(arguments) is not dict
            or set(arguments) != {"offset"}
            or type(arguments["offset"]) is not int
            or arguments["offset"] != self.offset
        ):
            raise Rejected()
        source = FEEDS[self.key]
        if type(source) is not tuple or not 1 <= len(source) <= 4:
            raise Rejected()
        rows = source[self.offset : self.offset + 2]
        self.offset += len(rows)
        self.closed = self.offset >= len(source)
        return {"rows": rows, "more": not self.closed}


class ReadPolicy(Policy):
    """Allow a single explicitly granted read in this isolated synthetic composition."""

    def decide_tool(self, agent_id, capability_id):
        if self.is_capability_allowed(agent_id, capability_id) and any(
            agent_id == "personal." + key and capability_id == capability(key) for key in NAMES
        ):
            return Decision.ALLOW
        return Decision.DENY


class ReadDispatcher(MockToolDispatcher):
    def __init__(self, feed, policy, audit, runs):
        self.feed = feed
        super().__init__(policy, audit, runs)

    def _register_builtin_tools(self):
        self._tools[capability(self.feed.key)] = self.feed.page


def capability(key):
    return "tool:" + key + ".read"


@dataclass(frozen=True)
class Finding:
    source: str
    record: str
    label: str
    advisory: str
    missing: tuple[str, ...] = ()
    advice: Advice | None = None


def project(key, row, position, advice=None):
    allowed = REQUESTS if key == "approval" else ACTIONS[key]
    if (
        type(row) is not tuple
        or len(row) != 2
        or any(type(v) is not str for v in row)
        or row[0] != key_prefix(key) + str(position)
        or row[1] not in allowed
    ):
        raise Rejected()
    record, label = row
    if key == "approval":
        if type(advice) is not Advice:
            raise Rejected()
        category, values, claimed, offsets = parse(REQUESTS[label])
        facts = Facts(category, int(values["hours"]), None, (("category", 0), ("hours", 1)))
        result = evaluate(facts)
        from .manual import draft_for

        if advice.draft != draft_for(result["disposition"], result["missing"]):
            raise Rejected()
        if (
            advice.facts != facts
            or advice.evidence != offsets
            or advice.claimed != claimed
            or advice.details
            or advice.missing != result["missing"]
            or advice.risks != result["risks"]
            or advice.disposition != result["disposition"]
            or advice.findings != tuple((x["code"], x["source"]) for x in result["findings"])
        ):
            raise Rejected()
        return Finding(key, record, label, advice.disposition, advice.missing, advice)
    return Finding(key, record, label, allowed[label])


def key_prefix(key):
    return {"email": "E", "calendar": "M", "approval": "A", "message": "N", "security": "S"}[key]


class ReviewAgent:
    def __init__(self, key, dispatcher, cancel, facade):
        self.facade = facade
        self.key = key
        self.dispatcher = dispatcher
        self.cancel = cancel

    @property
    def manifest(self):
        cap = capability(self.key)
        return AgentManifest(
            id="personal." + self.key,
            name=NAMES[self.key],
            version="1.0.0",
            capabilities=[
                Capability(
                    id=cap, name=NAMES[self.key], description="Synthetic read", risk_level="LOW"
                )
            ],
            requested_permissions=[cap],
        )

    def execute(self, context, input_data):
        self.guard.require(context)
        cap = capability(self.key)
        if input_data or context.granted_capabilities != frozenset({cap}):
            raise Rejected()
        findings = []
        for _ in range(2):
            if self.cancel.is_set():
                raise Rejected()
            result = self.dispatcher.invoke(
                ToolRequest(
                    capability_id=cap, arguments={"offset": len(findings)}, run_id=context.run_id
                ),
                context.run_id,
            )
            page = result.result
            if (
                result.status != ToolStatus.SUCCESS
                or set(page) != {"rows", "more"}
                or type(page["rows"]) is not tuple
                or not 1 <= len(page["rows"]) <= 2
                or type(page["more"]) is not bool
                or self.cancel.is_set()
            ):
                raise Rejected()
            for row in page["rows"]:
                self.guard.require(context)
                pos = len(findings) + 1
                if pos > len(FEEDS[self.key]) or row != FEEDS[self.key][pos - 1]:
                    raise Rejected()
                advice = (
                    assess_text(REQUESTS[row[1]], self.facade, context)
                    if self.key == "approval"
                    else None
                )
                findings.append(project(self.key, row, pos, advice))
            if not page["more"]:
                rows = tuple(findings)
                verify_rows(self.key, rows)
                return self.guard.deliver(context, rows)
        raise Rejected()


def verify_rows(key, rows):
    if type(rows) is not tuple or len(rows) != len(FEEDS[key]):
        raise Rejected()
    for i, (x, row) in enumerate(zip(rows, FEEDS[key], strict=True), 1):
        if type(x) is not Finding or x != project(key, row, i, x.advice):
            raise Rejected()


def run_feed(key, *, grants=None, cancel=None, protected=False):
    from .host import Host

    if type(key) is not str or key not in NAMES or grants is not None:
        raise Rejected()
    return Host(cancel, protected=protected).execute("personal." + key)
