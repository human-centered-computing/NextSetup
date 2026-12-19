# NextSetup required core acceptance

NextLife, NextDesign, NextID, NextRole, NextLog, NextSupport, NextVoice, NextOrg,
NextProject, NextResult, NextAI, NextShield, NextDeveloper, NextHuman,
NextContribution, NextLedger, NextNotify, NextStorage, NextVote and NextAgora
are mandatory. Infrastructure, the setup controller and monitoring are
tracked separately, not counted as product modules. Only separately reviewed
optional releases can become selectable.

Red is **not started** or **error** (distinct labels); yellow is **fetching**,
**installing** or **checking**; green means verified healthy. An image digest,
a created container, and a legacy smoke check are each insufficient. The
five-module local smoke fixture does not satisfy this gate. NextAgora needs a
reviewed registry image and runtime contract; NextShield requires the Java
independent service and successful runtime checks, not the Python pilot.
No twenty-module runtime has been accepted yet: the guided UI reviews the
list without touching Docker and rejects legacy start requests.

Only after the same installation verifies all 20, show NextLife's protected
`/home` (Çalışma Alanım), where the existing administrator uses NextID's
normal sign-in. Do not collect or retain admin passwords in NextSetup. Do not
bypass authentication or equate a health check with a sign-in test.

A future runtime controller must reject stop/remove of any required module and
must preserve volumes during upgrades. The guided prototype does not expose
runtime mutation endpoints or perform any upgrade.

## Review the setup design without installing

From the NextSetup repository, run:

```sh
python3 bootstrap/render-module-preview.py --language tr > nextsetup-review.html
```

Open the resulting file in your browser. Use `--language en` for English.
The file uses the same renderer and initial module status as the guided
wizard. It is self-contained: opening it downloads nothing, asks for no
credentials and does not contact Docker. The six category labels match
the NextDesign menu and active catalogue (source snapshot `9a55a2b`);
NextLife itself is shown in Analysis & System as the foundation of the
installation rather than a separate NextDesign menu module.
