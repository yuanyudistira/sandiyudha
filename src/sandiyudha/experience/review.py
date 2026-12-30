"""Terminal-only synthetic advice. No file or clipboard output."""

import contextlib
import sys

from sandiyudha.agents.review.catalog import select
from sandiyudha.agents.review.rules import GAP, label
from sandiyudha.bootstrap import compose_review
from sandiyudha.contracts.review import AGENT_ID, ReviewSelection


def render(out):
    facts = out["facts"]

    def field(name):
        v = facts[name]
        return "UNKNOWN" if v is None else v

    def labels(key):
        return ", ".join(out[key]) or "NONE"

    def finding(f):
        return f"{label(f['code'], f['source'])} [{f['rule']} / {f['source']}]"

    missing = [finding(f) for f in out["findings"] if f["code"] in GAP]
    risks = [finding(f) for f in out["findings"] if f["code"] not in GAP]
    lines = [
        "SYNTHETIC ADVICE ONLY - NO APPROVAL OR ACTION",
        f"Request: {out['case_id']} / {field('category')}",
        f"Subject: {field('subject')} ({field('identity')})",
        f"Purpose: {field('purpose')} | Scope: {field('scope')}",
        f"Duration (hours): {field('hours')} | Expiry (+hours): {field('expiry')}",
        f"Justification: {field('justification')}",
        f"Policy: {out['policy']} / {out['rule'] or 'UNSUPPORTED'}",
        f"Required roles: {labels('required_roles')}",
        f"Supported roles: {labels('supported_roles')}",
        f"Required evidence: {labels('required_items')}",
        f"Supported evidence: {labels('supported_items')}",
        "Missing requirements: " + ", ".join(missing or ["NONE"]),
        "Risk and safety findings: " + ", ".join(risks or ["NONE"]),
        f"Recommendation: {out['disposition']}",
        "Suggested response:",
        out["suggested_response"],
        "END OF ADVICE",
        "",
    ]
    return "\n".join(lines)


def execute(args):
    listing = args == ["review", "list"]
    if not listing:
        if len(args) != 3 or args[:2] != ["review", "run"]:
            return 2
        try:
            key = ReviewSelection(case_id=args[2]).case_id
        except ValueError:
            return 2
    if not sys.stdout.isatty():
        return 1
    if listing:
        frame = "".join(f"C{i:02}  {select(f'C{i:02}')[0].category}\n" for i in range(1, 37))
    else:
        host = compose_review()
        outcome = host.execute("synthetic", AGENT_ID, {"case_id": key})
        if not outcome.is_success or host.run_registry.total_count:
            return 1
        frame = render(outcome.result.output)
    if len(frame.encode("ascii")) > 4096 or sys.stdout.write(frame) != len(frame):
        return 1
    sys.stdout.flush()
    return 0


def command(args):
    try:
        status = execute(args)
    except KeyboardInterrupt:
        status = 130
    except Exception:
        status = 1
    if status:
        codes = {1: "REVIEW_UNAVAILABLE", 2: "INVALID_REVIEW_ARGUMENTS", 130: "REVIEW_INTERRUPTED"}
        with contextlib.suppress(OSError):
            print(codes[status], file=sys.stderr)
    return status
