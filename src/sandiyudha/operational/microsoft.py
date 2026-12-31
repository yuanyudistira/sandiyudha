"""Microsoft delegated contracts. All identity and Graph responses are synthetic."""

import json
from dataclasses import dataclass
from types import MappingProxyType
from urllib.parse import parse_qs, urlsplit

from sandiyudha.personal.extract import Rejected

TENANT = "00000000-0000-4000-8000-000000000001"
ORIGIN = "https://login.microsoftonline.com/" + TENANT
CLIENTS = MappingProxyType(
    {
        "office": "00000000-0000-4000-8000-000000000002",
        "admin": "00000000-0000-4000-8000-000000000003",
    }
)
READ = MappingProxyType(
    {
        "mail": ("office", "Mail.Read", "Review email from the test team tomorrow"),
        "search": ("office", "Mail.Read", "Review email from the test team tomorrow"),
        "message": ("office", "Mail.Read", "Review email from the test team tomorrow"),
        "calendar": ("office", "Calendars.Read", "Meeting minutes: confirm tomorrow"),
        "health": ("admin", "ServiceHealth.Read.All", "synthetic health advisory"),
        "notices": ("admin", "ServiceMessage.Read.All", "synthetic notice"),
        "policy": ("admin", "Policy.Read.All", "Conditional Access for two users every 8 hours"),
        "reports": ("admin", "AuditLog.Read.All", "synthetic report"),
    }
)


@dataclass(frozen=True, slots=True)
class MockResponse:
    payload: dict
    status_code: int = 200

    @property
    def text(self):
        return json.dumps(self.payload)

    def json(self):
        return self.payload


class OfflineHTTP:
    """MSAL receives no network client or real identity."""

    def get(self, url, **kwargs):
        if url != ORIGIN + "/v2.0/.well-known/openid-configuration":
            raise Rejected()
        return MockResponse(
            {
                "authorization_endpoint": ORIGIN + "/oauth2/v2.0/authorize",
                "token_endpoint": ORIGIN + "/oauth2/v2.0/token",
                "issuer": ORIGIN + "/v2.0",
            }
        )

    def post(self, url, **kwargs):
        if url != ORIGIN + "/oauth2/v2.0/token" or not kwargs["data"].get("code_verifier"):
            raise Rejected()
        return MockResponse({"error": "invalid_grant"}, 400)


def exercise_pkce():
    import msal

    app = msal.PublicClientApplication(
        CLIENTS["office"],
        authority=ORIGIN,
        http_client=OfflineHTTP(),
        instance_discovery=False,
        token_cache=msal.TokenCache(),
    )
    flow = app.initiate_auth_code_flow(
        ["Mail.Read", "User.Read"], redirect_uri="http://localhost", prompt="select_account"
    )
    url = urlsplit(flow["auth_uri"])
    query = parse_qs(url.query)
    if (
        url.hostname != "login.microsoftonline.com"
        or query.get("code_challenge_method") != ["S256"]
        or not query.get("nonce")
        or not query.get("state")
        or query.get("redirect_uri") != ["http://localhost"]
    ):
        raise Rejected()
    result = app.acquire_token_by_auth_code_flow(
        flow, {"state": flow["state"], "code": "synthetic"}
    )
    if result.get("error") != "invalid_grant" or app.get_accounts():
        raise Rejected()
    return "REAUTHENTICATION_REQUIRED"


class FixtureGraph:
    """Test-only local reads with a separate role and scope check on every request."""

    def __init__(self, desk, binding):
        if binding.profile not in CLIENTS or binding.tenant != "lab-a":
            raise Rejected()
        self.desk = desk
        self.binding = binding
        self.revision = desk.revision

    def read(self, operation):
        if not self.desk.active() or self.revision != self.desk.revision or operation not in READ:
            raise Rejected()
        profile, scope, fixture = READ[operation]
        if profile != self.binding.profile or scope != "Mail.Read":
            raise Rejected()
        self.desk.connections.check_fixture(self.binding)
        return fixture
