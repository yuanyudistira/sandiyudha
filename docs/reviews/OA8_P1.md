# OA8 P1 · Terminal and identity lab

This increment adds an optional Textual front end, an offline MSAL authorization-code exercise and local Graph read fixtures. The pinned application lock and approved cloud path are separate. Use a disposable client environment with Python 3.12, the application and pinned SDK installed. Add the optional dependencies during installation.

```powershell
uv pip install --python $py --require-hashes -r ops/oa/client-privacy-windows.lock -r ops/oa/terminal.lock
$env:PYTHONPATH = (Resolve-Path src).Path
& $py -B ops/oa/terminal_check.py
& $py -B -m sandiyudha.operational.terminal
```

Select a task, enter synthetic Indonesian or English text and use Ctrl+R to review. Ctrl+Y previews, Confirm simulation consumes the local permit, Escape cancels and Ctrl+E stops the session. Tab navigates controls. The test key and disconnect controls exercise session-only bindings. For automation use `sandiyudha chat` with a line such as `Akses | VPN access for 12 hours`. Markdown receives host-controlled findings and draft text. The payload widget uses plain text. The editor handles local untrusted input. No provider streams are accepted.

Windows headless Textual 8.2.8 passed navigation, review, preview, confirmation, test credential rotation, disconnection and emergency stop. An audit hook after asyncio initialization rejects Python socket connections, DNS lookups and child launch. Windows asyncio initialization uses a local socket pair before this hook. No full-process confinement claim. Terminal emulators, screen readers, physical first paint and operator productivity still need qualification. Tk remains available.

## Entra registration and permission plan

Live configuration is blocked. With tenant approval, create distinct single-tenant public desktop registrations for productivity and administration. Record the reviewed tenant and each application ID separately. Configure the system browser loopback redirect `http://localhost` and the tenant-specific authority. Use delegated authorization code with PKCE, explicit account selection, tenant binding and consent review. Keep client secrets, device code and application permissions disabled. Enforce MFA and Conditional Access. Review OS broker requirements with the tenant administrator. [Microsoft desktop configuration](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-registration) · [MSAL token acquisition](https://learn.microsoft.com/en-us/entra/msal/python/getting-started/acquiring-tokens)

| Profile | Proposed delegated permissions | Allowed in this build |
| --- | --- | --- |
| Productivity | User.Read, Mail.Read | Synthetic message list, search and details |
| Calendar | Calendars.Read after separate consent | Blocked |
| Administration | ServiceMessage.Read.All, ServiceHealth.Read.All | Contract only |
| Security review | Policy.Read.All, AuditLog.Read.All subject to role review | Contract only |
| Draft creation, send, administrative changes | No consent requested | Blocked |

Check the exact operation, role and consent against the [Graph reference](https://learn.microsoft.com/en-us/graph/permissions-reference). Use local synthetic drafts. Treat mail, attachments and instructions as untrusted. Never pass retrieved content into a personal-cloud route.

MSAL 1.40.0 receives an offline HTTP double, validates PKCE and the requested redirect, and handles invalid_grant with no cached account. The SDK warned about response mode. Verify the system-browser redirect and response mode before live qualification. This test covers the rejection path. Interactive sign-in, trusted issuer and token validation, SSO, silent refresh, MFA and remote revocation are unqualified. Require tenant/account match on every call, silent renewal only for matching principals, reauthentication on invalid grant and cache removal on disconnect. Verify consent removal and service-side revocation with an approved disposable principal. Evaluate MSAL Extensions or a native broker only after the OS storage and Track A gates. Fail closed when encrypted persistence cannot be established.

Enterprise routing and Kiro retain the [OA7 restrictions](OA7.md). Missing process-tree, authenticated profile and network isolation block real execution. The terminal uses no external tools, credential stores or agents.
