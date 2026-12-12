"""A reviewed inventory is not an execution manifest."""
import hashlib
import hmac
import json
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name("module-inventory.json").read_text(encoding="utf-8"))
HARRAN = "harran.edu.tr"
STANDARD = frozenset({"NextLife","NextID","NextRole","NextLog","NextMonitor","NextNotify","NextHome",
    "NextRouteMap","NextDeveloper","NextCode","NextStore","NextMessage","NextVote","NextLoader"})
UNMAPPED = frozenset({"NextHome","NextRouteMap","NextStore","NextLoader","NextWork"})

# Only these are implemented by current reviewed runners. This is not a GHCR search.
# NextDesign is bundled with the NextLife gateway, not another service.
BASELINE = frozenset({"NextLife", "NextID", "NextRole", "NextLog"})
BUNDLED = frozenset({"NextDesign"})
STARTABLE = BASELINE | BUNDLED
HARRAN_STARTABLE = STARTABLE | {"NextNotify"}
INTEGRATION_PENDING = frozenset({"NextAI","NextCode","NextContribution","NextDeveloper","NextMonitor",
    "NextNotify","NextOrg","NextProject","NextResult","NextShield","NextSupport","NextVoice","NextStorage","NextLedger"})
REFERENCE = frozenset({"NextMessage","NextRoadmap","NextArchitecture","NextOpenSource","NextDevOps",
    "NextAudit","NextConfig","NextHumanCenteredTransformationArchitect","NextSecurity"})

def plan(target, profile, *, harran_available=False):
    if target not in {"local", "remote"}:
        raise ValueError("Unknown target")
    runnable = target == "local" and (profile == "default" or (profile == HARRAN and harran_available))
    mode = ("harran_source_preview" if profile == HARRAN else "default_local_preview") if runnable else "review_only"
    rows = []
    for name in sorted({name for name in CATALOG["modules"] if name.startswith("Next")} | UNMAPPED):
        required = name in STANDARD or name in BUNDLED
        available = runnable and name in (HARRAN_STARTABLE if profile == HARRAN else STARTABLE)
        if available:
            reason = "BUNDLED_GATEWAY" if name in BUNDLED else "VERIFIED_PREVIEW_BASELINE"
        elif name in UNMAPPED:
            reason = "UNMAPPED_NAME"
        elif name in STARTABLE:
            reason = ("REMOTE_FROM_HOST" if target == "remote" else
                      "HARRAN_PREVIEW_UNAVAILABLE" if profile == HARRAN else "REFERENCE_PROFILE")
        elif name in REFERENCE:
            reason = "REFERENCE_MODULE"
        elif name in INTEGRATION_PENDING:
            reason = "NOT_IN_REVIEWED_RUNNER"
        else:
            reason = "NO_REVIEWED_INSTALL_PATH"
        rows.append({"id": name, "required": required, "available": available,
                     "defaultOn": available, "locked": required or not available, "reason": reason})
    body = {"schemaVersion": 1, "catalogSource": CATALOG["source"], "target": target,
            "profile": profile, "mode": mode, "canStart": runnable,
            "previewOnly": True, "modules": rows}
    body["revision"] = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body

def approve(review, expected):
    """Bind consent to exactly what this runner supports, not arbitrary browser input."""
    if (not expected["canStart"] or not isinstance(review, dict)
            or set(review) != {"revision", "selected", "acceptLimitedPreview"}):
        raise ValueError("No executable reviewed plan")
    revision = review["revision"]
    selected = review["selected"]
    if (not isinstance(revision, str) or not revision.isascii()
            or not hmac.compare_digest(revision, expected["revision"])
            or review["acceptLimitedPreview"] is not True
            or not isinstance(selected, list)
            or not all(isinstance(item, str) for item in selected)):
        raise ValueError("Preview approval is missing or stale")
    required = tuple(sorted(row["id"] for row in expected["modules"] if row["defaultOn"]))
    if tuple(sorted(selected)) != required:
        raise ValueError("The request does not match the executable baseline")
    return required
