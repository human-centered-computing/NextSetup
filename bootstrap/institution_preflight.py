"""Read only the approved institution release contract from private GitHub."""
import base64
import binascii
import subprocess
import tempfile
from pathlib import Path

APPROVED = {"harran.edu.tr"}
REPO = "/repos/human-centered-computing/nextconfig"
REQUIRED = {"nextlife", "nextid", "nextrole", "nextlog", "nextmonitor", "gateway"}

def institution_preflight(profile, env, resolver, *, run=subprocess.run):
    if profile not in APPROVED:
        return "REFERENCE_ONLY"
    # GitHub may intentionally return 404 for a private, inaccessible repository.
    args = ["gh", "api", "--hostname", "github.com"]
    endpoint = f"{REPO}/contents/{profile}/install-profile.json?ref=main"
    try:
        record = run([*args, endpoint, "--jq", ".content"], capture_output=True, text=True, env=env, timeout=8)
        if record.returncode:
            access = run([*args, REPO, "--jq", ".full_name"], capture_output=True, text=True, env=env, timeout=5)
            if access.returncode:
                return "NEXTCONFIG_UNAVAILABLE"
            return "PACKAGE_MISSING" if "404" in record.stderr else "NEXTCONFIG_UNAVAILABLE"
        if len(record.stdout) > 100_000:
            return "PACKAGE_INVALID"
        body = base64.b64decode("".join(record.stdout.splitlines()), validate=True)
        with tempfile.TemporaryDirectory(prefix="nextsetup-profile-") as root:
            directory = Path(root) / profile
            directory.mkdir(mode=0o700)
            file = directory / "install-profile.json"
            file.touch(mode=0o600, exist_ok=False)
            file.write_bytes(body)
            plan = resolver(Path(root), profile)
        modules = {m["id"] for m in plan["modules"]}
        if not REQUIRED.issubset(modules):
            return "PACKAGE_INCOMPLETE"
        # A valid inventory is not yet a verified Compose/runtime release.
        return "RUNTIME_NOT_VERIFIED"
    except (OSError, subprocess.TimeoutExpired):
        return "NEXTCONFIG_UNAVAILABLE"
    except (ValueError, KeyError, TypeError, binascii.Error):
        return "PACKAGE_INVALID"
