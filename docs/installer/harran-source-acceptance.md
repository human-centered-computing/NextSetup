# Harran development installation: acceptance checks

Harran is a development configuration, not a live deployment. Use Mac/Linux
local workspaces and new test data. Do not infer install readiness from catalog
visibility or from a component image running on its own.

| Order | Check | Stop or proceed |
| --- | --- | --- |
| 1 | Start from a clean GitHub checkout. Verify the pins used in that run against the actual GitHub revisions. | If a browser shows the old wizard, check its version and process rather than testing that screen again. |
| 2 | Validate the institution authorization catalog with the **same pinned NextRole source** before starting Docker. | If `ROLE_CATALOG_INCOMPATIBLE` appears, fix the source/catalog pairing before retrying. `UI_ONLY` is presentation metadata, not an API grant. |
| 3 | Verify the portal, institution branding and module registry on a closed local network. | A page loading does not prove identity, permissions or logging. |
| 4 | Verify NextID on a new database, then test sign-in, any required first-run password/MFA flow, callback, and sign-out. | A working issuer or visible login form is not a successful login. Never weaken the institution's access policy to make a smoke test pass. |
| 5 | Verify NextRole and NextLog in that same installation with fresh test data; verify continued access through NextMonitor. | A passing process health check is not proof of authorization, audit delivery, or handoff. |
| 6 | Repeat the approved install using the actual NextSetup entry point on an isolated machine. | Only then enable the institution release for that supported target. A separately started Compose test is not NextSetup acceptance. |

For a retry, record the failing stage, the evidence, and the one variable that
will change; keep already verified stages distinct. Develop and test source code
first. Publish deployable images only after the source checks and release scope
are established. Report failures without credentials, private URLs or raw logs.
