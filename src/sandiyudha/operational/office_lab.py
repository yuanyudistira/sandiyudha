"""Office delegated read rehearsal. No registered production client or network adapter."""

import re
import secrets
from threading import Lock
from time import monotonic

from sandiyudha.personal.extract import Rejected

TENANT = "00000000-0000-4000-8000-000000000001"
CLIENT = "00000000-0000-4000-8000-000000000002"
OID = "00000000-0000-4000-8000-000000000004"
ISSUER = "https://login.microsoftonline.com/" + TENANT
SCOPES = ("User.Read", "Mail.Read")
ROOT = "https://graph.microsoft.com/v1.0/me"
LIST = ROOT + "/mailFolders/inbox/messages?$select=id,subject&$top=20"


def require(ok):
    if not ok:
        raise Rejected()


class Office:
    """No activation path through caller-provided clients or HTTP callbacks."""

    def __init__(self, desk, *, live=False, clock=monotonic):
        from . import office_transport as transport

        self.profile = None
        if live:
            transport.authorize(transport.LIVE)
            self.profile = transport.LIVE
            self._app = None
            from functools import partial

            self._get = partial(transport.read, self.profile)
        else:
            self._app, self._get = transport.fixture()
        self.desk = desk

        self._clock = clock
        self._lock = Lock()
        self._epoch = 0
        self._runtime = Lock()
        self._ids = {}
        self._account = None
        self.state = "DISCONNECTED"

    def disconnect(self):
        with self._lock:
            self._epoch += 1
            self._ids.clear()
            self._account = None
            self.state = "DISCONNECTED"
        with self._runtime:
            self._clear()

    def _clear(self):
        if self._app is None:
            return
        for account in self._app.get_accounts():
            self._app.remove_account(account)

    def perform(self, action, stop, reference=None):
        require(action in ("connect", "list", "body") and self._runtime.acquire(False))
        try:
            with self._lock:
                epoch = self._epoch
                revision = self.desk.revision
            deadline = self._clock() + (120 if action == "connect" else 30)

            from . import office_transport as transport

            profile = self.profile or transport.Enrollment(TENANT, CLIENT, OID)

            def check():
                if self.profile:
                    transport.authorize(self.profile)
                require(
                    epoch == self._epoch
                    and self.desk.active()
                    and not stop.is_set()
                    and revision == self.desk.revision
                    and self._clock() < deadline
                )

            check()
            if self._app is None:
                self._app = transport.public_client(self.profile)
            check()
            require(self._app.client_id == profile.client)
            if action == "connect":
                require(self._account is None and not self._app.get_accounts())
                result = self._app.acquire_token_interactive(
                    scopes=list(SCOPES), prompt="select_account", timeout=110
                )
                claims = result["id_token_claims"]
                require(
                    (claims["tid"], claims["oid"], claims["iss"], claims["aud"])
                    == (
                        profile.tenant,
                        profile.oid,
                        "https://login.microsoftonline.com/" + profile.tenant + "/v2.0",
                        profile.client,
                    )
                )
            else:
                require(self._account is not None)
                result = self._app.acquire_token_silent_with_error(
                    list(SCOPES), account=self._account
                )
            check()
            require(
                result
                and not result.get("error")
                and not result.get("claims")
                and result["token_type"] == "Bearer"  # noqa: S105 - protocol type
                and result["expires_in"] > 30
                and set(result["scope"].split()) == set(SCOPES)
                and type(result.get("access_token")) is str
                and bool(result["access_token"])
                and (self.profile is not None or result["access_token"] == "synthetic-only")  # noqa: S105
            )
            accounts = self._app.get_accounts()
            require(
                len(accounts) == 1
                and accounts[0]["local_account_id"] == profile.oid
                and accounts[0]["realm"] == profile.tenant
                and accounts[0]["environment"] == "login.microsoftonline.com"
                and (self._account is None or self._account == accounts[0])
            )

            def fetch(url):
                check()
                status, data = self._get(
                    url,
                    timeout=min(15, deadline - self._clock()),
                    token=result["access_token"],
                    redirects=False,
                    prefer="text",
                )
                check()
                require(status == 200 and type(data) is dict)
                return data

            require(fetch(ROOT + "?$select=id") == {"id": profile.oid})
            ids = {}
            output = "CONNECTED" if self.profile else "SIMULATED"
            if action == "list":
                rows = []
                url = LIST
                for page in range(2):
                    data = fetch(url)
                    require(type(data["value"]) is list and len(data["value"]) <= 20)
                    for item in data["value"]:
                        key = item["id"]
                        title = item["subject"]
                        require(
                            re.fullmatch(r"[A-Za-z0-9_=-]{1,256}", key)
                            and key not in ids.values()
                            and type(title) is str
                            and title.isprintable()
                            and len(title) <= 256
                        )
                        handle = secrets.token_hex(16)
                        ids[handle] = key
                        rows.append((handle, title))
                    if "@odata.nextLink" not in data:
                        break
                    url = data["@odata.nextLink"]
                    require(
                        page == 0
                        and re.fullmatch(
                            re.escape(LIST) + r"&\$skiptoken=[A-Za-z0-9_=-]{1,512}", url
                        )
                    )
                output = tuple(rows)
            if action == "body":
                key = self._ids[reference]
                data = fetch(ROOT + "/messages/" + key + "?$select=id,body")
                require(data["id"] == key and data["body"]["contentType"] == "text")
                output = data["body"]["content"]
                require(
                    type(output) is str
                    and 0 < len(output.encode()) <= 32768
                    and all(ch.isprintable() or ch in "\r\n\t" for ch in output)
                )
            with self._lock:
                check()
                self.state = "CONNECTED" if self.profile else "SIMULATED"
                self._account = accounts[0].copy()
                self._ids = ids
                return output
        except Exception:
            with self._lock:
                self._ids.clear()
                self._account = None
                if epoch == self._epoch:
                    self.state = "REAUTH_REQUIRED"
            try:
                self._clear()
            except Exception:
                self.state = "CACHE_UNAVAILABLE"
            raise Rejected() from None
        finally:
            self._runtime.release()
