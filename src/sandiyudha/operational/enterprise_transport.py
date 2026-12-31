"""Single-use enterprise requests. No external destination enrolled."""

import hashlib
import json
import ssl
from dataclasses import dataclass, replace
from http.client import HTTPSConnection
from threading import Lock
from time import monotonic
from types import MappingProxyType
from urllib.parse import urlsplit

from sandiyudha.personal.extract import Rejected

from .approval import encode
from .profiles import ENTERPRISE
from .review import unique
from .routing import REQUIRED, Health, Trust, preflight, valid_endpoint

ADMIN = MappingProxyType(
    {
        "health": ("/v1.0/admin/serviceAnnouncement/healthOverviews", "ServiceHealth.Read.All"),
        "messages": ("/v1.0/admin/serviceAnnouncement/messages", "ServiceMessage.Read.All"),
        "policies": ("/v1.0/identity/conditionalAccess/policies", "Policy.Read.All"),
    }
)


@dataclass(frozen=True)
class Enrollment:
    trust: Trust
    certificate: str
    reference: str
    generation: int
    wire_digest: str


ENROLLED: Enrollment | None = None


def require(value):
    if not value:
        raise Rejected()


def admin_request(operation, profile, permission):
    require(profile == "admin" and operation in ADMIN and ADMIN[operation][1] == permission)
    return ("GET", "https://graph.microsoft.com" + ADMIN[operation][0])


def exchange(conn, path, key, certificate, check, wire=None):
    try:
        check()
        conn.connect()
        peer = conn.sock.getpeercert(binary_form=True)
        require(hashlib.sha256(peer).hexdigest() == certificate)
        conn.auto_open = False
        check()
        conn.request(
            "GET" if wire is None else "POST",
            path,
            body=wire,
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        require(
            response.status == 200 and response.headers.get_content_type() == "application/json"
        )
        data = response.read(16385)
        check()
        require(len(data) <= 16384)
        result = json.loads(data.decode(), object_pairs_hook=unique)
        require(type(result) is dict)
        return result
    finally:
        conn.close()


class Enterprise:
    def __init__(self, connections):
        self.manager = connections
        self.lock = Lock()
        self.used = False
        self.rev = connections.revision

    def dispatch(self, stop, grant):
        with self.lock:
            profile = ENROLLED
            require(profile is not None and not self.used)
            self.used = True
        trust = profile.trust
        require(
            valid_endpoint(trust.endpoint)
            and trust.classification == "PUBLIC"
            and trust.network in ("office", "approved_vpn")
        )
        host = urlsplit(trust.endpoint).hostname
        start = monotonic()

        def check():
            require(
                ENROLLED is profile
                and not stop.is_set()
                and self.rev == self.manager.revision
                and not self.manager._closed
                and monotonic() - start < 15
            )
            require(
                self.manager.network_evidence is not None
                and self.manager.enterprise_credentials is not None
            )
            require(self.manager.network_evidence.matches(trust.network, profile.generation))

        check()
        wire = grant.consume(profile.generation)
        require(
            type(wire) is bytes
            and len(wire) <= 2000
            and hashlib.sha256(wire).hexdigest() == profile.wire_digest
        )
        payload = json.loads(wire, object_pairs_hook=unique)
        require(
            encode(payload).encode() == wire
            and payload["model"] == trust.model
            and set(payload) == {"model", "messages", "max_tokens"}
            and payload["max_tokens"] == 512
        )
        from .gateway import inspect_text, privacy

        inspect_text(privacy(), wire.decode())
        check()
        key = self.manager.enterprise_credentials.consume(profile.reference, profile.generation)

        def request(suffix, body=None):
            check()
            conn = HTTPSConnection(
                host,
                context=ssl.create_default_context(),
                timeout=min(8, 15 - (monotonic() - start)),
            )
            return exchange(
                conn, urlsplit(trust.endpoint).path + suffix, key, profile.certificate, check, body
            )

        data = request("/session")
        require(
            data
            == {
                "identity": trust.identity,
                "principal": trust.principal,
                "model": trust.model,
                "capabilities": sorted(REQUIRED),
            }
        )
        health = Health(
            trust.endpoint,
            data["identity"],
            data["principal"],
            data["model"],
            trust.network,
            True,
            True,
            True,
            REQUIRED,
            start,
        )
        target = replace(
            ENTERPRISE,
            endpoint=trust.endpoint,
            destination=trust.identity,
            upstream_model=trust.model,
        )
        preflight(target, "PUBLIC", trust=trust, health=health)
        result = request("/chat/completions", wire)
        require(result.get("model") == trust.model)
        check()
        # Quarantine content until the enterprise-specific output contract is approved.
        return "RESPONSE_QUARANTINED"
