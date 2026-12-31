# Personal gateway lab

See [OA-R1](../../docs/reviews/OA_R1.md) for the current session and review controls. The supported online modes are Workspace, Benchmark, N005 and CA01. Personal is disabled. Do not start a new session without approval of the associated synthetic inputs, network observation and spending limits.

```powershell
.\ops\oa\Start-Assistant.ps1 -Mode Workspace -IdleSeconds 1800 -MaxSessionSeconds 28800
```

Use a standard local console. Confirm the approved scope and enter the key only at the hidden prompt. Active user edits, case selection and review actions reset the idle timer. The absolute lifetime is fixed. The workspace closes access on expiry, Emergency stop or loss of the observer. Close the window to finish the launcher. Select the local review button for supported synthetic text outside the cloud allowlist.

**Cost evidence.** The displayed USD amount uses token counts returned by the model. The session reserves USD 0.002 before each attempt, including attempts that fail. Neither the estimated charge nor the reservation is a provider invoice. Reconcile the authorized project and time interval with [OpenAI usage and costs](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs) through the account owner. Do not collect credentials or raw prompts in the review evidence.

Windows x64, CPython 3.12.13, uv 0.11.27. The proxy environment has 146 distributions including LiteLLM 1.116.0. Both dependency lists are independent of the application lock. Windows SHA-256 pins cover wheel resolution. The separate client installs the historical SandiRaksa 1.1.0.dev6 wheel (SHA-256 fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b) with client-privacy-windows.lock. No model weights are required.

The 2026-12-30 release review checked the 100 most recent public advisories against 1.116.0. No matching affected range was found in that set. This check covers the project advisories, with transitive dependency risk remaining. Release hashes for litellm and litellm-proxy respectively are 097240ad3000488678a7c6924a24a077f8cbf28123b17ee407e6b18e28840a47 and a0f309da6b40710f045b4fcf99c7192398213818a2a7262e99e5df0a303d6435. [Advisories](https://github.com/BerriAI/litellm/security/advisories) · [Release](https://github.com/BerriAI/litellm/releases/tag/v1.116.0) · [PyPI](https://pypi.org/project/litellm/1.116.0/)

Run .\ops\oa\Install-Gateway.ps1 once in a clean checkout. Run .\ops\oa\Test-Gateway.ps1 for a temporary authenticated offline startup with denial controls. Start-Gateway.ps1 starts a supervised offline service. Stop-Gateway.ps1 closes the owned control pipe from the same console. Only the launcher owns its child process. Port 4000 must be free. An occupied port fails startup.

The database-free instance uses an internal random administrative key. Its outer ASGI boundary accepts a different session token and exposes only readiness and the fixed JSON completion contract. The one-worker process suppresses logs and checks effective configuration, built-in callbacks and the single route. The Python audit hook supplements independent observation. Same-user processes share a trust boundary. [Configuration](https://docs.litellm.ai/docs/proxy/configs) · [Virtual keys](https://docs.litellm.ai/docs/proxy/virtual_keys)

The OpenAI snapshot is gpt-4o-mini-2024-07-18. At USD 0.15 and 0.60 per million input and output tokens respectively, 4096 input and 512 output tokens estimate USD 0.0009216 per call. Reserve USD 0.002 per attempted call, up to 105 distinct approved prompts or USD 0.21. The approved session estimate ceiling is USD 0.25. Provider billing may differ. No retry or fallback. OpenAI API training is opt-in. Abuse monitoring logs may persist for up to 30 days. Prompt caching is automatic for eligible prompts. [Model](https://developers.openai.com/api/docs/models/gpt-4o-mini) · [Data controls](https://developers.openai.com/api/docs/guides/your-data) · [Caching](https://developers.openai.com/api/docs/guides/prompt-caching)

The disabled Anthropic example requires separate review of retention, schema, pricing and spending. Enterprise remains unconfigured. [Haiku](https://platform.claude.com/docs/en/models/haiku-4-5/overview) · [Retention](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data)
