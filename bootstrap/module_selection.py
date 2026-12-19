"""Policy for 20 required product modules. Legacy smoke checks are not acceptance."""

REQUIRED = (
    "NextLife", "NextDesign", "NextID", "NextRole", "NextLog",
    "NextSupport", "NextVoice", "NextOrg", "NextProject", "NextResult", "NextAI",
    "NextShield", "NextDeveloper", "NextHuman", "NextContribution", "NextLedger",
    "NextNotify", "NextStorage", "NextVote", "NextAgora",
)
# Only release-reviewed optional entries may be added here.
OPTIONAL = ()
BLOCKER = "SELECTED_RUNTIME_NOT_VERIFIED"
MISSING_PROOF = {
    "NextAgora": "REGISTRY_IMAGE_UNVERIFIED",
    "NextShield": "JAVA_RUNTIME_UNVERIFIED",
}
PHASES = {
    "not_started": "red", "error": "red", "fetching": "yellow",
    "installing": "yellow", "checking": "yellow", "healthy": "green",
}


def maintain_module(name, action):
    """A guard for future mutation handlers. Nothing currently dispatches actions."""
    if action not in {"stop", "remove", "upgrade"} or name not in (*REQUIRED, *OPTIONAL):
        raise ValueError("Unknown module or operation.")
    if name in REQUIRED and action in {"stop", "remove"}:
        raise ValueError("Required modules cannot be stopped or removed by NextSetup.")
    return {"preserveVolumes": True}


def progress():
    """No approved 20-module installer/probe is wired. Do not import legacy health."""
    return [
        {
            "module": name, "phase": "not_started", "color": PHASES["not_started"],
            "blocker": MISSING_PROOF.get(name),
        }
        for name in REQUIRED
    ]


def review(requested):
    if (not isinstance(requested, list) or len(requested) > len(OPTIONAL)
            or any(not isinstance(name, str) or name not in OPTIONAL for name in requested)
            or len(set(requested)) != len(requested)):
        raise ValueError("Invalid optional module selection.")
    return {
        "required": list(REQUIRED),
        "recommended": [],
        "optional": list(OPTIONAL),
        "requested": [name for name in OPTIONAL if name in requested],
        "progress": progress(),
        "canStart": False,
        "canOpenNextLife": False,
        "readiness": BLOCKER,
    }
