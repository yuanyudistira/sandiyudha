"""Reviewed build enrollment only. No URL, credential or client injection."""

import json
import re
from dataclasses import dataclass
from http.client import HTTPSConnection
from uuid import UUID

from .office_lab import CLIENT, ISSUER, LIST, OID, ROOT, TENANT, require
from .review import unique


@dataclass(frozen=True, slots=True)
class Enrollment:
    tenant: str
    client: str
    oid: str


LIVE: Enrollment | None = None


def authorize(profile):
    require(type(profile) is Enrollment and LIVE is profile)
    for value in (profile.tenant, profile.client, profile.oid):
        require(str(UUID(value)) == value and value not in (TENANT, CLIENT, OID))


def public_client(profile):
    authorize(profile)
    import msal

    return msal.PublicClientApplication(
        profile.client,
        authority="https://login.microsoftonline.com/" + profile.tenant,
        token_cache=msal.SerializableTokenCache(),
        instance_discovery=False,
        timeout=12,
    )


def read(profile, url, *, timeout, token, redirects, prefer):
    authorize(profile)
    require(0 < timeout <= 15 and redirects is False and prefer == "text")
    require(
        url in (ROOT + "?$select=id", LIST)
        or re.fullmatch(re.escape(ROOT) + r"/messages/[A-Za-z0-9_=-]{1,256}\?\$select=id,body", url)
        or re.fullmatch(re.escape(LIST) + r"&\$skiptoken=[A-Za-z0-9_=-]{1,512}", url)
    )
    conn = HTTPSConnection("graph.microsoft.com", timeout=timeout)
    try:
        authorize(profile)
        conn.request(
            "GET",
            url.removeprefix("https://graph.microsoft.com"),
            headers={
                "Authorization": "Bearer " + token,
                "Prefer": 'outlook.body-content-type="text"',
                "Accept": "application/json;odata.metadata=none",
            },
        )
        response = conn.getresponse()
        require(
            response.status == 200 and response.headers.get_content_type() == "application/json"
        )
        raw = response.read(131073)
        require(len(raw) <= 131072)
        authorize(profile)
        return 200, json.loads(raw.decode(), object_pairs_hook=unique)
    finally:
        conn.close()


class Synthetic:
    client_id = CLIENT

    def __init__(self):
        self.accounts = []

    def get_accounts(self):
        return self.accounts.copy()

    def remove_account(self, account):
        self.accounts.remove(account)

    def acquire_token_interactive(self, **options):
        self.accounts = [
            {"local_account_id": OID, "realm": TENANT, "environment": "login.microsoftonline.com"}
        ]
        return {
            "token_type": "Bearer",
            "scope": "User.Read Mail.Read",
            "access_token": "synthetic-only",
            "expires_in": 120,
            "id_token_claims": {"tid": TENANT, "oid": OID, "aud": CLIENT, "iss": ISSUER + "/v2.0"},
        }

    def acquire_token_silent_with_error(self, scopes, account):
        require(account in self.accounts)
        return self.acquire_token_interactive()


def fixture():
    def get(url, **opts):
        return 200, {
            ROOT + "?$select=id": {"id": OID},
            LIST: {"value": [{"id": "seed", "subject": "Lab review"}]},
            ROOT + "/messages/seed?$select=id,body": {
                "id": "seed",
                "body": {
                    "contentType": "text",
                    "content": "Review email from the test team tomorrow",
                },
            },
        }[url]

    return Synthetic(), get
