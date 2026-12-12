# Reviewed module plan

NextSetup lists a pinned public module catalog and the requested standard modules
before the operator starts anything. The catalog is inventory, not an execution
manifest. It supplies no image, Docker arguments, credentials, or remote URLs
to the installer. On this release only the reviewed local core preview can run.

- NextLife, NextID, NextRole and NextLog are locked on when the local selected
  preview supports them. NextDesign is bundled with the gateway, not a separate
  container. Database dependencies remain managed by the existing installer.
- Required but unavailable modules stay visible, off and locked. A limited
  preview is never called a complete institutional installation. The operator
  must explicitly accept starting just the available core.
- Requested names without a verified mapping remain listed separately. NextStore
  is not silently changed to NextStorage; NextRouteMap is not silently changed
  to NextRoadmap. NextWork has no independently verified catalog entry here.
- The existing Harran source preview is shown only if it can be offered. Its
  pinned runner also starts NextNotify as a required module and verifies its
  health before browser review. The Default preview does not start NextNotify.
  The local wizard does not deploy over SSH or start reference institution profiles.

The paired wizard reads the plan from its local server. The server independently
recomputes the selected target/profile plan and rejects changed approvals,
missing baseline modules, duplicates or injected modules before contacting Docker.
No existing installation is started, stopped or modified merely by viewing,
selecting a profile or reviewing the plan.
