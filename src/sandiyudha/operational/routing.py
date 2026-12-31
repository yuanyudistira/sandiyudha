"""Preflight decisions only. No endpoint discovery, fallback, network or credential access."""

import re
from dataclasses import dataclass
from enum import StrEnum
from time import monotonic
from urllib.parse import urlsplit

from sandiyudha.personal.extract import Rejected

from .profiles import MOCK, PERSONAL, Mode, Profile

REQUIRED = frozenset({"structured_output", "advisory_review"})


class Route(StrEnum):
    OFFLINE = "offline"
    PERSONAL = "personal-cloud"
    ENTERPRISE = "enterprise-private"


@dataclass(frozen=True, slots=True)
class Trust:
    endpoint: str
    identity: str
    principal: str
    model: str
    classification: str
    network: str


@dataclass(frozen=True, slots=True)
class Health:
    endpoint: str
    identity: str
    principal: str
    model: str
    network: str
    tls_verified: bool
    authenticated: bool
    observed: bool
    capabilities: frozenset[str]
    checked_at: float


@dataclass(frozen=True, slots=True)
class Decision:
    route: Route
    status: str
    reason: str


def valid_endpoint(endpoint):
    try:
        url = urlsplit(endpoint)
        return (
            url.scheme == "https"
            and url.hostname is not None
            and re.fullmatch(r"[a-z0-9][a-z0-9.-]*[a-z0-9]", url.hostname) is not None
            and url.netloc == url.hostname
            and url.path in ("", "/v1")
            and not url.query
            and not url.fragment
            and endpoint == "https://" + url.hostname + url.path
        )
    except ValueError:
        return False


def preflight(profile, classification, *, trust=None, health=None, clock=monotonic):
    """Evaluate host-supplied evidence. A positive preflight cannot authorize dispatch."""
    if profile is MOCK:
        if classification != "PUBLIC":
            raise Rejected()
        return Decision(Route.OFFLINE, "LOCAL_ONLY", "NO_NETWORK")
    if type(profile) is not Profile or profile.mode not in (Mode.PERSONAL, Mode.ENTERPRISE):
        raise Rejected()
    if profile is PERSONAL:
        route = Route.PERSONAL
        if (
            classification != "PUBLIC"
            or type(trust) is not Trust
            or trust.endpoint != PERSONAL.endpoint
            or trust.identity != PERSONAL.destination
            or trust.network != "loopback"
        ):
            raise Rejected()
    elif profile.mode is Mode.ENTERPRISE:
        route = Route.ENTERPRISE
        if (
            type(trust) is not Trust
            or not valid_endpoint(profile.endpoint)
            or trust.network not in ("office", "approved_vpn")
            or profile.destination != trust.identity
        ):
            raise Rejected()
    else:
        raise Rejected()
    if (
        type(health) is not Health
        or not profile.tls
        or not trust.identity
        or not trust.principal
        or not trust.model
        or trust.classification != classification
        or profile.classification != classification
        or trust.endpoint != profile.endpoint
        or trust.model != profile.upstream_model
        or health.endpoint != trust.endpoint
        or health.identity != trust.identity
        or health.principal != trust.principal
        or health.network != trust.network
        or health.model != trust.model
        or health.authenticated is not True
        or health.tls_verified is not True
        or health.observed is not True
        or type(health.capabilities) is not frozenset
        or not health.capabilities >= REQUIRED
        or not 0 <= clock() - health.checked_at <= 15
    ):
        raise Rejected()
    if route is Route.ENTERPRISE:
        return Decision(route, "BLOCKED", "SEPARATE_ENTERPRISE_APPROVAL_REQUIRED")
    return Decision(route, "FIXED_CASE_ONLY", "EXISTING_MISSION_ADMISSION_REQUIRED")
