# NextLife developer setup

This creates a separate loopback-only NextLife, NextDesign and NextID baseline with synthetic data. It does not install all optional module services. Choose a module from the NextDeveloper catalog and follow its repository instructions after this starter stack is running.

With Docker and Python 3 available, clone the approved NextSetup, NextLife, NextDesign and NextRole repositories. From a fresh NextSetup checkout, substitute your local checkout paths:

```sh
bash examples/developer/run.sh ../nextlife ../nextdesign ../nextrole
```

Open http://nextlife.localhost:18090/. For a separate preview, pass an unused state directory and a different port as the last two arguments. Sign in with `superadmin` and the unique password in the private `credentials.txt` file. It is generated once per installation, never printed by the installer, and must not be committed or shared. Every service port exposed to the host is bound to loopback. The administrator is scoped to this disposable NextID realm; it has no master-realm or institutional access. Module roles come from the exact downloaded NextRole catalog and cover entries marked implemented, not planned capabilities or uninstalled services. Some features still require synthetic records, module-specific prerequisites or a separate consent/confirmation step.

For updates, keep the same private state and database volume, pull the relevant GitHub checkouts, and run the same command again. Do not delete the volume to pick up new module-role definitions. Added module roles require an explicit local realm provisioning step before that feature can be tested. Never use real institutional data, live connector credentials, or a shared administrator password in this profile.
