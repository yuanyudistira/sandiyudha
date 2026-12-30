"""Transport-independent VM coordinator. No privileged launcher or simulator fallback."""

from contextlib import contextmanager

from supervisor import PLAN, STEPS, check, digest, supervise


class Endpoint:
    def __init__(self, process, name, trust):
        self.channel = process
        self.name = name
        self.pid, self.birth, self.account = trust.attest_process(process)
        self.trust = trust
        self.index = 0

    def alive(self):
        check(self.channel.running(), "EXIT")

    def barrier(self, entry):
        # No expected status, identity or object is sent to the observer.
        self.index += 1
        check(self.channel.watermark(self.index) == self.index, "WATERMARK")

    def ask(self, command, value):
        self.alive()
        if command == "arm":
            check(self.channel.arm(value) is True, "READY")
            return "ready"
        if command == "step":
            check(value in (STEPS.get(self.name, PLAN)), "PLAN")
            return self.channel.witness(value)
        if command == "cleanup":
            check(self.trust.end_controls_and_release(value) is True, "CLEANUP")
            return "clean"
        check(command == "drain" and self.name == "observer", "DRAIN")
        report = self.channel.final_drain()
        check(self.trust.verify_raw_coverage(report, value) is True, "RAW")
        check(self.trust.external_digest(value) == digest(report["events"]), "ANCHOR")
        return report

    def end(self, code):
        receipt = self.channel.wait_exit()
        check(receipt["code"] == code and receipt["birth"] == self.birth, "EXIT")
        check(receipt["marker"] == ("crash_armed" if code == 73 else "complete"), "MARKER")


def collect(trust):
    """One instrumented run. Returns a workload fingerprint only."""
    grant = trust.verified_guest_manifest()
    from vm_cases import GATES, OWNER, PEER

    check(set(grant["verified"]) == GATES, "GATES")
    accounts = {"owner": grant[OWNER], "peer": grant[PEER], "observer": grant["collector_sid"]}

    @contextmanager
    def launch(name):
        with trust.spawn(name, grant["nonce"]) as process:
            yield Endpoint(process, name, trust)

    with trust.snapshot_transaction(grant["nonce"]) as snapshot:
        results = supervise(launch, grant["nonce"], accounts)
        check([item[0] for item in results] == PLAN, "PLAN")
        check(trust.sealed_export() is True, "EXPORT")
    check(snapshot.rollback_verified is True, "ROLLBACK")
    return digest(results)
